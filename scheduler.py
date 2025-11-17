from apscheduler.schedulers.blocking import BlockingScheduler
from apscheduler.triggers.interval import IntervalTrigger
from datetime import datetime
import logging
import signal
import sys

from database import Database
from scrapers.xkom_scraper import XkomScraper
from scrapers.morele_scraper import MoreleScraper
from scrapers.mediamarkt_scraper import MediaMarktScraper
from scrapers.allegro_scraper import AllegroScraper
from price_analyzer import PriceAnalyzer
from telegram_notifier import TelegramNotifier
import config

logger = logging.getLogger(__name__)


class MonitorScheduler:
    """Manages scheduled scraping tasks"""

    def __init__(self):
        self.db = Database(config.DATABASE_PATH)
        self.analyzer = PriceAnalyzer(self.db)
        self.notifier = TelegramNotifier()
        self.scheduler = BlockingScheduler()
        self._shutdown_requested = False

        # Initialize scrapers
        self.scrapers = {
            'xkom': XkomScraper(),
            'morele': MoreleScraper(),
            'mediamarkt': MediaMarktScraper(),
            'allegro': AllegroScraper()
        }

    def _signal_handler(self, signum, frame):
        """Handle shutdown signals (Ctrl+C)"""
        if not self._shutdown_requested:
            self._shutdown_requested = True
            logger.info("\n\nShutdown requested (Ctrl+C detected)...")
            logger.info("Stopping scheduler gracefully...")
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
            sys.exit(0)

    def run_scan(self):
        """Execute a full scan of all shops"""
        logger.info("=" * 60)
        logger.info(f"Starting scan at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info("=" * 60)

        all_alerts = []
        stats = {
            'shops_scanned': 0,
            'products_found': 0,
            'products_filtered': 0,
            'alerts_generated': 0,
            'errors': 0
        }

        # Scan each shop
        for shop_name, scraper in self.scrapers.items():
            try:
                logger.info(f"Scanning {shop_name}...")

                # Scrape and filter products
                products = scraper.scrape_and_filter()

                stats['shops_scanned'] += 1
                stats['products_found'] += len(scraper.scrape())  # Get unfiltered count
                stats['products_filtered'] += len(products)

                # Analyze products and generate alerts
                alerts = self.analyzer.analyze_products(shop_name, products)
                all_alerts.extend(alerts)
                stats['alerts_generated'] += len(alerts)

                logger.info(
                    f"Completed {shop_name}: "
                    f"{len(products)} products, {len(alerts)} alerts"
                )

            except Exception as e:
                logger.error(f"Error scanning {shop_name}: {e}", exc_info=True)
                stats['errors'] += 1
                continue

        # Send alerts
        if all_alerts:
            logger.info(f"Sending {len(all_alerts)} alerts...")
            self.notifier.send_alerts(all_alerts)

        # Send scan summary
        logger.info("Sending scan summary...")
        self.notifier.send_scan_summary(stats)

        logger.info("=" * 60)
        logger.info(f"Scan completed at {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Total alerts: {stats['alerts_generated']}")
        logger.info("=" * 60)

    def start(self):
        """Start the scheduler"""
        # Register signal handlers for graceful shutdown
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)

        logger.info(f"Starting scheduler with {config.SCAN_INTERVAL_MINUTES} minute interval")

        # Add job to run every N minutes
        self.scheduler.add_job(
            func=self.run_scan,
            trigger=IntervalTrigger(minutes=config.SCAN_INTERVAL_MINUTES),
            id='monitor_scan',
            name='Monitor Price Scan',
            replace_existing=True
        )

        # Run initial scan immediately
        logger.info("Running initial scan...")
        self.run_scan()

        # Start scheduler (blocks execution)
        logger.info("Scheduler started. Press Ctrl+C to exit.")
        try:
            self.scheduler.start()
        except (KeyboardInterrupt, SystemExit):
            logger.info("\nScheduler stopped by user")
            if self.scheduler.running:
                self.scheduler.shutdown(wait=False)
