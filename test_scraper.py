#!/usr/bin/env python3
"""Test script to debug scrapers"""

import logging
from scrapers.morele_scraper import MoreleScraper

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

if __name__ == '__main__':
    logger.info("Testing Morele.net scraper...")

    scraper = MoreleScraper()
    products = scraper.scrape()

    logger.info(f"\n{'='*80}")
    logger.info(f"Found {len(products)} products:")
    logger.info(f"{'='*80}\n")

    for i, product in enumerate(products, 1):
        print(f"\n{i}. {product.product_name}")
        print(f"   Price: {product.price} PLN")
        print(f"   Resolution: {product.resolution}")
        print(f"   Panel: {product.panel_type}")
        print(f"   Size: {product.size_inches}\"")
        print(f"   URL: {product.url[:80]}...")
        print(f"   Is OLED: {product.is_oled()}")
        print(f"   Meets Resolution: {product.meets_resolution_requirement()}")

    logger.info(f"\n{'='*80}")
    logger.info("Now filtering...")
    logger.info(f"{'='*80}\n")

    filtered = scraper.filter_products(products)

    logger.info(f"\n{'='*80}")
    logger.info(f"After filtering: {len(filtered)} products matched")
    logger.info(f"{'='*80}\n")
