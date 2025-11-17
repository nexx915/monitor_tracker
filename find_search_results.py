#!/usr/bin/env python3
"""Find actual search results section"""

from bs4 import BeautifulSoup
import re

with open('xkom_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

print("="*80)
print("Looking for search results section...")
print("="*80)

# Look for common search result indicators
patterns = [
    'wynik',  # result
    'znaleziono',  # found
    'produkt',  # product (in context of count)
    'listing',
    'search',
    'results',
]

for pattern in patterns:
    # Search in text
    elements = soup.find_all(string=re.compile(pattern, re.IGNORECASE))
    if elements:
        print(f"\nFound '{pattern}' in text ({len(elements)} occurrences):")
        for elem in elements[:3]:
            print(f"  - {elem.strip()[:100]}")
            if elem.parent:
                print(f"    Parent: <{elem.parent.name}> classes={elem.parent.get('class', [])}")

# Look for sections that might contain products
print("\n" + "="*80)
print("Looking for main content sections...")
print("="*80)

sections = soup.find_all(['section', 'main', 'div'], class_=lambda x: x and any(
    keyword in str(x).lower() for keyword in ['listing', 'products', 'results', 'search', 'grid', 'list']
))

print(f"\nFound {len(sections)} potential sections")
for i, section in enumerate(sections[:5], 1):
    print(f"\nSection {i}:")
    print(f"  Tag: <{section.name}>")
    print(f"  Classes: {section.get('class', [])}")
    print(f"  Children count: {len(list(section.children))}")
    # Look for product links within
    product_links = section.find_all('a', href=lambda x: x and '/p/' in x)
    print(f"  Product links (/p/): {len(product_links)}")
    if product_links:
        print(f"    First link: {product_links[0].get('href')}")

# Check for "no results" message
print("\n" + "="*80)
print("Checking for 'no results' message...")
print("="*80)

no_results_patterns = [
    'nie znaleziono',
    'brak wynik',
    'brak produkt',
    'no results',
    'nothing found',
]

for pattern in no_results_patterns:
    found = soup.find_all(string=re.compile(pattern, re.IGNORECASE))
    if found:
        print(f"\n⚠ Found '{pattern}':")
        for elem in found:
            print(f"  {elem.strip()}")
