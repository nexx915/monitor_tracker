from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from typing import List
import time
import re

from .base_scraper import BaseScraper, MonitorProduct
import config


class MediaMarktScraper(BaseScraper):
    """Scraper for mediamarkt.pl using Selenium with Edge (for anti-bot bypass)"""

    def __init__(self):
        super().__init__('mediamarkt', config.MAX_PRICE_PLN)
        self.url = config.SHOP_URLS['mediamarkt']

    def _get_driver(self) -> webdriver.Edge:
        """Setup Edge driver with anti-detection options"""
        edge_options = Options()

        # Anti-detection options
        edge_options.add_argument('--disable-blink-features=AutomationControlled')
        edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        edge_options.add_experimental_option('useAutomationExtension', False)
        edge_options.add_argument('--disable-dev-shm-usage')
        edge_options.add_argument('--no-sandbox')

        # Headless mode
        edge_options.add_argument('--headless=new')
        edge_options.add_argument('--window-size=1920,1080')

        # User agent
        edge_options.add_argument(
            'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
            '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'
        )

        try:
            service = Service(EdgeChromiumDriverManager().install())
        except Exception as e:
            self.logger.warning(f"Could not download EdgeDriver: {e}")
            self.logger.info("Trying to use system EdgeDriver...")
            service = Service()

        driver = webdriver.Edge(service=service, options=edge_options)

        # Remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        return driver

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text like '2 499,00 zł' or '2499.99'"""
        try:
            # Extract numbers (with optional space thousands separator and comma decimal)
            match = re.search(r'([\d\s]+[,.]?\d*)', price_text)
            if match:
                clean_text = match.group(1).replace(' ', '').replace(',', '.')
                return float(clean_text)

            # Fallback
            clean_text = re.sub(r'[^\d,.]', '', price_text)
            clean_text = clean_text.replace(',', '.')
            if clean_text:
                return float(clean_text)
            return 0.0
        except (ValueError, AttributeError) as e:
            self.logger.warning(f"Could not parse price '{price_text}': {e}")
            return 0.0

    def _extract_size(self, name: str) -> float:
        """Extract monitor size in inches from product name"""
        try:
            # Look for patterns like 27", 32", etc.
            match = re.search(r'(\d+)"', name)
            if match:
                return float(match.group(1))

            # Look for patterns like 27 cali
            match = re.search(r'(\d+)\s*cal', name, re.IGNORECASE)
            if match:
                return float(match.group(1))
        except:
            pass
        return None

    def _extract_resolution(self, name: str, description: str = '') -> str:
        """Extract resolution from product name or description"""
        text = (name + ' ' + description).lower()

        if '3840' in text or '4k' in text or 'uhd' in text:
            return '4K (3840x2160)'
        elif '2560' in text or '1440' in text or 'wqhd' in text or '2k' in text:
            return 'WQHD (2560x1440)'
        elif '1920' in text or '1080' in text or 'full hd' in text:
            return 'Full HD (1920x1080)'

        return None

    def _extract_panel_type(self, name: str, description: str = '') -> str:
        """Extract panel type from product name or description"""
        text = (name + ' ' + description).lower()

        if 'qd-oled' in text or 'qd oled' in text:
            return 'QD-OLED'
        elif 'woled' in text:
            return 'WOLED'
        elif 'oled' in text:
            return 'OLED'

        # Return other panel types for filtering
        if 'ips' in text:
            return 'IPS'
        elif 'va' in text:
            return 'VA'
        elif 'tn' in text:
            return 'TN'

        return None

    def scrape(self) -> List[MonitorProduct]:
        """Scrape mediamarkt.pl for OLED monitors"""
        products = []
        driver = None

        try:
            driver = self._get_driver()
            self.logger.info(f"Loading mediamarkt.pl: {self.url}")

            driver.get(self.url)

            # Wait for page load (MediaMarkt might have anti-bot checks)
            self.logger.info("Waiting for page to load...")
            time.sleep(5)

            # Try to dismiss cookie popup if present
            try:
                self.logger.info("Looking for cookie consent popup...")
                cookie_selectors = [
                    "//button[contains(text(), 'Akceptuj')]",
                    "//button[contains(text(), 'Zgadzam')]",
                    "//button[contains(text(), 'Zaakceptuj')]",
                    "//button[@id='privacy-consent-button-accept']",
                    "//button[contains(@class, 'accept')]",
                ]

                for selector in cookie_selectors:
                    try:
                        cookie_button = WebDriverWait(driver, 3).until(
                            EC.element_to_be_clickable((By.XPATH, selector))
                        )
                        cookie_button.click()
                        self.logger.info("Dismissed cookie popup")
                        time.sleep(2)
                        break
                    except:
                        continue
            except Exception as e:
                self.logger.info(f"No cookie popup found or already dismissed: {e}")

            # Wait for products to load
            self.logger.info("Waiting for products to load...")
            try:
                WebDriverWait(driver, 10).until(
                    EC.presence_of_element_located((By.TAG_NAME, "article"))
                )
                self.logger.info("Products loaded!")
            except:
                self.logger.warning("Timeout waiting for products, continuing anyway...")

            # Additional wait
            time.sleep(3)

            # Scroll to load all products
            for i in range(3):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self.logger.info(f"Scrolled {i+1}/3...")
                time.sleep(2)

            # Save debug files
            try:
                driver.save_screenshot('mediamarkt_debug.png')
                with open('mediamarkt_page.html', 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
                self.logger.info("Saved debug files")
            except Exception as e:
                self.logger.warning(f"Could not save debug files: {e}")

            # Get page source and parse with BeautifulSoup
            self.logger.info("Parsing page with BeautifulSoup...")
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(driver.page_source, 'html.parser')

            # Find product cards - try multiple selectors
            product_cards = soup.find_all('article') or \
                           soup.find_all('div', class_=lambda x: x and 'product' in str(x).lower())

            if not product_cards:
                self.logger.error("Could not find product cards")
                return products

            self.logger.info(f"Found {len(product_cards)} product cards")

            for idx, card in enumerate(product_cards, 1):
                try:
                    self.logger.debug(f"Processing product {idx}/{len(product_cards)}")

                    # Extract URL and product name from link
                    # MediaMarkt has multiple links - find the one with product name text
                    all_links = card.find_all('a', href=lambda x: x and '/product/' in str(x))

                    product_name = None
                    product_url = None

                    # Find link with actual product name (not image link)
                    for link in all_links:
                        text = link.get_text(strip=True)
                        # Product name links have "Monitor" in the text and are longer
                        if text and len(text) > 20 and ('Monitor' in text or 'OLED' in text):
                            product_name = text
                            product_url = link['href']
                            break

                    # If not found, try any link with text
                    if not product_name:
                        for link in all_links:
                            text = link.get_text(strip=True)
                            if text and len(text) > 20:
                                product_name = text
                                product_url = link['href']
                                break

                    # Last resort: use aria-label from first link
                    if not product_name and all_links:
                        product_name = all_links[0].get('aria-label', '')
                        product_url = all_links[0]['href']

                    if not product_name or len(product_name) < 10:
                        self.logger.debug(f"  Product {idx}: No valid name found")
                        continue

                    if not product_url:
                        self.logger.debug(f"  Product {idx}: No URL found")
                        continue

                    self.logger.debug(f"  Product {idx}: Name = {product_name[:50]}...")

                    # Ensure URL is absolute
                    if not product_url.startswith('http'):
                        product_url = 'https://mediamarkt.pl' + product_url

                    self.logger.debug(f"  Product {idx}: URL = {product_url[:60]}...")

                    # Extract price - look for price in the card
                    price = 0
                    price_elem = card.find(class_=lambda x: x and 'price' in str(x).lower())

                    if price_elem:
                        price_text = price_elem.get_text(strip=True)
                        price = self._extract_price(price_text)

                    if price == 0:
                        # Try alternative: find any text with 'zł' or currency symbol
                        price_text = card.find(string=lambda x: x and ('zł' in str(x) or '€' in str(x)))
                        if price_text:
                            price = self._extract_price(str(price_text))

                    if price == 0:
                        self.logger.debug(f"  Product {idx}: No valid price found")
                        continue

                    self.logger.debug(f"  Product {idx}: Price = {price} PLN")

                    # Extract metadata
                    size = self._extract_size(product_name)
                    resolution = self._extract_resolution(product_name)
                    panel_type = self._extract_panel_type(product_name)

                    product = MonitorProduct(
                        product_name=product_name,
                        price=price,
                        url=product_url,
                        resolution=resolution,
                        panel_type=panel_type,
                        size_inches=size
                    )

                    products.append(product)
                    self.logger.debug(f"Scraped: {product}")

                except Exception as e:
                    self.logger.warning(f"Error parsing product {idx}: {e}")
                    continue

            self.logger.info(f"Successfully scraped {len(products)} products from mediamarkt.pl")

        except Exception as e:
            self.logger.error(f"Error during mediamarkt.pl scraping: {e}", exc_info=True)

        finally:
            if driver:
                driver.quit()

        return products
