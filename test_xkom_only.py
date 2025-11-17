#!/usr/bin/env python3
"""Test x-kom scraper only"""

import logging
from scrapers.xkom_scraper import XkomScraper

# Setup logging
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

if __name__ == '__main__':
    logger.info("Testing x-kom scraper...")

    scraper = XkomScraper()

    # Test scraping
    products = scraper.scrape()

    print(f"\n{'='*80}")
    print(f"Scraped {len(products)} products from x-kom")
    print(f"{'='*80}\n")

    for i, product in enumerate(products[:5], 1):  # Show first 5
        print(f"{i}. {product.product_name}")
        print(f"   Price: {product.price} PLN")
        print(f"   Panel: {product.panel_type}")
        print(f"   URL: {product.url[:60]}...")
        print()

    # Test filtering
    filtered = scraper.filter_products(products)

    print(f"\n{'='*80}")
    print(f"After filtering: {len(filtered)} products matched")
    print(f"{'='*80}\n")

    for product in filtered[:5]:  # Show first 5 filtered
        print(f"- {product.product_name} - {product.price} PLN")
