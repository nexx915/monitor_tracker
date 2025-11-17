#!/usr/bin/env python3
"""Simple database viewer for monitors.db"""

import sqlite3
from datetime import datetime

def view_database():
    """Display contents of monitors.db"""

    try:
        conn = sqlite3.connect('monitors.db')
        cursor = conn.cursor()

        # Get all monitors with latest price
        print("\n" + "="*80)
        print("CURRENT MONITORS IN DATABASE")
        print("="*80)

        cursor.execute("""
            SELECT
                m.product_name,
                m.shop,
                m.lowest_price,
                m.panel_type,
                m.size_inches,
                m.resolution,
                m.last_seen,
                (SELECT ph.price FROM price_history ph
                 WHERE ph.monitor_id = m.id
                 ORDER BY ph.timestamp DESC LIMIT 1) as latest_price
            FROM monitors m
            ORDER BY latest_price
        """)

        monitors = cursor.fetchall()

        if not monitors:
            print("No monitors in database yet.")
        else:
            for i, (name, shop, lowest, panel, size, res, last_seen, latest_price) in enumerate(monitors, 1):
                print(f"\n{i}. {name}")
                print(f"   Shop: {shop}")
                print(f"   Latest Price: {latest_price} PLN")
                print(f"   Lowest Price: {lowest} PLN")
                print(f"   Panel: {panel or 'Unknown'}")
                print(f"   Size: {size}\"" if size else "   Size: Unknown")
                print(f"   Resolution: {res or 'Unknown'}")
                print(f"   Last Seen: {last_seen}")

        print(f"\nTotal monitors: {len(monitors)}")

        # Get price history count
        cursor.execute("SELECT COUNT(*) FROM price_history")
        history_count = cursor.fetchone()[0]
        print(f"Total price records: {history_count}")

        # Show recent price changes
        print("\n" + "="*80)
        print("RECENT PRICE CHANGES (Last 10)")
        print("="*80)

        cursor.execute("""
            SELECT ph.product_name, ph.price, ph.timestamp, m.shop
            FROM price_history ph
            LEFT JOIN monitors m ON ph.product_name = m.product_name
            ORDER BY ph.timestamp DESC
            LIMIT 10
        """)

        history = cursor.fetchall()

        if history:
            for name, price, timestamp, shop in history:
                print(f"\n{timestamp} - {shop}")
                print(f"  {name}")
                print(f"  Price: {price} PLN")
        else:
            print("No price history yet.")

        conn.close()

    except sqlite3.Error as e:
        print(f"Database error: {e}")
    except FileNotFoundError:
        print("Database file 'monitors.db' not found. Run the bot first to create it.")

if __name__ == '__main__':
    view_database()
