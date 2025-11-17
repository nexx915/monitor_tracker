import sqlite3
from datetime import datetime
from typing import List, Optional, Dict
import logging

logger = logging.getLogger(__name__)


class Database:
    """Manages SQLite database for monitor price tracking"""

    def __init__(self, db_path: str):
        self.db_path = db_path
        self._init_database()

    def _init_database(self):
        """Initialize database with required tables"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        # Monitors table - stores product information
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS monitors (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                shop TEXT NOT NULL,
                product_name TEXT NOT NULL,
                url TEXT NOT NULL UNIQUE,
                resolution TEXT,
                panel_type TEXT,
                size_inches REAL,
                first_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                last_seen TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                lowest_price REAL,
                notified_below_threshold BOOLEAN DEFAULT 0
            )
        ''')

        # Price history table
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS price_history (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                monitor_id INTEGER NOT NULL,
                price REAL NOT NULL,
                timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (monitor_id) REFERENCES monitors (id)
            )
        ''')

        # Create indexes for faster queries
        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_monitors_url
            ON monitors(url)
        ''')

        cursor.execute('''
            CREATE INDEX IF NOT EXISTS idx_price_history_monitor
            ON price_history(monitor_id, timestamp DESC)
        ''')

        conn.commit()
        conn.close()
        logger.info(f"Database initialized at {self.db_path}")

    def get_monitor_by_url(self, url: str) -> Optional[Dict]:
        """Get monitor by URL"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM monitors WHERE url = ?', (url,))
        row = cursor.fetchone()
        conn.close()

        return dict(row) if row else None

    def add_monitor(self, shop: str, product_name: str, url: str,
                   resolution: str, panel_type: str, size_inches: float,
                   initial_price: float) -> int:
        """Add new monitor to database"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO monitors
            (shop, product_name, url, resolution, panel_type, size_inches, lowest_price)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (shop, product_name, url, resolution, panel_type, size_inches, initial_price))

        monitor_id = cursor.lastrowid

        # Add initial price to history
        cursor.execute('''
            INSERT INTO price_history (monitor_id, price)
            VALUES (?, ?)
        ''', (monitor_id, initial_price))

        conn.commit()
        conn.close()

        logger.info(f"Added new monitor: {product_name} ({shop}) - {initial_price} PLN")
        return monitor_id

    def update_monitor_last_seen(self, monitor_id: int):
        """Update last_seen timestamp for monitor"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE monitors
            SET last_seen = CURRENT_TIMESTAMP
            WHERE id = ?
        ''', (monitor_id,))

        conn.commit()
        conn.close()

    def add_price_record(self, monitor_id: int, price: float):
        """Add new price record to history"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            INSERT INTO price_history (monitor_id, price)
            VALUES (?, ?)
        ''', (monitor_id, price))

        conn.commit()
        conn.close()

    def get_latest_price(self, monitor_id: int) -> Optional[float]:
        """Get latest price for a monitor"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT price FROM price_history
            WHERE monitor_id = ?
            ORDER BY timestamp DESC
            LIMIT 1
        ''', (monitor_id,))

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else None

    def get_lowest_price(self, monitor_id: int) -> Optional[float]:
        """Get historical lowest price for a monitor"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT lowest_price FROM monitors
            WHERE id = ?
        ''', (monitor_id,))

        result = cursor.fetchone()
        conn.close()

        return result[0] if result else None

    def update_lowest_price(self, monitor_id: int, price: float):
        """Update lowest price if current price is lower"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE monitors
            SET lowest_price = ?
            WHERE id = ? AND (lowest_price IS NULL OR lowest_price > ?)
        ''', (price, monitor_id, price))

        conn.commit()
        conn.close()

    def mark_threshold_notified(self, monitor_id: int):
        """Mark that threshold notification was sent for this monitor"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            UPDATE monitors
            SET notified_below_threshold = 1
            WHERE id = ?
        ''', (monitor_id,))

        conn.commit()
        conn.close()

    def is_threshold_notified(self, monitor_id: int) -> bool:
        """Check if threshold notification was already sent"""
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()

        cursor.execute('''
            SELECT notified_below_threshold FROM monitors
            WHERE id = ?
        ''', (monitor_id,))

        result = cursor.fetchone()
        conn.close()

        return bool(result[0]) if result else False

    def get_all_monitors(self) -> List[Dict]:
        """Get all monitors from database"""
        conn = sqlite3.connect(self.db_path)
        conn.row_factory = sqlite3.Row
        cursor = conn.cursor()

        cursor.execute('SELECT * FROM monitors ORDER BY last_seen DESC')
        rows = cursor.fetchall()
        conn.close()

        return [dict(row) for row in rows]
