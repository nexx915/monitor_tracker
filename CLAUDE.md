# Monitor Price Tracker - Project Spec

## Overview
Python bot that scrapes Polish e-commerce sites for OLED monitors, tracks prices in SQLite, sends Telegram alerts on deals. Runs 24/7 with APScheduler.

## Stack
- **Scraping**: Selenium (x-kom/Cloudflare), requests+BeautifulSoup (others)
- **Database**: SQLite
- **Notifications**: python-telegram-bot
- **Scheduler**: APScheduler

## Requirements

### Shops to Scrape
1. **x-kom.pl** - uses Selenium (Cloudflare bypass)
2. **morele.net** - requests/BeautifulSoup
3. **mediamarkt.pl** - requests/BeautifulSoup

### Filters
- Panel: OLED/WOLED only
- Resolution: min 1440p or 4K
- Price: max 3000 PLN

### Data to Extract
- Product name, price, URL, resolution, panel type, size (inches)

### Alerts (Telegram)
Send notification when:
- New OLED monitor found
- Price drops ≥5% OR ≥100 PLN
- New historical low
- Price falls below 2500 PLN

### Selenium Scraper (x-kom) (or sites with cloudflare)
- Use webdriver-manager for auto ChromeDriver install
- Add anti-detection options
- Wait for Cloudflare (5-10s)
- Extract products from dynamic content

### Price Analyzer Logic
For each product:
1. Check if new → alert
2. Compare to last price:
   - Drop ≥100 PLN → alert
   - Drop ≥5% → alert
   - New historical low → alert
3. Check if price ≤2500 PLN (only once when crossing threshold) → alert

### Telegram Messages
Format with HTML:
- 🆕 New monitor
- 📉 Price drop (show old/new, %, PLN)
- 🔥 Historical low
- 🎯 Below threshold
- 📊 Scan summary
