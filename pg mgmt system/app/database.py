"""
app/database.py
Database connection, table creation, and demo data.
"""

import sqlite3
import os

DB_PATH = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "SATYA ELITE.db")


def get_conn():
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    conn = get_conn()
    c = conn.cursor()

    c.execute("""CREATE TABLE IF NOT EXISTS rooms (
        room_id      INTEGER PRIMARY KEY AUTOINCREMENT,
        room_number  TEXT NOT NULL UNIQUE,
        floor        INTEGER NOT NULL,
        room_type    TEXT NOT NULL,
        is_ac        INTEGER DEFAULT 0,
        monthly_rent REAL NOT NULL,
        status       TEXT DEFAULT 'Vacant',
        description  TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS tenants (
        tenant_id         INTEGER PRIMARY KEY AUTOINCREMENT,
        name              TEXT NOT NULL,
        phone             TEXT NOT NULL UNIQUE,
        email             TEXT,
        password          TEXT NOT NULL DEFAULT 'pass123',
        aadhar            TEXT,
        emergency_contact TEXT,
        room_id           INTEGER REFERENCES rooms(room_id),
        move_in_date      TEXT NOT NULL,
        move_out_date     TEXT,
        security_deposit  REAL DEFAULT 0,
        status            TEXT DEFAULT 'Active',
        profile_photo     TEXT DEFAULT 'default_profile.png'
    )""")

    # Simple migration: add profile_photo if column doesn't exist
    try:
        c.execute("ALTER TABLE tenants ADD COLUMN profile_photo TEXT DEFAULT 'default_profile.png'")
    except sqlite3.OperationalError:
        # column already exists
        pass

    c.execute("""CREATE TABLE IF NOT EXISTS payments (
        payment_id INTEGER PRIMARY KEY AUTOINCREMENT,
        tenant_id  INTEGER NOT NULL REFERENCES tenants(tenant_id),
        room_id    INTEGER NOT NULL REFERENCES rooms(room_id),
        amount     REAL NOT NULL,
        month      TEXT NOT NULL,
        paid_date  TEXT,
        due_date   TEXT NOT NULL,
        method     TEXT,
        status     TEXT DEFAULT 'Pending',
        notes      TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS gateway_orders (
        gateway_order_pk INTEGER PRIMARY KEY AUTOINCREMENT,
        payment_id       INTEGER NOT NULL UNIQUE REFERENCES payments(payment_id),
        tenant_id        INTEGER NOT NULL REFERENCES tenants(tenant_id),
        gateway_order_id TEXT NOT NULL UNIQUE,
        gateway_payment_id TEXT UNIQUE,
        status           TEXT NOT NULL DEFAULT 'created',
        created_at       TEXT NOT NULL,
        paid_at          TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS maintenance (
        request_id  INTEGER PRIMARY KEY AUTOINCREMENT,
        room_id     INTEGER REFERENCES rooms(room_id),
        tenant_id   INTEGER REFERENCES tenants(tenant_id),
        issue       TEXT NOT NULL,
        reported_on TEXT NOT NULL,
        resolved_on TEXT,
        status      TEXT DEFAULT 'Open',
        priority    TEXT DEFAULT 'Medium',
        notes       TEXT
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS notices (
        notice_id  INTEGER PRIMARY KEY AUTOINCREMENT,
        title      TEXT NOT NULL,
        message    TEXT NOT NULL,
        created_on TEXT NOT NULL,
        category   TEXT DEFAULT 'General'
    )""")

    c.execute("""CREATE TABLE IF NOT EXISTS inquiries (
        inquiry_id INTEGER PRIMARY KEY AUTOINCREMENT,
        name TEXT NOT NULL,
        phone TEXT NOT NULL,
        pg_preference TEXT NOT NULL,
        message TEXT,
        status TEXT DEFAULT 'Pending',
        created_at TEXT NOT NULL
    )""")

    conn.commit()
    conn.close()
    _seed()


def _seed():
    conn = get_conn()
    if conn.execute("SELECT COUNT(*) FROM rooms").fetchone()[0] > 0:
        conn.close()
        return

    conn.executemany(
        "INSERT INTO rooms (room_number,floor,room_type,is_ac,monthly_rent,status) VALUES (?,?,?,?,?,?)",
        [
            ("101", 1, "Single",  0, 7000,  "Occupied"),
            ("102", 1, "Double",  0, 8000,  "Occupied"),
            ("103", 1, "Triple",  0, 6000,  "Occupied"),
            ("104", 1, "Double",  0, 8000,  "Vacant"),
            ("105", 1, "Single",  0, 7000,  "Occupied"),
            ("201", 2, "Single",  0, 7500,  "Occupied"),
            ("204", 2, "Double",  1, 9500,  "Occupied"),
            ("207", 2, "Single",  1, 8500,  "Maintenance"),
            ("210", 2, "Double",  1, 9500,  "Occupied"),
            ("212", 2, "Triple",  0, 6000,  "Vacant"),
            ("301", 3, "Triple",  0, 6000,  "Occupied"),
            ("315", 3, "Double",  0, 8000,  "Occupied"),
            ("403", 4, "Double",  1, 9000,  "Occupied"),
            ("410", 4, "Double",  0, 8000,  "Maintenance"),
        ]
    )

    conn.executemany(
        """INSERT INTO tenants
           (name,phone,email,password,aadhar,emergency_contact,room_id,move_in_date,security_deposit)
           VALUES (?,?,?,?,?,?,?,?,?)""",
        [
            ("Rahul Kumar",  "9876543210", "rahul@email.com",  "pass123", "1234-5678-9012", "9900000001", 1,  "2025-01-10", 14000),
            ("Priya Sharma", "9765432109", "priya@email.com",  "pass123", "2345-6789-0123", "9900000002", 2,  "2025-03-15", 16000),
            ("Amit Mehta",   "9654321098", "amit@email.com",   "pass123", "3456-7890-1234", "9900000003", 11, "2025-02-01", 12000),
            ("Neha Joshi",   "9543210987", "neha@email.com",   "pass123", "4567-8901-2345", "9900000004", 13, "2024-11-20", 18000),
            ("Kiran Rao",    "9432109876", "kiran@email.com",  "pass123", "5678-9012-3456", "9900000005", 3,  "2026-04-17", 14000),
            ("Suresh Patel", "9321098765", "suresh@email.com", "pass123", "6789-0123-4567", "9900000006", 7,  "2024-10-05", 19000),
            ("Ananya Singh", "9210987654", "ananya@email.com", "pass123", "7890-1234-5678", "9900000007", 12, "2024-12-01", 16000),
            ("Deepak Verma", "9109876543", "deepak@email.com", "pass123", "8901-2345-6789", "9900000008", 6,  "2024-08-10", 15000),
        ]
    )

    conn.executemany(
        "INSERT INTO payments (tenant_id,room_id,amount,month,paid_date,due_date,method,status) VALUES (?,?,?,?,?,?,?,?)",
        [
            (1, 1,  7000, "April 2026", None,         "2026-04-01", None,   "Overdue"),
            (2, 2,  8000, "April 2026", None,         "2026-04-01", None,   "Pending"),
            (3, 11, 6000, "April 2026", None,         "2026-04-25", None,   "Pending"),
            (4, 13, 9000, "April 2026", "2026-04-05", "2026-04-01", "UPI",  "Paid"),
            (5, 3,  7000, "April 2026", None,         "2026-04-30", None,   "Pending"),
            (6, 7,  9500, "April 2026", "2026-04-03", "2026-04-01", "NEFT", "Paid"),
            (7, 12, 8000, "April 2026", "2026-04-04", "2026-04-01", "UPI",  "Paid"),
            (8, 6,  7500, "April 2026", "2026-04-06", "2026-04-01", "Cash", "Paid"),
        ]
    )

    conn.executemany(
        "INSERT INTO maintenance (room_id,tenant_id,issue,reported_on,status,priority) VALUES (?,?,?,?,?,?)",
        [
            (7,  6,    "AC not cooling",          "2026-04-18", "Open",        "High"),
            (14, None, "Plumbing — pipe leak",    "2026-04-15", "In-Progress", "Medium"),
            (2,  2,    "Window latch broken",     "2026-04-08", "Resolved",    "Low"),
            (1,  1,    "Fan making noise",        "2026-04-10", "Resolved",    "Low"),
        ]
    )

    conn.executemany(
        "INSERT INTO notices (title,message,created_on,category) VALUES (?,?,?,?)",
        [
            ("Rent Due — April 2026",   "Please pay April rent by the 5th to avoid late fees.",    "2026-04-01", "Rent"),
            ("Water Off on 20 Apr",     "Water supply off 6am–10am on 20 Apr for tank cleaning.",  "2026-04-18", "General"),
            ("No Noise After 10 PM",    "Maintain silence after 10 PM. Strict action otherwise.",  "2026-04-05", "Rules"),
            ("Welcome Kiran Rao!",      "Please welcome our new resident in Room 103.",             "2026-04-17", "Event"),
        ]
    )

    conn.executemany(
        "INSERT INTO inquiries (name,phone,pg_preference,message,status,created_at) VALUES (?,?,?,?,?,?)",
        [
            ("Aarav Sharma", "9012345678", "Boys PG", "Looking for a single room.", "Pending", "2026-04-26"),
            ("Simran Kaur", "9876123450", "Girls PG", "Do you have double sharing available?", "Contacted", "2026-04-25"),
        ]
    )

    conn.commit()
    conn.close()
