# Monitor Price Tracker

Python bot that scrapes Polish e-commerce sites for OLED monitors, tracks prices in SQLite, and sends Telegram alerts on deals. Runs 24/7 with APScheduler.

## Features

- **Multi-shop scraping**: x-kom.pl, morele.net, mediamarkt.pl
- **Smart filtering**: OLED/WOLED panels only, min 1440p resolution, max 3000 PLN
- **Price tracking**: SQLite database with full price history
- **Intelligent alerts**:
  - New OLED monitor discovered
  - Price drops ≥5% OR ≥100 PLN
  - New historical low price
  - Price falls below 2500 PLN threshold
- **Telegram notifications**: HTML-formatted messages with product details
- **Automated scheduling**: Scans every 30 minutes
- **Cloudflare bypass**: Selenium with anti-detection for protected sites

## Installation

1. **Clone or download this project**

2. **Install dependencies**:
```bash
pip install -r requirements.txt
```

3. **Create Telegram Bot**:
   - Open Telegram and search for [@BotFather](https://t.me/botfather)
   - Send `/newbot` and follow instructions
   - Copy the bot token
   - Start a chat with your new bot
   - Get your chat ID from [@userinfobot](https://t.me/userinfobot)

4. **Configure environment**:
```bash
# Copy example config
cp .env.example .env

# Edit .env and add your credentials
# TELEGRAM_BOT_TOKEN=your_bot_token_here
# TELEGRAM_CHAT_ID=your_chat_id_here
```

## Usage

**Start the bot**:
```bash
python main.py
```

The bot will:
1. Run an initial scan immediately
2. Continue scanning every 30 minutes
3. Send alerts to your Telegram when deals are found
4. Send scan summaries after each run
5. Run until you stop it (Ctrl+C)

## Configuration

Edit `.env` to customize:

| Variable | Default | Description |
|----------|---------|-------------|
| `SCAN_INTERVAL_MINUTES` | 30 | How often to scan (minutes) |
| `MAX_PRICE_PLN` | 3000 | Maximum price filter |
| `THRESHOLD_PRICE_PLN` | 2500 | Alert when price goes below this |
| `MIN_PRICE_DROP_PERCENT` | 5 | Alert on % drop |
| `MIN_PRICE_DROP_PLN` | 100 | Alert on PLN drop |

## Project Structure

```
monitor_tracker_cc/
├── scrapers/
│   ├── __init__.py
│   ├── base_scraper.py       # Abstract base class
│   ├── xkom_scraper.py        # Selenium scraper
│   ├── morele_scraper.py      # BeautifulSoup scraper
│   └── mediamarkt_scraper.py  # BeautifulSoup scraper
├── database.py                # SQLite database manager
├── price_analyzer.py          # Price analysis and alert logic
├── telegram_notifier.py       # Telegram notification handler
├── scheduler.py               # APScheduler setup
├── main.py                    # Entry point
├── config.py                  # Configuration loader
├── requirements.txt           # Python dependencies
├── .env.example               # Example environment config
└── CLAUDE.md                  # Project specification
```

## Database Schema

**monitors** table:
- Product information (name, URL, specs)
- First/last seen timestamps
- Lowest historical price
- Notification tracking

**price_history** table:
- Complete price history for all products
- Timestamp for each price point

## Logs

Logs are saved to `logs/monitor_tracker.log` and printed to console.

## Troubleshooting

**Selenium errors**:
- ChromeDriver is auto-installed via webdriver-manager
- Ensure Chrome browser is installed on your system

**Telegram not working**:
- Verify bot token and chat ID in `.env`
- Ensure you've started a chat with your bot

**No products found**:
- Website HTML structure may have changed
- Check logs for scraping errors
- Selectors may need updating in scraper files

## License

This project is for educational purposes. Respect website terms of service and rate limiting.
