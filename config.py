import os
from dotenv import load_dotenv

load_dotenv()

# Telegram Configuration
TELEGRAM_BOT_TOKEN = os.getenv('TELEGRAM_BOT_TOKEN')
TELEGRAM_CHAT_ID = os.getenv('TELEGRAM_CHAT_ID')

# Database Configuration
DATABASE_PATH = os.getenv('DATABASE_PATH', 'monitors.db')

# Scraping Configuration
SCAN_INTERVAL_MINUTES = int(os.getenv('SCAN_INTERVAL_MINUTES', '30'))
MAX_PRICE_PLN = int(os.getenv('MAX_PRICE_PLN', '3000'))
THRESHOLD_PRICE_PLN = int(os.getenv('THRESHOLD_PRICE_PLN', '2500'))
MIN_PRICE_DROP_PERCENT = float(os.getenv('MIN_PRICE_DROP_PERCENT', '5'))
MIN_PRICE_DROP_PLN = int(os.getenv('MIN_PRICE_DROP_PLN', '100'))

# Monitor Size Filter (27" = 26.5" - 28.4" category)
TARGET_SIZE_INCHES = float(os.getenv('TARGET_SIZE_INCHES', '27'))
SIZE_TOLERANCE_INCHES = float(os.getenv('SIZE_TOLERANCE_INCHES', '1.4'))  # Allows 26.5"-28.4"

# Selenium Configuration
SELENIUM_WAIT_TIME = int(os.getenv('SELENIUM_WAIT_TIME', '10'))
CLOUDFLARE_WAIT_TIME = int(os.getenv('CLOUDFLARE_WAIT_TIME', '7'))

# Shop URLs - with OLED filters applied
SHOP_URLS = {
    'xkom': 'https://www.x-kom.pl/szukaj?sort_by=accuracy_desc&f146-rodzaj-matrycy=161570-oled&f146-rodzaj-matrycy=322297-woled&q=monitor%20oled',
    'morele': 'https://www.morele.net/kategoria/monitory-523/,,,,,,,,0,,,,28248O1117159.2261851/1/?q=oled',
    'mediamarkt': 'https://mediamarkt.pl/pl/category/monitory-25887.html?displayResolution=2560%20x%201440%20(WQHD)%20OR%203840%20x%202160%20(4K%20UHD)&panelType=OLED',
    'allegro': 'https://allegro.pl/kategoria/monitory-komputerowe-monitory-260041?string=monitor%20oled&strategy=NO_FALLBACK&stan=nowe&price_from=1500&price_to=3000&rodzaj-podswietlania=OLED&rozdzielczosc-natywna=2560%20x%201440&rozdzielczosc-natywna=3840%20x%202160&typ-matrycy=OLED'
}

# Logging Configuration
LOG_FORMAT = '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
LOG_FILE = 'monitor_tracker.log'
