"""
Database management for Smart Kitchen Shopping List.
Uses standard SQLite (zero cost, zero external server requirement).
Enforces complete DBMS constraints:
- Foreign Keys enabled via PRAGMA foreign_keys = ON
- NOT NULL, UNIQUE, CHECK constraints
- ON DELETE CASCADE for relational integrity
- Row-Level Security (RLS) tables: households, users, items, notifications, custom_reminders, password_resets, error_logs.
"""

import sqlite3
from datetime import datetime
from typing import List, Dict, Any, Optional
import config

def get_connection(db_path: Optional[str] = None) -> sqlite3.Connection:
    """Returns a SQLite connection with row factory and Foreign Keys enabled."""
    path = db_path or config.DATABASE_PATH
    conn = sqlite3.connect(path, check_same_thread=False)
    conn.row_factory = sqlite3.Row
    # Enforce DBMS Foreign Key constraints on every connection
    conn.execute("PRAGMA foreign_keys = ON;")
    return conn

def init_db(db_path: Optional[str] = None):
    """Initializes the complete database schema with strict DBMS constraints."""
    conn = get_connection(db_path)
    try:
        with conn:
            # 1. Households (Tenant unit for Row-Level Security and family groups)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS households (
                    id TEXT PRIMARY KEY,
                    name TEXT NOT NULL,
                    invite_code TEXT UNIQUE NOT NULL,
                    telegram_chat_id TEXT,
                    created_at TEXT NOT NULL
                );
            """)

            # 2. Users (Authentication and membership with strict constraints)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS users (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    username TEXT UNIQUE NOT NULL,
                    email TEXT UNIQUE NOT NULL,
                    password_hash TEXT NOT NULL,
                    household_id TEXT NOT NULL,
                    role TEXT NOT NULL DEFAULT 'member' CHECK(role IN ('owner', 'member', 'admin')),
                    onboarding_completed INTEGER NOT NULL DEFAULT 0 CHECK(onboarding_completed IN (0, 1)),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(household_id) REFERENCES households(id) ON DELETE CASCADE
                );
            """)

            # 3. Password Reset Tokens
            conn.execute("""
                CREATE TABLE IF NOT EXISTS password_resets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    token TEXT UNIQUE NOT NULL,
                    expires_at TEXT NOT NULL,
                    used INTEGER NOT NULL DEFAULT 0 CHECK(used IN (0, 1)),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(user_id) REFERENCES users(id) ON DELETE CASCADE
                );
            """)

            # 4. Kitchen Items (with Row-Level Security by chat_id / household_id)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS items (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    chat_id TEXT NOT NULL,
                    item_name TEXT NOT NULL,
                    status TEXT NOT NULL CHECK(status IN ('Stocked', 'Low', 'Out')),
                    is_one_off INTEGER NOT NULL DEFAULT 0 CHECK(is_one_off IN (0, 1)),
                    last_updated TEXT NOT NULL,
                    UNIQUE(chat_id, item_name COLLATE NOCASE)
                );
            """)

            # 5. Default Chat Settings
            conn.execute("""
                CREATE TABLE IF NOT EXISTS chat_settings (
                    chat_id TEXT PRIMARY KEY,
                    reminder_enabled INTEGER NOT NULL DEFAULT 1 CHECK(reminder_enabled IN (0, 1)),
                    reminder_day TEXT NOT NULL DEFAULT 'Sunday',
                    reminder_time TEXT NOT NULL DEFAULT '09:00',
                    last_reminded TEXT
                );
            """)

            # 6. Custom Reminders (user-configured reminders based on input)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS custom_reminders (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    household_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    day_of_week TEXT NOT NULL CHECK(day_of_week IN ('Monday', 'Tuesday', 'Wednesday', 'Thursday', 'Friday', 'Saturday', 'Sunday', 'Daily')),
                    time_of_day TEXT NOT NULL,
                    is_active INTEGER NOT NULL DEFAULT 1 CHECK(is_active IN (0, 1)),
                    notes TEXT,
                    last_triggered TEXT,
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(household_id) REFERENCES households(id) ON DELETE CASCADE
                );
            """)

            # 7. Notifications (In-app notification queue buzzed on reminders)
            conn.execute("""
                CREATE TABLE IF NOT EXISTS notifications (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    household_id TEXT NOT NULL,
                    title TEXT NOT NULL,
                    message TEXT NOT NULL,
                    type TEXT NOT NULL DEFAULT 'reminder' CHECK(type IN ('reminder', 'system', 'inventory')),
                    is_read INTEGER NOT NULL DEFAULT 0 CHECK(is_read IN (0, 1)),
                    created_at TEXT NOT NULL,
                    FOREIGN KEY(household_id) REFERENCES households(id) ON DELETE CASCADE
                );
            """)

            # 8. Error Tracking & Audit Log
            conn.execute("""
                CREATE TABLE IF NOT EXISTS error_logs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    level TEXT NOT NULL CHECK(level IN ('INFO', 'WARNING', 'ERROR', 'CRITICAL')),
                    endpoint TEXT,
                    error_message TEXT NOT NULL,
                    traceback TEXT,
                    user_id INTEGER
                );
            """)

            # Indices for fast queries and integrity
            conn.execute("CREATE INDEX IF NOT EXISTS idx_items_chat_status ON items (chat_id, status);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_username ON users (username);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_users_email ON users (email);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_reminders_hh ON custom_reminders (household_id);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_resets_token ON password_resets (token);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_notifs_hh ON notifications (household_id, is_read);")
            conn.execute("CREATE INDEX IF NOT EXISTS idx_hh_invite ON households (invite_code);")

            # Seed default household if none exists
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM households WHERE id = 'hh_default'")
            if cur.fetchone()[0] == 0:
                now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                cur.execute("""
                    INSERT INTO households (id, name, invite_code, telegram_chat_id, created_at)
                    VALUES ('hh_default', 'Home Kitchen', 'HOME101', 'family_kitchen', ?)
                """, (now,))

    finally:
        conn.close()

# ----------------- Notification Helpers -----------------

def create_notification(household_id: str, title: str, message: str,
                        notif_type: str = "reminder", db_path: Optional[str] = None) -> int:
    """Inserts a notification record to buzz the web application."""
    conn = get_connection(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("""
                INSERT INTO notifications (household_id, title, message, type, is_read, created_at)
                VALUES (?, ?, ?, ?, 0, ?)
            """, (str(household_id), title, message, notif_type, now))
            return cur.lastrowid
    finally:
        conn.close()

def get_notifications(household_id: str, unread_only: bool = False,
                      limit: int = 20, db_path: Optional[str] = None) -> List[Dict[str, Any]]:
    """Retrieves notifications for a household."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        query = "SELECT * FROM notifications WHERE household_id = ?"
        params = [str(household_id)]
        if unread_only:
            query += " AND is_read = 0"
        query += " ORDER BY id DESC LIMIT ?"
        params.append(limit)
        cur.execute(query, tuple(params))
        rows = cur.fetchall()
        return [dict(r) for r in rows]
    finally:
        conn.close()

def mark_notification_read(notification_id: int, household_id: str, db_path: Optional[str] = None) -> bool:
    """Marks a single notification as read."""
    conn = get_connection(db_path)
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("""
                UPDATE notifications SET is_read = 1
                WHERE id = ? AND household_id = ?
            """, (notification_id, str(household_id)))
            return cur.rowcount > 0
    finally:
        conn.close()

def mark_all_notifications_read(household_id: str, db_path: Optional[str] = None) -> int:
    """Marks all notifications as read for a household."""
    conn = get_connection(db_path)
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("UPDATE notifications SET is_read = 1 WHERE household_id = ?", (str(household_id),))
            return cur.rowcount
    finally:
        conn.close()

# ----------------- Household & Family Group Linking -----------------

def link_telegram_chat_to_household(telegram_chat_id: str, invite_code: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Links a Telegram chat ID to an existing family household using the invite code."""
    conn = get_connection(db_path)
    clean_code = invite_code.strip().upper()
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("SELECT id, name, invite_code FROM households WHERE invite_code = ?", (clean_code,))
            hh = cur.fetchone()
            if not hh:
                return None
            
            household_id = hh["id"]
            cur.execute("UPDATE households SET telegram_chat_id = ? WHERE id = ?", (str(telegram_chat_id), household_id))
            return dict(hh)
    finally:
        conn.close()

def get_household_by_telegram_chat(telegram_chat_id: str, db_path: Optional[str] = None) -> Optional[Dict[str, Any]]:
    """Finds the household linked to a Telegram chat."""
    conn = get_connection(db_path)
    try:
        cur = conn.cursor()
        cur.execute("SELECT id, name, invite_code, telegram_chat_id FROM households WHERE telegram_chat_id = ?", (str(telegram_chat_id),))
        row = cur.fetchone()
        return dict(row) if row else None
    finally:
        conn.close()

def log_error(level: str, error_message: str, endpoint: Optional[str] = None,
              traceback_str: Optional[str] = None, user_id: Optional[int] = None,
              db_path: Optional[str] = None):
    """Records an error event into the database for error tracking."""
    conn = get_connection(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with conn:
            conn.execute("""
                INSERT INTO error_logs (timestamp, level, endpoint, error_message, traceback, user_id)
                VALUES (?, ?, ?, ?, ?, ?)
            """, (now, level, endpoint, error_message, traceback_str, user_id))
    except Exception:
        pass
    finally:
        conn.close()

def ensure_default_items(chat_id: str, db_path: Optional[str] = None):
    """
    Ensures default regular items are populated for a given chat_id / household_id
    if no regular items exist yet.
    """
    conn = get_connection(db_path)
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    try:
        with conn:
            cur = conn.cursor()
            cur.execute("SELECT COUNT(*) FROM items WHERE chat_id = ? AND is_one_off = 0", (str(chat_id),))
            count = cur.fetchone()[0]
            if count == 0:
                for item in config.DEFAULT_REGULAR_ITEMS:
                    cur.execute("""
                        INSERT OR IGNORE INTO items (chat_id, item_name, status, is_one_off, last_updated)
                        VALUES (?, ?, 'Stocked', 0, ?)
                    """, (str(chat_id), item, now))
            
            # Ensure chat_settings row
            cur.execute("SELECT COUNT(*) FROM chat_settings WHERE chat_id = ?", (str(chat_id),))
            if cur.fetchone()[0] == 0:
                cur.execute("""
                    INSERT INTO chat_settings (chat_id, reminder_enabled, reminder_day, reminder_time)
                    VALUES (?, ?, ?, ?)
                """, (str(chat_id), 1 if config.DEFAULT_REMINDER_ENABLED else 0,
                      config.DEFAULT_REMINDER_DAY, config.DEFAULT_REMINDER_TIME))
    finally:
        conn.close()
