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


class XkomScraper(BaseScraper):
    """Scraper for x-kom.pl using Selenium with Edge (for Cloudflare bypass)"""

    def __init__(self):
        super().__init__('xkom', config.MAX_PRICE_PLN)
        self.url = config.SHOP_URLS['xkom']

    def _get_driver(self) -> webdriver.Edge:
        """Setup Edge driver with anti-detection options"""
        edge_options = Options()

        # Anti-detection options
        edge_options.add_argument('--disable-blink-features=AutomationControlled')
        edge_options.add_experimental_option("excludeSwitches", ["enable-automation"])
        edge_options.add_experimental_option('useAutomationExtension', False)
        edge_options.add_argument('--disable-dev-shm-usage')
        edge_options.add_argument('--no-sandbox')

        # Headless mode (runs in background)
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
            # If can't download driver, try to find existing one
            self.logger.warning(f"Could not download EdgeDriver: {e}")
            self.logger.info("Trying to use system EdgeDriver...")
            service = Service()

        driver = webdriver.Edge(service=service, options=edge_options)

        # Remove webdriver property
        driver.execute_script("Object.defineProperty(navigator, 'webdriver', {get: () => undefined})")

        return driver

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text like '2 499,00 zł' or 'Cena: 2 499,00 zł'"""
        try:
            import re
            # Extract numbers (with optional space thousands separator and comma decimal)
            # Pattern: optional non-digits, then digits with optional spaces and comma
            match = re.search(r'([\d\s]+,\d+)', price_text)
            if match:
                clean_text = match.group(1).replace(' ', '').replace(',', '.')
                return float(clean_text)

            # Fallback to old method
            clean_text = price_text.replace('zł', '').replace('Cena:', '').replace(' ', '').strip()
            clean_text = clean_text.replace(',', '.')
            # Remove any non-numeric characters except dot
            clean_text = re.sub(r'[^\d.]', '', clean_text)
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

        if 'oled' in text or 'woled' in text:
            if 'woled' in text:
                return 'WOLED'
            return 'OLED'
        elif 'qd-oled' in text or 'qd oled' in text:
            return 'QD-OLED'

        # Return other panel types for filtering purposes
        if 'ips' in text:
            return 'IPS'
        elif 'va' in text:
            return 'VA'
        elif 'tn' in text:
            return 'TN'

        return None

    def scrape(self) -> List[MonitorProduct]:
        """Scrape x-kom.pl for OLED monitors"""
        products = []
        driver = None

        try:
            driver = self._get_driver()
            self.logger.info(f"Loading x-kom.pl: {self.url}")

            driver.get(self.url)

            # Wait for Cloudflare check and page load
            self.logger.info(f"Waiting {config.CLOUDFLARE_WAIT_TIME}s for Cloudflare...")
            time.sleep(config.CLOUDFLARE_WAIT_TIME)

            # Try to dismiss cookie popup if present
            try:
                self.logger.info("Looking for cookie consent popup...")
                # Try multiple possible selectors for the "OK" button
                cookie_selectors = [
                    "//button[contains(text(), 'W porządku')]",
                    "//button[contains(text(), 'Akceptuj')]",
                    "//button[contains(text(), 'Zgadzam')]",
                    "//button[@data-test='cookie-accept']",
                    "//button[contains(@class, 'cookie')]",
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

            # Wait for products grid to load
            self.logger.info("Waiting for products to load...")
            try:
                WebDriverWait(driver, 15).until(
                    EC.presence_of_element_located((By.XPATH, "//a[contains(@href, '/p/')]"))
                )
                self.logger.info("Products grid loaded!")
            except Exception as e:
                self.logger.warning(f"Timeout waiting for products: {e}")

            # Wait a bit more for page to fully load
            self.logger.info("Waiting additional 3s for page load...")
            time.sleep(3)

            # Scroll to load all products
            for i in range(3):
                driver.execute_script("window.scrollTo(0, document.body.scrollHeight);")
                self.logger.info(f"Scrolled {i+1}/3...")
                time.sleep(2)

            # Save screenshot and HTML for debugging (always for troubleshooting)
            try:
                driver.save_screenshot('xkom_debug.png')
                with open('xkom_page.html', 'w', encoding='utf-8') as f:
                    f.write(driver.page_source)
                self.logger.info("Saved debug screenshot to xkom_debug.png and HTML to xkom_page.html")
            except Exception as e:
                self.logger.warning(f"Could not save debug files: {e}")

            # Get page source and use BeautifulSoup
            self.logger.info("Parsing page with BeautifulSoup...")
            from bs4 import BeautifulSoup
            soup = BeautifulSoup(driver.page_source, 'html.parser')

            # Find the main listing container for search results
            listing_container = soup.find(class_=lambda x: x and 'listingcontainer' in str(x).lower())

            if not listing_container:
                # Try alternative selector
                listing_container = soup.find(class_=lambda x: x and 'productlist' in str(x).lower())

            if not listing_container:
                self.logger.error("Could not find listing container")
                return products

            self.logger.info(f"Found listing container: {listing_container.get('class', [])[:2]}")

            # Find product links only within the listing container
            all_product_links = listing_container.find_all('a', href=lambda x: x and '/p/' in x)

            # Group links by product ID to get unique products
            unique_products = {}
            for link in all_product_links:
                href = link.get('href', '')
                if href and '/p/' in href:
                    # Extract product ID from URL
                    import re
                    match = re.search(r'/p/(\d+)-', href)
                    if match and match.group(1) not in unique_products:
                        unique_products[match.group(1)] = link

            product_elements = list(unique_products.values())
            self.logger.info(f"Found {len(product_elements)} unique product links")

            for idx, link_elem in enumerate(product_elements, 1):
                try:
                    self.logger.debug(f"Processing product {idx}/{len(product_elements)}")

                    # Extract URL from link
                    product_url = link_elem.get('href', '')
                    if not product_url:
                        continue

                    if not product_url.startswith('http'):
                        product_url = 'https://www.x-kom.pl' + product_url

                    self.logger.debug(f"  Product {idx}: URL = {product_url[:60]}...")

                    # Extract product name - try from image alt, title, or nearby text
                    product_name = None

                    # Try img alt attribute
                    img = link_elem.find('img')
                    if img and img.get('alt'):
                        product_name = img.get('alt')

                    # Try link title
                    if not product_name and link_elem.get('title'):
                        product_name = link_elem.get('title')

                    # Try text content of link
                    if not product_name:
                        text = link_elem.get_text(strip=True)
                        if text and len(text) > 10:  # Meaningful text
                            product_name = text

                    # If still no name, try to extract from URL
                    if not product_name:
                        import re
                        url_match = re.search(r'/p/\d+-(.*?)\.html', product_url)
                        if url_match:
                            product_name = url_match.group(1).replace('-', ' ').title()

                    if not product_name:
                        self.logger.debug(f"  Product {idx}: No name found, skipping")
                        continue

                    self.logger.debug(f"  Product {idx}: Name = {product_name[:50]}...")

                    # Find parent container to look for price
                    # Go up a few levels to find the product card container (limit to 6 levels)
                    price = 0
                    price_text = None
                    parent = link_elem.parent

                    for level in range(6):  # Go up max 6 levels (closer = more accurate)
                        if parent:
                            # Look for all text nodes containing 'Cena:' and 'zł'
                            all_texts = parent.find_all(string=lambda x: x and 'Cena:' in str(x) and 'zł' in str(x))
                            if all_texts:
                                # Use the first matching price (should be the product's own price)
                                text_str = str(all_texts[0]).strip()
                                price = self._extract_price(text_str)
                                if price > 0:
                                    self.logger.debug(f"  Product {idx}: Price = {price} PLN (found at level {level})")
                                    price_text = text_str
                                    break

                            parent = parent.parent
                        else:
                            break

                    # If no price found in parents, skip
                    if price == 0:
                        self.logger.debug(f"  Product {idx}: No valid price found, skipping")
                        continue

                    # Extract metadata from name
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
                    self.logger.warning(f"Error parsing product element: {e}")
                    continue

            self.logger.info(f"Successfully scraped {len(products)} products from x-kom")

        except Exception as e:
            self.logger.error(f"Error during x-kom scraping: {e}", exc_info=True)

        finally:
            if driver:
                driver.quit()

        return products
