from datetime import datetime, timedelta, date as dt_date
from config import get_connection
import uuid

def init_db():
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS slots (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            slot_date TEXT NOT NULL,
            slot_time TEXT NOT NULL,
            booked_by TEXT DEFAULT NULL,
            phone TEXT DEFAULT NULL,
            booking_ref TEXT DEFAULT NULL
        )
    """)
    conn.commit()
    conn.close()

def generate_slots():
    init_db()
    conn = get_connection()
    today = datetime.today().date()

    for i in range(5):
        date = today + timedelta(days=i)
        date_str = date.isoformat()
        cur = conn.execute("SELECT COUNT(*) FROM slots WHERE slot_date = ?", (date_str,))
        if cur.fetchone()[0] == 0:
            for hour in range(16, 23, 2):
                start = datetime.strptime(f"{hour}:00", "%H:%M")
                end = start + timedelta(hours=2)
                slot_time = f"{start.strftime('%I:%M %p')} - {end.strftime('%I:%M %p')}"
                conn.execute(
                    "INSERT INTO slots (slot_date, slot_time) VALUES (?, ?)",
                    (date_str, slot_time)
                )
    conn.commit()
    conn.close()

def get_dates():
    return [(datetime.today().date() + timedelta(days=i)).isoformat() for i in range(5)]

def get_available_slots(selected_date):
    conn = get_connection()
    cur = conn.execute(
        "SELECT id, slot_time FROM slots WHERE slot_date = ? AND booked_by IS NULL",
        (selected_date,)
    )
    all_slots = cur.fetchall()
    conn.close()

    if selected_date == dt_date.today().isoformat():
        current_time = datetime.now().time()
        filtered = []
        for slot in all_slots:
            start_str = slot["slot_time"].split(" - ")[0]
            start_obj = datetime.strptime(start_str, "%I:%M %p").time()
            if start_obj > current_time:
                filtered.append(slot)
        return filtered

    return all_slots

def book_slot(slot_id, name, phone):
    conn = get_connection()
    booking_ref = str(uuid.uuid4())[:8].upper()
    cur = conn.execute(
        "UPDATE slots SET booked_by = ?, phone = ?, booking_ref = ? WHERE id = ? AND booked_by IS NULL",
        (name, phone, booking_ref, slot_id)
    )
    conn.commit()
    success = cur.rowcount > 0
    conn.close()
    return booking_ref if success else None

def get_booking_by_ref(ref):
    conn = get_connection()
    cur = conn.execute("SELECT * FROM slots WHERE booking_ref = ?", (ref,))
    row = cur.fetchone()
    conn.close()
    return dict(row) if row else None

def cancel_booking(ref):
    conn = get_connection()
    cur = conn.execute(
        "UPDATE slots SET booked_by = NULL, phone = NULL, booking_ref = NULL WHERE booking_ref = ?",
        (ref,)
    )
    conn.commit()
    success = cur.rowcount > 0
    conn.close()
    return success

def get_all_bookings():
    conn = get_connection()
    cur = conn.execute(
        "SELECT id, slot_date, slot_time, booked_by, phone, booking_ref FROM slots WHERE booked_by IS NOT NULL ORDER BY slot_date, slot_time"
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_all_slots_with_status():
    """Returns every slot (booked + available) for admin overview."""
    conn = get_connection()
    cur = conn.execute(
        "SELECT id, slot_date, slot_time, booked_by, phone, booking_ref FROM slots ORDER BY slot_date, slot_time"
    )
    rows = [dict(r) for r in cur.fetchall()]
    conn.close()
    return rows

def get_stats():
    conn = get_connection()
    total     = conn.execute("SELECT COUNT(*) FROM slots").fetchone()[0]
    booked    = conn.execute("SELECT COUNT(*) FROM slots WHERE booked_by IS NOT NULL").fetchone()[0]
    available = total - booked
    conn.close()
    return {"total": total, "booked": booked, "available": available}

def admin_cancel_booking(ref):
    return cancel_booking(ref)
