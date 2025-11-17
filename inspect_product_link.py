#!/usr/bin/env python3
"""Inspect individual product link structure"""

from bs4 import BeautifulSoup

with open('xkom_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

# Find product links
links = soup.find_all('a', href=True)
product_links = [link for link in links if '/p/' in link.get('href', '')]

print(f"Found {len(product_links)} product links")
print("="*80)

if product_links:
    # Look at first few product links
    for i, link in enumerate(product_links[:5], 1):
        print(f"\nProduct Link {i}:")
        print(f"URL: {link.get('href')}")
        print(f"Text: {link.get_text(strip=True)[:100]}")

        # Find parent elements that might contain the product card
        parent = link.parent
        depth = 0
        while parent and depth < 5:
            classes = parent.get('class', [])
            tag = parent.name
            print(f"  Parent {depth}: <{tag}> classes={classes}")

            # Check if this parent has price info
            price_elem = parent.find(class_=lambda x: x and 'price' in str(x).lower())
            if price_elem:
                print(f"    -> Found price element: {price_elem.get_text(strip=True)[:50]}")
                print(f"    -> Price classes: {price_elem.get('class')}")

            # Check for product name
            name_elem = parent.find(['h1', 'h2', 'h3', 'h4'])
            if name_elem:
                print(f"    -> Found heading: {name_elem.get_text(strip=True)[:50]}")

            parent = parent.parent
            depth += 1

        if i == 2:  # Show detailed HTML for second product
            print(f"\n\nDetailed HTML for product {i}:")
            print("="*80)
            # Go back to a reasonable parent (maybe 3 levels up)
            elem = product_links[1]
            for _ in range(3):
                if elem.parent:
                    elem = elem.parent
            print(elem.prettify()[:2000])
            print("="*80)
            break
