from typing import List, Dict, Optional
from enum import Enum
import logging

from database import Database
from scrapers.base_scraper import MonitorProduct
import config

logger = logging.getLogger(__name__)


class AlertType(Enum):
    """Types of price alerts"""
    NEW_MONITOR = "new_monitor"
    PRICE_DROP_PLN = "price_drop_pln"
    PRICE_DROP_PERCENT = "price_drop_percent"
    HISTORICAL_LOW = "historical_low"
    BELOW_THRESHOLD = "below_threshold"


class PriceAlert:
    """Data class for price alerts"""

    def __init__(self, alert_type: AlertType, monitor: MonitorProduct,
                 old_price: float = None, new_price: float = None,
                 drop_pln: float = None, drop_percent: float = None):
        self.alert_type = alert_type
        self.monitor = monitor
        self.old_price = old_price
        self.new_price = new_price
        self.drop_pln = drop_pln
        self.drop_percent = drop_percent

    def __repr__(self):
        return (f"PriceAlert(type={self.alert_type.value}, "
                f"monitor={self.monitor.product_name}, "
                f"price={self.new_price or self.monitor.price} PLN)")


class PriceAnalyzer:
    """Analyzes prices and generates alerts based on configured rules"""

    def __init__(self, database: Database):
        self.db = database

    def analyze_product(self, shop: str, product: MonitorProduct) -> List[PriceAlert]:
        """
        Analyze a single product and generate alerts if needed

        Returns list of alerts (can be multiple alerts for one product)
        """
        alerts = []

        # Check if product exists in database
        existing_monitor = self.db.get_monitor_by_url(product.url)

        if not existing_monitor:
            # New monitor - add to database and create alert
            monitor_id = self.db.add_monitor(
                shop=shop,
                product_name=product.product_name,
                url=product.url,
                resolution=product.resolution,
                panel_type=product.panel_type,
                size_inches=product.size_inches,
                initial_price=product.price
            )

            alerts.append(PriceAlert(
                alert_type=AlertType.NEW_MONITOR,
                monitor=product
            ))

            logger.info(f"New monitor found: {product.product_name} at {product.price} PLN")

            # Check if new monitor is already below threshold
            if product.price <= config.THRESHOLD_PRICE_PLN:
                alerts.append(PriceAlert(
                    alert_type=AlertType.BELOW_THRESHOLD,
                    monitor=product,
                    new_price=product.price
                ))
                self.db.mark_threshold_notified(monitor_id)

        else:
            # Existing monitor - check for price changes
            monitor_id = existing_monitor['id']
            old_price = self.db.get_latest_price(monitor_id)
            new_price = product.price

            # Update last_seen timestamp
            self.db.update_monitor_last_seen(monitor_id)

            # Only proceed if price changed
            if old_price != new_price:
                # Add new price to history
                self.db.add_price_record(monitor_id, new_price)

                # Calculate price drop
                drop_pln = old_price - new_price
                drop_percent = (drop_pln / old_price) * 100 if old_price > 0 else 0

                logger.info(
                    f"Price change for {product.product_name}: "
                    f"{old_price} PLN -> {new_price} PLN "
                    f"(drop: {drop_pln:.2f} PLN, {drop_percent:.1f}%)"
                )

                # Check for price drop alerts (only if price decreased)
                if drop_pln > 0:
                    # Check PLN drop threshold
                    if drop_pln >= config.MIN_PRICE_DROP_PLN:
                        alerts.append(PriceAlert(
                            alert_type=AlertType.PRICE_DROP_PLN,
                            monitor=product,
                            old_price=old_price,
                            new_price=new_price,
                            drop_pln=drop_pln,
                            drop_percent=drop_percent
                        ))

                    # Check percent drop threshold
                    if drop_percent >= config.MIN_PRICE_DROP_PERCENT:
                        # Only add if not already added for PLN drop
                        if not any(a.alert_type == AlertType.PRICE_DROP_PLN for a in alerts):
                            alerts.append(PriceAlert(
                                alert_type=AlertType.PRICE_DROP_PERCENT,
                                monitor=product,
                                old_price=old_price,
                                new_price=new_price,
                                drop_pln=drop_pln,
                                drop_percent=drop_percent
                            ))

                    # Check for historical low
                    lowest_price = self.db.get_lowest_price(monitor_id)
                    if new_price < lowest_price:
                        self.db.update_lowest_price(monitor_id, new_price)
                        alerts.append(PriceAlert(
                            alert_type=AlertType.HISTORICAL_LOW,
                            monitor=product,
                            old_price=lowest_price,
                            new_price=new_price
                        ))

                # Check below threshold (only once when crossing threshold)
                if (new_price <= config.THRESHOLD_PRICE_PLN and
                    old_price > config.THRESHOLD_PRICE_PLN and
                    not self.db.is_threshold_notified(monitor_id)):

                    alerts.append(PriceAlert(
                        alert_type=AlertType.BELOW_THRESHOLD,
                        monitor=product,
                        old_price=old_price,
                        new_price=new_price
                    ))
                    self.db.mark_threshold_notified(monitor_id)

        return alerts

    def analyze_products(self, shop: str, products: List[MonitorProduct]) -> List[PriceAlert]:
        """
        Analyze multiple products and generate all alerts

        Args:
            shop: Name of the shop (xkom, morele, mediamarkt)
            products: List of MonitorProduct objects

        Returns:
            List of all generated alerts
        """
        all_alerts = []

        logger.info(f"Analyzing {len(products)} products from {shop}")

        for product in products:
            try:
                alerts = self.analyze_product(shop, product)
                all_alerts.extend(alerts)
            except Exception as e:
                logger.error(f"Error analyzing product {product.product_name}: {e}", exc_info=True)
                continue

        logger.info(f"Generated {len(all_alerts)} alerts from {shop}")
        return all_alerts
