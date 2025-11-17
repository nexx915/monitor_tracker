#!/usr/bin/env python3
"""Inspect MediaMarkt HTML structure"""

from bs4 import BeautifulSoup

with open('mediamarkt_page.html', 'r', encoding='utf-8') as f:
    html = f.read()

soup = BeautifulSoup(html, 'html.parser')

print("="*80)
print("Looking for product cards...")
print("="*80)

# Find article tags
articles = soup.find_all('article')
print(f"\nFound {len(articles)} article tags")

if articles:
    print(f"\nFirst article structure (first 2000 chars):")
    print(articles[0].prettify()[:2000])
    print("...")

    print(f"\nFirst article classes: {articles[0].get('class', [])}")

    # Look for product name
    print("\n" + "="*80)
    print("Looking for product names in first article...")
    print("="*80)

    # Try different selectors
    name_selectors = [
        ('h1', soup.find_all('h1')),
        ('h2', articles[0].find_all('h2')),
        ('h3', articles[0].find_all('h3')),
        ('h4', articles[0].find_all('h4')),
        ('span with product/title', articles[0].find_all('span', class_=lambda x: x and ('product' in str(x).lower() or 'title' in str(x).lower()))),
        ('div with title', articles[0].find_all('div', class_=lambda x: x and 'title' in str(x).lower())),
    ]

    for desc, elements in name_selectors:
        if elements:
            print(f"\n{desc}: Found {len(elements)}")
            for elem in elements[:2]:
                text = elem.get_text(strip=True)
                if text:
                    print(f"  - {text[:80]}")
                    print(f"    Classes: {elem.get('class', [])}")

    # Look for links
    print("\n" + "="*80)
    print("Looking for links...")
    print("="*80)
    links = articles[0].find_all('a', href=True)
    print(f"Found {len(links)} links in first article")
    for link in links[:3]:
        print(f"  - href: {link.get('href', '')[:80]}")
        text = link.get_text(strip=True)
        if text:
            print(f"    text: {text[:80]}")

    # Look for prices
    print("\n" + "="*80)
    print("Looking for prices...")
    print("="*80)
    price_elements = articles[0].find_all(string=lambda x: x and ('zł' in str(x) or '€' in str(x)))
    print(f"Found {len(price_elements)} elements with currency")
    for elem in price_elements[:5]:
        print(f"  - {str(elem).strip()[:80]}")
