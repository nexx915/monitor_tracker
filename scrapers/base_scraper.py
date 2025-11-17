from abc import ABC, abstractmethod
from typing import List, Dict
import logging

logger = logging.getLogger(__name__)


class MonitorProduct:
    """Data class for monitor product information"""

    def __init__(self, product_name: str, price: float, url: str,
                 resolution: str = None, panel_type: str = None,
                 size_inches: float = None):
        self.product_name = product_name
        self.price = price
        self.url = url
        self.resolution = resolution
        self.panel_type = panel_type
        self.size_inches = size_inches

    def __repr__(self):
        return (f"MonitorProduct(name={self.product_name}, price={self.price} PLN, "
                f"resolution={self.resolution}, panel={self.panel_type})")

    def is_oled(self) -> bool:
        """Check if monitor has OLED/WOLED panel"""
        if not self.panel_type:
            return False
        panel_lower = self.panel_type.lower()
        return 'oled' in panel_lower or 'woled' in panel_lower

    def meets_resolution_requirement(self) -> bool:
        """Check if resolution is at least 1440p or 4K"""
        if not self.resolution:
            # If resolution unknown, infer from monitor size
            # Most OLED monitors 27" and larger are 1440p+
            if self.size_inches and self.size_inches >= 27:
                return True
            # If we have OLED panel, assume it's high-end (1440p+)
            # This is reasonable since OLED monitors are premium products
            return self.is_oled()
        res_lower = self.resolution.lower()
        # Check for common 1440p and 4K patterns
        return any(x in res_lower for x in ['1440', '2560x1440', '2k', '4k', '3840', 'uhd'])


class BaseScraper(ABC):
    """Abstract base class for all scrapers"""

    def __init__(self, shop_name: str, max_price: float = 3000):
        self.shop_name = shop_name
        self.max_price = max_price
        self.logger = logging.getLogger(f"{__name__}.{shop_name}")

    @abstractmethod
    def scrape(self) -> List[MonitorProduct]:
        """
        Scrape the website and return list of monitor products
        Must be implemented by subclasses
        """
        pass

    def filter_products(self, products: List[MonitorProduct]) -> List[MonitorProduct]:
        """
        Filter products by OLED panel, resolution, size, and price requirements
        """
        import config

        filtered = []

        for product in products:
            reasons = []

            # Check price
            if product.price > self.max_price:
                reasons.append(f"price too high ({product.price} PLN)")
                self.logger.debug(f"Filtered out {product.product_name}: price too high ({product.price} PLN)")
                continue

            # Check if OLED/WOLED
            if not product.is_oled():
                reasons.append(f"not OLED panel (panel={product.panel_type})")
                self.logger.debug(f"Filtered out {product.product_name}: not OLED panel (detected: {product.panel_type})")
                continue

            # Check resolution
            if not product.meets_resolution_requirement():
                reasons.append(f"resolution too low ({product.resolution})")
                self.logger.debug(f"Filtered out {product.product_name}: resolution too low ({product.resolution})")
                continue

            # Check monitor size (27" with tolerance)
            if product.size_inches:
                min_size = config.TARGET_SIZE_INCHES - config.SIZE_TOLERANCE_INCHES
                max_size = config.TARGET_SIZE_INCHES + config.SIZE_TOLERANCE_INCHES

                if product.size_inches < min_size or product.size_inches > max_size:
                    reasons.append(f"wrong size ({product.size_inches}\" - need 27\")")
                    self.logger.debug(f"Filtered out {product.product_name}: wrong size ({product.size_inches}\" - need 27\")")
                    continue
            else:
                # If size is unknown, check product name for size indicators
                name_lower = product.product_name.lower()
                # Skip if name clearly indicates wrong size
                if any(size in name_lower for size in ['32"', '34"', '39"', '45"', '49"', '22"', '24"', '32 cali', '34 cali']):
                    self.logger.debug(f"Filtered out {product.product_name}: size from name suggests not 27\"")
                    continue

            filtered.append(product)
            self.logger.info(f"[MATCH] {product.product_name} - {product.price} PLN - {product.size_inches}\"")

        self.logger.info(f"Filtered {len(products)} products down to {len(filtered)} matching criteria")
        if len(filtered) == 0 and len(products) > 0:
            self.logger.warning("No products matched filters. Check: OLED panels, resolution ≥1440p, size ~27\", price ≤3000 PLN")
        return filtered

    def scrape_and_filter(self) -> List[MonitorProduct]:
        """
        Convenience method to scrape and filter in one call
        """
        try:
            products = self.scrape()
            return self.filter_products(products)
        except Exception as e:
            self.logger.error(f"Error during scrape_and_filter: {e}", exc_info=True)
            return []
