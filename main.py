#!/usr/bin/env python3
"""
Monitor Price Tracker - Main Entry Point

Scrapes Polish e-commerce sites for OLED monitors,
tracks prices, and sends Telegram alerts on deals.
"""

import logging
import sys
from pathlib import Path

import config
from scheduler import MonitorScheduler


def setup_logging():
    """Configure logging to file and console"""
    # Create logs directory if it doesn't exist
    log_dir = Path('logs')
    log_dir.mkdir(exist_ok=True)

    # Configure root logger
    logging.basicConfig(
        level=logging.INFO,
        format=config.LOG_FORMAT,
        handlers=[
            # File handler
            logging.FileHandler(
                log_dir / config.LOG_FILE,
                encoding='utf-8'
            ),
            # Console handler
            logging.StreamHandler(sys.stdout)
        ]
    )

    # Set higher log level for some noisy libraries
    logging.getLogger('selenium').setLevel(logging.WARNING)
    logging.getLogger('urllib3').setLevel(logging.WARNING)
    logging.getLogger('apscheduler').setLevel(logging.INFO)


def verify_config():
    """Verify that required configuration is present"""
    missing = []

    if not config.TELEGRAM_BOT_TOKEN:
        missing.append('TELEGRAM_BOT_TOKEN')
    if not config.TELEGRAM_CHAT_ID:
        missing.append('TELEGRAM_CHAT_ID')

    if missing:
        logging.error(
            f"Missing required configuration: {', '.join(missing)}\n"
            "Please create a .env file based on .env.example and fill in the required values."
        )
        return False

    return True


def main():
    """Main entry point"""
    print("""
====================================================
    Monitor Price Tracker - OLED Edition
====================================================
  Tracking prices on:
  - x-kom.pl
  - morele.net
  - mediamarkt.pl
  - allegro.pl
====================================================
    """)

    # Setup logging
    setup_logging()
    logger = logging.getLogger(__name__)

    logger.info("Starting Monitor Price Tracker...")

    # Verify configuration
    if not verify_config():
        logger.error("Configuration verification failed. Exiting.")
        sys.exit(1)

    logger.info(f"Configuration:")
    logger.info(f"  - Scan interval: {config.SCAN_INTERVAL_MINUTES} minutes")
    logger.info(f"  - Max price: {config.MAX_PRICE_PLN} PLN")
    logger.info(f"  - Threshold price: {config.THRESHOLD_PRICE_PLN} PLN")
    logger.info(f"  - Min price drop: {config.MIN_PRICE_DROP_PLN} PLN or {config.MIN_PRICE_DROP_PERCENT}%")
    logger.info(f"  - Target size: {config.TARGET_SIZE_INCHES}\" (±{config.SIZE_TOLERANCE_INCHES}\")")
    logger.info(f"  - Database: {config.DATABASE_PATH}")

    try:
        # Create and start scheduler
        scheduler = MonitorScheduler()
        scheduler.start()

    except KeyboardInterrupt:
        logger.info("\n\nShutdown requested by user. Goodbye!")
        sys.exit(0)

    except SystemExit:
        # Normal exit
        pass

    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)


if __name__ == '__main__':
    main()
