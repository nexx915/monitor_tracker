#!/usr/bin/env python3
"""Test x-kom scraper"""

import requests
from bs4 import BeautifulSoup

url = 'https://www.x-kom.pl/szukaj?sort_by=accuracy_desc&f146-rodzaj-matrycy=161570-oled&f146-rodzaj-matrycy=322297-woled&q=monitor%20oled'

headers = {
    'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36',
    'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8',
    'Accept-Language': 'pl-PL,pl;q=0.9,en-US;q=0.8,en;q=0.7',
}

print("Testing x-kom.pl with requests...")
print(f"URL: {url}\n")

try:
    response = requests.get(url, headers=headers, timeout=15)
    print(f"Status: {response.status_code}")
    print(f"Response length: {len(response.content)} bytes")

    # Check if Cloudflare blocked us
    if 'cloudflare' in response.text.lower() or 'checking your browser' in response.text.lower():
        print("\n❌ CLOUDFLARE BLOCKED - Need Selenium")
    else:
        print("\n✅ No Cloudflare block - can use requests!")

        # Try to find products
        soup = BeautifulSoup(response.content, 'html.parser')

        # Try different selectors
        selectors = [
            ('[data-test="product-item"]', 'data-test'),
            ('.product-item', 'class'),
            ('div[class*="product"]', 'partial class'),
            ('article', 'article tag')
        ]

        for selector, desc in selectors:
            elements = soup.select(selector)
            print(f"  {desc} ({selector}): {len(elements)} elements")

        # Save HTML for inspection
        with open('xkom_test.html', 'w', encoding='utf-8') as f:
            f.write(response.text)
        print("\n✅ Saved HTML to xkom_test.html")

except requests.RequestException as e:
    print(f"\n❌ Request error: {e}")
