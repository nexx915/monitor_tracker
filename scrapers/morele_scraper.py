import requests
from bs4 import BeautifulSoup
from typing import List
import re

from .base_scraper import BaseScraper, MonitorProduct
import config


class MoreleScraper(BaseScraper):
    """Scraper for morele.net using requests and BeautifulSoup"""

    def __init__(self):
        super().__init__('morele', config.MAX_PRICE_PLN)
        self.url = config.SHOP_URLS['morele']
        self.headers = {
            'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 '
                         '(KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
            'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
            'Accept-Language': 'pl,en-US;q=0.7,en;q=0.3',
        }

    def _extract_price(self, price_text: str) -> float:
        """Extract numeric price from text"""
        try:
            # Remove all non-numeric characters except comma and dot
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
        """Scrape morele.net for monitors"""
        products = []

        try:
            self.logger.info(f"Loading morele.net: {self.url}")
            response = requests.get(self.url, headers=self.headers, timeout=15)
            response.raise_for_status()

            soup = BeautifulSoup(response.content, 'html.parser')

            # Find product listings
            product_cards = soup.find_all('div', class_='cat-product')

            if not product_cards:
                # Try alternative selector
                product_cards = soup.find_all('div', attrs={'data-product-id': True})

            self.logger.info(f"Found {len(product_cards)} products on page")

            for card in product_cards:
                try:
                    # Extract product name
                    name_elem = card.find('div', class_='cat-product-name') or \
                               card.find('a', class_='productLink')

                    if not name_elem:
                        continue

                    product_name = name_elem.get_text(strip=True)

                    # Extract URL
                    link_elem = card.find('a', href=True)
                    product_url = link_elem['href'] if link_elem else None

                    if product_url and not product_url.startswith('http'):
                        product_url = 'https://www.morele.net' + product_url

                    # Extract price
                    price_elem = card.find('div', class_='price-new') or \
                                card.find('div', class_='cat-product-price')

                    if not price_elem:
                        continue

                    price = self._extract_price(price_elem.get_text(strip=True))

                    if price == 0 or not product_url:
                        continue

                    # Try to get description/specs from the card
                    description = ''
                    desc_elem = card.find('div', class_='cat-product-description') or \
                               card.find('div', class_='description') or \
                               card.find('div', class_='spec')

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

            self.logger.info(f"Successfully scraped {len(products)} products from morele.net")

        except requests.RequestException as e:
            self.logger.error(f"HTTP request error: {e}", exc_info=True)
        except Exception as e:
            self.logger.error(f"Error during morele.net scraping: {e}", exc_info=True)

        return products
