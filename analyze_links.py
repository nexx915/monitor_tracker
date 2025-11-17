#!/usr/bin/env python3
"""Analyze where product links are located in the page"""

from bs4 import BeautifulSoup
import re

with open('xkom_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

# Find all product links
all_product_links = soup.find_all('a', href=lambda x: x and '/p/' in x and 'szukaj' not in x)

print(f"Total product links found: {len(all_product_links)}")
print("="*80)

# Group by parent context
contexts = {}
for link in all_product_links:
    href = link.get('href', '')

    # Find context clues
    parent = link.parent
    context_clues = []

    for _ in range(10):  # Go up max 10 levels
        if parent:
            # Check for navigation/menu indicators
            if parent.name in ['nav', 'header', 'footer']:
                context_clues.append(parent.name)

            # Check class names
            classes = parent.get('class', [])
            for cls in classes:
                if any(keyword in str(cls).lower() for keyword in ['nav', 'menu', 'header', 'footer', 'banner', 'category']):
                    context_clues.append(f"class:{cls}")

            # Check for result/grid/listing
            for cls in classes:
                if any(keyword in str(cls).lower() for keyword in ['result', 'grid', 'list', 'product-grid']):
                    context_clues.append(f"RESULTS:{cls}")

            parent = parent.parent
        else:
            break

    # Extract product ID
    match = re.search(r'/p/(\d+)-', href)
    if match:
        product_id = match.group(1)
        context_key = tuple(context_clues) if context_clues else ('unknown',)

        if context_key not in contexts:
            contexts[context_key] = []
        contexts[context_key].append((product_id, href, link.get_text(strip=True)[:50]))

print("\nLinks grouped by context:")
print("="*80)

for context, links in sorted(contexts.items(), key=lambda x: len(x[1]), reverse=True):
    print(f"\nContext: {context}")
    print(f"Count: {len(links)}")
    print(f"Sample links:")
    for i, (pid, href, text) in enumerate(links[:3], 1):
        print(f"  {i}. ID:{pid} - {text if text else '(no text)'}")
        print(f"     {href[:80]}")
