import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).with_name("aqms.db")


def get_connection():
    conn = sqlite3.connect(DB_PATH, timeout=10)
    conn.row_factory = sqlite3.Row
    return conn


def init_database():
    with get_connection() as conn:
        conn.execute("""
            CREATE TABLE IF NOT EXISTS sensor_readings (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                location TEXT,
                co_raw INTEGER,
                co_voltage REAL,
                co_ppm REAL,
                mq135_raw INTEGER,
                mq135_voltage REAL,
                mq135_ppm REAL,
                iaqi INTEGER,
                category TEXT
            )
        """)
        conn.commit()


def save_reading(r):
    with get_connection() as conn:
        conn.execute("""
            INSERT INTO sensor_readings
            (timestamp, location, co_raw, co_voltage, co_ppm,
             mq135_raw, mq135_voltage, mq135_ppm, iaqi, category)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """, (
            r["timestamp"], r["location"], r["co_raw"], r["co_voltage"], r["co_ppm"],
            r["mq135_raw"], r["mq135_voltage"], r["mq135_ppm"], r["iaqi"], r["category"]
        ))
        conn.commit()


def get_recent_readings(limit=100):
    with get_connection() as conn:
        rows = conn.execute(
            "SELECT * FROM sensor_readings ORDER BY id DESC LIMIT ?", (limit,)
        ).fetchall()
    return [dict(row) for row in rows]


def get_statistics():
    with get_connection() as conn:
        row = conn.execute("""
            SELECT COUNT(*) AS total,
                   ROUND(AVG(iaqi), 1) AS average_iaqi,
                   MAX(iaqi) AS highest_iaqi,
                   MIN(iaqi) AS lowest_iaqi
            FROM sensor_readings
        """).fetchone()
    return dict(row)
