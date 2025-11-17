from selenium import webdriver
from selenium.webdriver.edge.service import Service
from selenium.webdriver.edge.options import Options
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from webdriver_manager.microsoft import EdgeChromiumDriverManager
from bs4 import BeautifulSoup
from typing import List
import re
import time

from .base_scraper import BaseScraper, MonitorProduct
import config


class AllegroScraper(BaseScraper):
    """Scraper for allegro.pl using Selenium (anti-bot bypass)"""

    def __init__(self):
        super().__init__('allegro', config.MAX_PRICE_PLN)
        self.url = config.SHOP_URLS['allegro']

    def _get_driver(self) -> webdriver.Edge:
        """Initialize Edge WebDriver with anti-detection options"""
        edge_options = Options()

        # Anti-detection options
        edge_options.add_argument('--disable-blink-features=AutomationControlled')
        edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        edge_options.add_experimental_option('useAutomationExtension', False)

        # Performance options
        edge_options.add_argument('--headless=new')
        edge_options.add_argument('--disable-gpu')
        edge_options.add_argument('--no-sandbox')
        edge_options.add_argument('--disable-dev-shm-usage')
        edge_options.add_argument('--disable-extensions')

        # User agent
        edge_options.add_argument(
            'user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) '
            'AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36 Edg/120.0.0.0'
        )

        # Initialize driver
        try:
            service = Service(EdgeChromiumDriverManager().install())
        except Exception as e:
            # If can't download driver, try to find existing one
            self.logger.warning(f"Could not download EdgeDriver: {e}")
            self.logger.info("Trying to use system EdgeDriver...")
            service = Service()

        driver = webdriver.Edge(service=service, options=edge_options)

        # Remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        return driver

    def _handle_verification_popup(self, driver: webdriver.Edge):
        """Handle DataDome bot verification if present"""
        try:
            wait = WebDriverWait(driver, 10)

            # DataDome loads verification in an iframe
            # Look for DataDome iframe first
            try:
                self.logger.info("Checking for DataDome verification iframe...")
                iframe = wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "iframe[title*='DataDome']")))
                self.logger.info("Found DataDome iframe, switching context...")
                driver.switch_to.frame(iframe)

                # Now look for the verification button inside the iframe
                time.sleep(2)  # Let iframe content load

                verification_selectors = [
                    (By.XPATH, "//button[contains(text(), 'POTWIERDZAM')]"),
                    (By.XPATH, "//button[contains(text(), 'Potwierdzam')]"),
                    (By.CSS_SELECTOR, "button"),
                ]

                for selector_type, selector in verification_selectors:
                    try:
                        button = wait.until(EC.element_to_be_clickable((selector_type, selector)))
                        button_text = button.text.strip()

                        # Click any button found (DataDome usually has just one)
                        button.click()
                        self.logger.info(f"DataDome verification confirmed: '{button_text}'")

                        # Switch back to main content
                        driver.switch_to.default_content()
                        time.sleep(3)  # Wait for verification to process
                        return
                    except:
                        continue

                # If we get here, couldn't find button, switch back anyway
                driver.switch_to.default_content()

            except:
                # No DataDome iframe found, that's ok
                self.logger.debug("No DataDome verification iframe found")

        except Exception as e:
            self.logger.debug(f"Error handling verification: {e}")
            # Make sure we're back in default content
            try:
                driver.switch_to.default_content()
            except:
                pass

    def _handle_cookie_popup(self, driver: webdriver.Edge):
        """Handle cookie consent popup if present"""
        try:
            wait = WebDriverWait(driver, 5)

            # Allegro cookie consent selectors
            cookie_selectors = [
                "//button[contains(@data-role, 'accept-consent')]",
                "//button[contains(text(), 'Akceptuję')]",
                "//button[contains(text(), 'Rozumiem')]",
                "//button[contains(@class, 'consent')]//span[contains(text(), 'Przejdź')]",
            ]

            for selector in cookie_selectors:
                try:
                    button = wait.until(EC.element_to_be_clickable((By.XPATH, selector)))
                    button.click()
                    self.logger.info("Cookie popup dismissed")
                    time.sleep(1)
                    return
                except:
                    continue

        except Exception as e:
            self.logger.debug(f"No cookie popup found or already dismissed: {e}")

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text like '2 499,00 zł' or '2499.99'"""
        try:
            # Remove currency symbols and spaces
            clean_text = re.sub(r'[^\d,.]', '', price_text)
            # Replace comma with dot
            clean_text = clean_text.replace(',', '.')
            return float(clean_text)
        except (ValueError, AttributeError):
            self.logger.warning(f"Could not parse price: {price_text}")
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
        """Scrape allegro.pl for monitors"""
        products = []
        driver = None

        try:
            self.logger.info(f"Loading allegro.pl: {self.url}")
            driver = self._get_driver()
            driver.get(self.url)

            # Wait for page to load (longer for Allegro)
            self.logger.info("Waiting for page to load...")
            time.sleep(8)  # Increased wait for verification page to render

            # Handle bot verification popup first
            self._handle_verification_popup(driver)

            # Wait a bit more after clicking verification
            time.sleep(3)

            # Handle cookie popup
            self._handle_cookie_popup(driver)

            # Wait for product listings to load - try multiple selectors
            self.logger.info("Waiting for products to load...")
            try:
                wait = WebDriverWait(driver, 15)
                # Try to wait for any product-like element
                try:
                    wait.until(EC.presence_of_element_located((By.TAG_NAME, "article")))
                    self.logger.info("Products loaded (article tag)!")
                except:
                    # Try alternative selector for product cards
                    wait.until(EC.presence_of_element_located((By.CSS_SELECTOR, "[data-box-name]")))
                    self.logger.info("Products loaded (data-box-name)!")
            except Exception as e:
                self.logger.warning(f"Timeout waiting for products: {e}")
                self.logger.info("Continuing anyway...")

            # Additional wait for dynamic content
            time.sleep(3)

            # Scroll to load more products
            for i in range(2):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self.logger.info(f"Scrolled {i+1}/2...")
                time.sleep(2)

            # Save debug files
            try:
                driver.save_screenshot('allegro_debug.png')
                with open('allegro_page.html', 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
                self.logger.info("Saved debug files (allegro_debug.png, allegro_page.html)")
            except Exception as e:
                self.logger.warning(f"Could not save debug files: {e}")

            # Get page source and parse with BeautifulSoup
            self.logger.info("Parsing page with BeautifulSoup...")
            soup = BeautifulSoup(driver.page_source, 'html.parser')

            # Find product listings - Allegro uses <article> tags with data-box-name
            product_cards = soup.find_all('article', attrs={'data-analytics-view-value': True})

            if not product_cards:
                # Try alternative selector
                product_cards = soup.find_all('article', attrs={'data-box-name': True})

            self.logger.info(f"Found {len(product_cards)} products on page")

            for card in product_cards:
                try:
                    # Extract product name - usually in h2/h3 with a link
                    name_elem = card.find('h2') or card.find('h3') or card.find('a', attrs={'data-analytics-view-label': True})

                    if not name_elem:
                        continue

                    product_name = name_elem.get_text(strip=True)

                    # Extract URL - find main product link
                    link_elem = card.find('a', href=lambda x: x and '/oferta/' in str(x))
                    product_url = link_elem['href'] if link_elem else None

                    if product_url and not product_url.startswith('http'):
                        product_url = 'https://allegro.pl' + product_url

                    # Extract price - Allegro has specific price structure
                    price_elem = card.find('span', attrs={'data-price': True})

                    if not price_elem:
                        # Try alternative price selectors
                        price_elem = card.find('span', class_=lambda x: x and 'price' in str(x).lower())

                    if not price_elem:
                        # Try to find any element with "zł" in text
                        price_elem = card.find(string=lambda x: x and 'zł' in str(x))

                    if not price_elem:
                        continue

                    # Get price from data-price attribute or text
                    price_text = price_elem.get('data-price', '') or price_elem.get_text(strip=True)
                    price = self._extract_price(price_text)

                    if price == 0 or not product_url:
                        continue

                    # Try to get description/specs from the card
                    description = ''
                    desc_elem = card.find('div', class_=lambda x: x and 'description' in str(x).lower())

                    if desc_elem:
                        description = desc_elem.get_text(strip=True)

                    # Extract metadata
                    size = self._extract_size(product_name)
                    resolution = self._extract_resolution(product_name, description)
                    panel_type = self._extract_panel_type(product_name, description)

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
                    self.logger.warning(f"Error parsing product card: {e}")
                    continue

            self.logger.info(f"Successfully scraped {len(products)} products from allegro.pl")

        except Exception as e:
            self.logger.error(f"Error during allegro.pl scraping: {e}", exc_info=True)

        finally:
            if driver:
                driver.quit()

        return products
