#!/usr/bin/env python3
"""Inspect x-kom HTML structure"""

from bs4 import BeautifulSoup

with open('xkom_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

print("="*80)
print("Looking for product cards...")
print("="*80)

# Try different selectors
selectors = [
    ('div[data-test="product-item"]', 'data-test=product-item'),
    ('div.product-item', 'class=product-item'),
    ('article', 'article tag'),
    ('div[class*="product"]', 'class contains "product"'),
]

for selector, desc in selectors:
    elements = soup.select(selector)
    print(f"\n{desc}: {len(elements)} found")
    if elements:
        print(f"First element HTML (first 500 chars):")
        print(elements[0].prettify()[:500])
        print("...")
        break

# Look for anything that might be a product
print("\n" + "="*80)
print("Looking for common product patterns...")
print("="*80)

# Check for links
links = soup.find_all('a', href=True)
product_links = [link for link in links if '/p/' in link.get('href', '')]
print(f"\nFound {len(product_links)} links with '/p/' (product links)")
if product_links:
    print(f"First product link: {product_links[0].get('href', '')}")
    print(f"Link text: {product_links[0].get_text(strip=True)[:100]}")

# Check for prices
price_elements = soup.find_all(class_=lambda x: x and 'price' in x.lower())
print(f"\nFound {len(price_elements)} elements with 'price' in class")
if price_elements:
    print(f"First price element class: {price_elements[0].get('class')}")
    print(f"Price text: {price_elements[0].get_text(strip=True)}")

# Check for actual results vs empty
no_results = soup.find(text=lambda x: x and ('nie znaleziono' in x.lower() or 'brak wynik' in x.lower()))
if no_results:
    print(f"\n⚠ WARNING: Page shows 'no results' message: {no_results.strip()[:100]}")
