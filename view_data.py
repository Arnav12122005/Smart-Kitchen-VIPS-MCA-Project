"""
Smart Kitchen Shopping List - Database Viewer CLI
Utility script to quickly inspect all tables, households, inventory,
shopping lists, reminders, and notifications stored in kitchen.db.
"""

import sqlite3
import os
import config

def format_row(row, headers):
    return " | ".join(f"{str(row[h]):<18}" for h in headers)

def inspect_db():
    db_path = config.DATABASE_PATH
    if not os.path.exists(db_path):
        print(f"Database file not found at: {db_path}")
        return

    print("=" * 80)
    print(f"  SMART KITCHEN DATABASE INSPECTOR")
    print(f"  File Location: {os.path.abspath(db_path)}")
    print(f"  File Size:     {os.path.getsize(db_path):,} bytes")
    print("=" * 80)

    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    cur = conn.cursor()

    # 1. Households
    print("\n--- [1] HOUSEHOLDS (Row-Level Security Tenants) ---")
    cur.execute("SELECT id, name, invite_code, telegram_chat_id, created_at FROM households")
    rows = cur.fetchall()
    if rows:
        print(f"{'Household ID':<24} | {'Name':<20} | {'Invite Code':<12} | {'Telegram Chat ID'}")
        print("-" * 80)
        for r in rows:
            print(f"{r['id']:<24} | {r['name']:<20} | {r['invite_code']:<12} | {r['telegram_chat_id'] or 'Not linked'}")
    else:
        print("No households found.")

    # 2. Users
    print("\n--- [2] REGISTERED USERS ---")
    cur.execute("SELECT id, username, email, household_id, role, created_at FROM users")
    rows = cur.fetchall()
    if rows:
        print(f"{'ID':<4} | {'Username':<16} | {'Email':<25} | {'Role':<10} | {'Household ID'}")
        print("-" * 80)
        for r in rows:
            print(f"{r['id']:<4} | {r['username']:<16} | {r['email']:<25} | {r['role']:<10} | {r['household_id']}")
    else:
        print("No users found.")

    # 3. Kitchen Items Summary
    print("\n--- [3] KITCHEN INVENTORY & SHOPPING LIST ---")
    cur.execute("""
        SELECT chat_id, item_name, status, is_one_off, last_updated 
        FROM items 
        ORDER BY chat_id, is_one_off DESC, item_name ASC
    """)
    rows = cur.fetchall()
    if rows:
        print(f"{'Chat/Household ID':<24} | {'Item Name':<18} | {'Status':<10} | {'Type':<10} | {'Last Updated'}")
        print("-" * 80)
        for r in rows:
            itype = "One-Off" if r['is_one_off'] else "Regular"
            badge = f"[{r['status']}]"
            print(f"{r['chat_id']:<24} | {r['item_name']:<18} | {badge:<10} | {itype:<10} | {r['last_updated']}")
    else:
        print("No inventory items found.")

    # 4. Custom Reminders
    print("\n--- [4] CUSTOM USER-INPUT REMINDERS ---")
    cur.execute("SELECT id, household_id, title, day_of_week, time_of_day, is_active, notes FROM custom_reminders")
    rows = cur.fetchall()
    if rows:
        print(f"{'ID':<4} | {'Household ID':<20} | {'Title':<20} | {'Schedule':<16} | {'Active':<8} | {'Notes'}")
        print("-" * 80)
        for r in rows:
            sched = f"{r['day_of_week']} {r['time_of_day']}"
            act = "Yes" if r['is_active'] else "No"
            print(f"{r['id']:<4} | {r['household_id']:<20} | {r['title']:<20} | {sched:<16} | {act:<8} | {r['notes'] or ''}")
    else:
        print("No custom reminders found.")

    # 5. In-App Notifications
    print("\n--- [5] IN-APP NOTIFICATIONS (Dual Buzz History) ---")
    cur.execute("SELECT id, household_id, title, message, type, is_read, created_at FROM notifications ORDER BY id DESC LIMIT 10")
    rows = cur.fetchall()
    if rows:
        print(f"{'ID':<4} | {'Household ID':<20} | {'Title':<28} | {'Type':<10} | {'Read':<6} | {'Date'}")
        print("-" * 80)
        for r in rows:
            read_str = "Yes" if r['is_read'] else "No"
            print(f"{r['id']:<4} | {r['household_id']:<20} | {r['title']:<28} | {r['type']:<10} | {read_str:<6} | {r['created_at']}")
    else:
        print("No notifications found.")

    # 6. Error Audit Log
    print("\n--- [6] SYSTEM & ERROR AUDIT LOGS ---")
    cur.execute("SELECT id, timestamp, level, endpoint, error_message FROM error_logs ORDER BY id DESC LIMIT 5")
    rows = cur.fetchall()
    if rows:
        print(f"{'ID':<4} | {'Timestamp':<20} | {'Level':<8} | {'Endpoint':<15} | {'Error Message'}")
        print("-" * 80)
        for r in rows:
            print(f"{r['id']:<4} | {r['timestamp']:<20} | {r['level']:<8} | {r['endpoint'] or 'N/A':<15} | {r['error_message']}")
    else:
        print("No error logs (0 system errors).")

    print("\n" + "=" * 80)
    print("End of database inspection.")
    print("=" * 80 + "\n")

    conn.close()

if __name__ == "__main__":
    inspect_db()
