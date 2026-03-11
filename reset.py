import sqlite3
import os
from datetime import datetime, timedelta

DB_PATH = os.path.join(os.path.dirname(__file__), "turf_booking.db")

def reset_database():
    conn = sqlite3.connect(DB_PATH)
    conn.execute("DROP TABLE IF EXISTS slots")
    conn.execute("""
        CREATE TABLE slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_date TEXT NOT NULL,
            slot_time TEXT NOT NULL,
            booked_by TEXT DEFAULT NULL,
            phone TEXT DEFAULT NULL,
            booking_ref TEXT DEFAULT NULL
        )
    """)

    today = datetime.today().date()
    for day_offset in range(5):
        date = (today + timedelta(days=day_offset)).isoformat()
        for hour in range(16, 23, 2):
            start = datetime.strptime(f"{hour}:00", "%H:%M")
            end = start + timedelta(hours=2)
            slot = f"{start.strftime('%I:%M %p')} - {end.strftime('%I:%M %p')}"
            conn.execute("INSERT INTO slots (slot_date, slot_time) VALUES (?, ?)", (date, slot))

    conn.commit()
    conn.close()
    print("Database reset successfully.")

if __name__ == "__main__":
    reset_database()
