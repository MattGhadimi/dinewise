"""
Database module for DineWise.

Implements the full 6-table relational schema described in the midterm
presentation: Users, Wishlist, Reviews, Restaurant, Notification, Event.

Uses SQLite with parameterized queries (no string concatenation) to prevent
SQL injection. Foreign keys are enabled to enforce relational integrity.
"""

import sqlite3
from contextlib import contextmanager
from config import DATABASE_PATH


@contextmanager
def get_db():
    """
    Context manager that yields a SQLite connection with foreign keys enabled
    and rows accessible as dictionaries. Auto-commits on success, rolls back
    on exception, and always closes the connection.
    """
    conn = sqlite3.connect(DATABASE_PATH)
    conn.row_factory = sqlite3.Row  # rows behave like dicts
    conn.execute("PRAGMA foreign_keys = ON")
    try:
        yield conn
        conn.commit()
    except Exception:
        conn.rollback()
        raise
    finally:
        conn.close()


def init_db():
    """
    Creates all six tables if they don't already exist. Called on app startup.

    The schema follows 3rd Normal Form (3NF):
      - No repeating groups
      - All non-key attributes depend on the full primary key
      - No transitive dependencies
    """
    with get_db() as conn:
        c = conn.cursor()

        # ---------- USERS ----------
        # Decouples PII from auth - we only store a Firebase UID, never a password
        c.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id      INTEGER PRIMARY KEY AUTOINCREMENT,
                name         TEXT NOT NULL,
                email        TEXT UNIQUE NOT NULL,
                firebase_uid TEXT UNIQUE,
                created_at   DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ---------- RESTAURANT (local cache of Yelp data) ----------
        # Acts as a cache so we don't hammer the Yelp API every request
        c.execute("""
            CREATE TABLE IF NOT EXISTS restaurant (
                yelp_id      TEXT PRIMARY KEY,
                name         TEXT NOT NULL,
                cuisine_type TEXT,
                price_range  TEXT,
                latitude     REAL,
                longitude    REAL,
                cached_at    DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ---------- WISHLIST ----------
        c.execute("""
            CREATE TABLE IF NOT EXISTS wishlist (
                wishlist_id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                yelp_id     TEXT NOT NULL,
                date_added  DATETIME DEFAULT CURRENT_TIMESTAMP,
                UNIQUE(user_id, yelp_id),
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        """)
        # Index on yelp_id for O(log n) lookups (effectively O(1) for small N)
        c.execute("CREATE INDEX IF NOT EXISTS idx_wishlist_yelp ON wishlist(yelp_id)")

        # ---------- REVIEWS (user-generated, in-app reviews) ----------
        c.execute("""
            CREATE TABLE IF NOT EXISTS reviews (
                review_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id    INTEGER NOT NULL,
                yelp_id    TEXT NOT NULL,
                rating     INTEGER CHECK(rating >= 1 AND rating <= 5),
                comment    TEXT,
                timestamp  DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE
            )
        """)

        # ---------- EVENT (promotions, gatherings) ----------
        c.execute("""
            CREATE TABLE IF NOT EXISTS event (
                event_id    INTEGER PRIMARY KEY AUTOINCREMENT,
                yelp_id     TEXT,
                title       TEXT NOT NULL,
                description TEXT,
                expiry_date DATETIME,
                created_at  DATETIME DEFAULT CURRENT_TIMESTAMP
            )
        """)

        # ---------- NOTIFICATION ----------
        c.execute("""
            CREATE TABLE IF NOT EXISTS notification (
                notif_id  INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id   INTEGER NOT NULL,
                event_id  INTEGER,
                message   TEXT NOT NULL,
                is_read   BOOLEAN DEFAULT 0,
                timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id) ON DELETE CASCADE,
                FOREIGN KEY (event_id) REFERENCES event(event_id) ON DELETE SET NULL
            )
        """)

        # ---------- Seed a demo user so the wishlist/notifications work out-of-box ----------
        c.execute("""
            INSERT OR IGNORE INTO users (user_id, name, email, firebase_uid)
            VALUES (1, 'Demo User', 'demo@nyu.edu', 'demo_firebase_uid_001')
        """)

        # ---------- Seed a few demo events so notifications screen isn't empty ----------
        c.execute("SELECT COUNT(*) FROM event")
        if c.fetchone()[0] == 0:
            c.executemany("""
                INSERT INTO event (yelp_id, title, description, expiry_date)
                VALUES (?, ?, ?, datetime('now', '+30 days'))
            """, [
                ("katzs-delicatessen-new-york", "20% Off Pastrami Sandwich",
                 "This week only at Katz's Deli — show your DineWise wishlist."),
                ("luigis-pizza", "Buy 1 Get 1 Free Slices",
                 "Daily 5-7pm happy hour deal at participating pizza spots."),
                ("brooklyn-pantry", "Live Jazz Night",
                 "Friday night at Brooklyn Pantry — free entry for DineWise users."),
            ])

            # Add matching notifications for the demo user
            c.executemany("""
                INSERT INTO notification (user_id, event_id, message, is_read)
                VALUES (?, ?, ?, ?)
            """, [
                (1, 1, "New deal at Katz's Deli — 20% off pastrami!", 0),
                (1, 2, "Pizza happy hour starts today at 5pm.", 0),
                (1, 3, "Don't miss Live Jazz Night at Brooklyn Pantry.", 1),
            ])
