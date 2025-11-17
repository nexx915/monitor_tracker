import asyncio
from telegram import Bot
from telegram.error import TelegramError
from typing import List, Dict
import logging

from price_analyzer import PriceAlert, AlertType
import config

logger = logging.getLogger(__name__)


class TelegramNotifier:
    """Handles sending notifications via Telegram"""

    def __init__(self):
        self.bot_token = config.TELEGRAM_BOT_TOKEN
        self.chat_id = config.TELEGRAM_CHAT_ID
        self.bot = None

        if not self.bot_token or not self.chat_id:
            logger.warning("Telegram credentials not configured. Notifications will be skipped.")
        else:
            self.bot = Bot(token=self.bot_token)

    def _format_new_monitor_message(self, alert: PriceAlert) -> str:
        """Format message for new monitor alert"""
        monitor = alert.monitor
        msg = f"<b>🆕 Nowy monitor OLED!</b>\n\n"
        msg += f"<b>{monitor.product_name}</b>\n\n"
        msg += f"💰 Cena: <b>{monitor.price:.2f} PLN</b>\n"

        if monitor.resolution:
            msg += f"📺 Rozdzielczość: {monitor.resolution}\n"
        if monitor.panel_type:
            msg += f"🖥 Panel: {monitor.panel_type}\n"
        if monitor.size_inches:
            msg += f"📏 Przekątna: {monitor.size_inches}\"\n"

        msg += f"\n🔗 <a href=\"{monitor.url}\">Zobacz ofertę</a>"
        return msg

    def _format_price_drop_message(self, alert: PriceAlert) -> str:
        """Format message for price drop alert"""
        monitor = alert.monitor
        msg = f"<b>📉 Spadek ceny!</b>\n\n"
        msg += f"<b>{monitor.product_name}</b>\n\n"
        msg += f"💰 Stara cena: <s>{alert.old_price:.2f} PLN</s>\n"
        msg += f"💰 Nowa cena: <b>{alert.new_price:.2f} PLN</b>\n\n"
        msg += f"📊 Spadek: <b>{alert.drop_pln:.2f} PLN ({alert.drop_percent:.1f}%)</b>\n"

        if monitor.resolution:
            msg += f"📺 {monitor.resolution}\n"
        if monitor.panel_type:
            msg += f"🖥 {monitor.panel_type}\n"

        msg += f"\n🔗 <a href=\"{monitor.url}\">Zobacz ofertę</a>"
        return msg

    def _format_historical_low_message(self, alert: PriceAlert) -> str:
        """Format message for historical low alert"""
        monitor = alert.monitor
        msg = f"<b>🔥 NOWE HISTORYCZNE MINIMUM!</b>\n\n"
        msg += f"<b>{monitor.product_name}</b>\n\n"
        msg += f"💰 Poprzednie minimum: <s>{alert.old_price:.2f} PLN</s>\n"
        msg += f"💰 Nowa cena: <b>{alert.new_price:.2f} PLN</b>\n\n"

        if monitor.resolution:
            msg += f"📺 {monitor.resolution}\n"
        if monitor.panel_type:
            msg += f"🖥 {monitor.panel_type}\n"

        msg += f"\n🔗 <a href=\"{monitor.url}\">Zobacz ofertę</a>"
        return msg

    def _format_below_threshold_message(self, alert: PriceAlert) -> str:
        """Format message for below threshold alert"""
        monitor = alert.monitor
        price = alert.new_price if alert.new_price else monitor.price

        msg = f"<b>🎯 Cena poniżej progu {config.THRESHOLD_PRICE_PLN} PLN!</b>\n\n"
        msg += f"<b>{monitor.product_name}</b>\n\n"
        msg += f"💰 Cena: <b>{price:.2f} PLN</b>\n\n"

        if monitor.resolution:
            msg += f"📺 {monitor.resolution}\n"
        if monitor.panel_type:
            msg += f"🖥 {monitor.panel_type}\n"

        msg += f"\n🔗 <a href=\"{monitor.url}\">Zobacz ofertę</a>"
        return msg

    def _format_scan_summary(self, stats: Dict) -> str:
        """Format scan summary message"""
        msg = f"<b>📊 Podsumowanie skanowania</b>\n\n"
        msg += f"🏪 Sklepy: {stats.get('shops_scanned', 0)}\n"
        msg += f"📦 Produkty: {stats.get('products_found', 0)}\n"
        msg += f"✅ Po filtrach: {stats.get('products_filtered', 0)}\n"
        msg += f"🔔 Alerty: {stats.get('alerts_generated', 0)}\n"

        if stats.get('errors', 0) > 0:
            msg += f"⚠️ Błędy: {stats['errors']}\n"

        return msg

    def _format_alert_message(self, alert: PriceAlert) -> str:
        """Format alert message based on type"""
        if alert.alert_type == AlertType.NEW_MONITOR:
            return self._format_new_monitor_message(alert)
        elif alert.alert_type in [AlertType.PRICE_DROP_PLN, AlertType.PRICE_DROP_PERCENT]:
            return self._format_price_drop_message(alert)
        elif alert.alert_type == AlertType.HISTORICAL_LOW:
            return self._format_historical_low_message(alert)
        elif alert.alert_type == AlertType.BELOW_THRESHOLD:
            return self._format_below_threshold_message(alert)
        else:
            return f"Unknown alert type: {alert.alert_type}"

    async def _send_message_async(self, message: str):
        """Send message asynchronously"""
        try:
            await self.bot.send_message(
                chat_id=self.chat_id,
                text=message,
                parse_mode='HTML',
                disable_web_page_preview=True
            )
            logger.info("Telegram message sent successfully")
        except TelegramError as e:
            logger.error(f"Failed to send Telegram message: {e}")
            raise

    def send_message(self, message: str):
        """Send message synchronously (wrapper for async method)"""
        if not self.bot:
            logger.warning("Telegram bot not configured, skipping notification")
            return

        try:
            asyncio.run(self._send_message_async(message))
        except Exception as e:
            logger.error(f"Error sending Telegram message: {e}", exc_info=True)

    def send_alert(self, alert: PriceAlert):
        """Send single alert"""
        message = self._format_alert_message(alert)
        self.send_message(message)
        logger.info(f"Sent alert: {alert.alert_type.value} for {alert.monitor.product_name}")

    def send_alerts(self, alerts: List[PriceAlert]):
        """Send multiple alerts"""
        if not alerts:
            logger.info("No alerts to send")
            return

        logger.info(f"Sending {len(alerts)} alerts via Telegram")

        for alert in alerts:
            try:
                self.send_alert(alert)
                # Small delay to avoid rate limiting
                import time
                time.sleep(1)
            except Exception as e:
                logger.error(f"Failed to send alert: {e}", exc_info=True)
                continue

    def send_scan_summary(self, stats: Dict):
        """Send scan summary"""
        message = self._format_scan_summary(stats)
        self.send_message(message)
        logger.info("Sent scan summary")
