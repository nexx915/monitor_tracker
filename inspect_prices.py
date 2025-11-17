#!/usr/bin/env python3
"""Inspect price structure in listing container"""

from bs4 import BeautifulSoup
import re

with open('xkom_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

# Find listing container
listing_container = soup.find(class_=lambda x: x and 'listingcontainer' in str(x).lower())

if listing_container:
    print("Found listing container")
    print("="*80)

    # Find first product link
    product_links = listing_container.find_all('a', href=lambda x: x and '/p/' in x, limit=3)

    for i, link in enumerate(product_links, 1):
        print(f"\nProduct {i}:")
        print(f"URL: {link.get('href', '')[:80]}")

        # Try to find image alt for product name
        img = link.find('img')
        if img and img.get('alt'):
            print(f"Name (from img alt): {img.get('alt')[:60]}")

        # Go up parents and look for price
        parent = link.parent
        for level in range(10):
            if parent:
                # Look for text containing 'zł'
                price_text = parent.find(string=lambda x: x and 'zł' in str(x))
                if price_text:
                    print(f"  Level {level}: Found price text: '{price_text.strip()[:60]}'")

                    # Show the parent structure
                    print(f"    Parent tag: <{parent.name}> classes={parent.get('class', [])[:2]}")

                    # Try to extract all text with 'zł' in this parent
                    all_zl_texts = parent.find_all(string=lambda x: x and 'zł' in str(x))
                    if len(all_zl_texts) > 1:
                        print(f"    Multiple price texts found: {len(all_zl_texts)}")
                        for pt in all_zl_texts[:3]:
                            print(f"      - '{pt.strip()[:40]}'")
                    break

                parent = parent.parent
            else:
                break

        if i == 1:
            # Show full HTML of first product's grandparent
            elem = link
            for _ in range(3):
                if elem.parent:
                    elem = elem.parent

            print(f"\nFull HTML of product card (first 1500 chars):")
            print("="*80)
            print(elem.prettify()[:1500])
            print("...")
else:
    print("Listing container not found!")
