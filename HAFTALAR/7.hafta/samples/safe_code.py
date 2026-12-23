from pathlib import Path
import sqlite3


def calculate_discounted_price(price: float, discount_rate: float) -> float:
    if price < 0:
        raise ValueError("Fiyat negatif olamaz.")
    if not (0.0 <= discount_rate <= 1.0):
        raise ValueError("İndirim oranı 0.0 ile 1.0 arasında olmalıdır.")
    return round(price * (1.0 - discount_rate), 2)


def fetch_order_total(db_path: Path, order_id: int) -> float | None:
    with sqlite3.connect(db_path) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT total FROM orders WHERE id = ?", (order_id,))
        row = cursor.fetchone()
        return float(row[0]) if row else None
