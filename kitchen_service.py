"""
Kitchen Service: Domain logic implementing all functional requirements from the synopsis.
Covers Algorithm 1, status transitions, shopping list generation, quick adds, bulk reset,
Row-Level Security (RLS) per household, and user-input custom reminders.
"""

import re
from datetime import datetime
from typing import List, Dict, Any, Optional, Tuple
from database import get_connection, ensure_default_items
import config

class KitchenService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or config.DATABASE_PATH

    # ----------------- Items & Inventory (Row-Level Security) -----------------

    def get_all_items(self, chat_id: str) -> List[Dict[str, Any]]:
        """Retrieves all tracked items for a household/chat, sorted by regular first, then name."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, chat_id, item_name, status, is_one_off, last_updated
                FROM items
                WHERE chat_id = ?
                ORDER BY is_one_off ASC, item_name COLLATE NOCASE ASC
            """, (str(chat_id),))
            rows = cur.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def get_item(self, chat_id: str, item_name: str) -> Optional[Dict[str, Any]]:
        """Retrieves a single item by name for a household/chat."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, chat_id, item_name, status, is_one_off, last_updated
                FROM items
                WHERE chat_id = ? AND item_name = ? COLLATE NOCASE
            """, (str(chat_id), item_name.strip()))
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def update_item_status(self, chat_id: str, item_name: str, new_status: str) -> Tuple[bool, str]:
        """
        Updates the status of an item (Stocked, Low, Out).
        Returns (success: bool, message: str).
        """
        if new_status not in ("Stocked", "Low", "Out"):
            return False, f"Invalid status: {new_status}. Must be Stocked, Low, or Out."

        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT id, is_one_off FROM items 
                    WHERE chat_id = ? AND item_name = ? COLLATE NOCASE
                """, (str(chat_id), item_name.strip()))
                row = cur.fetchone()

                if not row:
                    # If item not in db, create it as one-off
                    cur.execute("""
                        INSERT INTO items (chat_id, item_name, status, is_one_off, last_updated)
                        VALUES (?, ?, ?, 1, ?)
                    """, (str(chat_id), item_name.strip(), new_status, now))
                    return True, f"'{item_name}' added with status {new_status}."

                is_one_off = row["is_one_off"]
                if new_status == "Stocked" and is_one_off:
                    # One-off items when bought are removed from shopping list
                    cur.execute("""
                        DELETE FROM items WHERE id = ?
                    """, (row["id"],))
                    return True, f"'{item_name}' (one-off item) marked bought and removed from list."
                else:
                    cur.execute("""
                        UPDATE items 
                        SET status = ?, last_updated = ?
                        WHERE id = ?
                    """, (new_status, now, row["id"]))
                    return True, f"'{item_name}' status updated to {new_status}."
        finally:
            conn.close()

    def add_quick_item(self, chat_id: str, item_name: str, status: str = "Out") -> Tuple[bool, str]:
        """
        Quick-add handler for one-off items typed by user (e.g. 'add ginger').
        If the item already exists in regular inventory, marks its status as Low/Out.
        """
        clean_name = item_name.strip()
        if not clean_name:
            return False, "Item name cannot be empty."

        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT id, status, is_one_off FROM items 
                    WHERE chat_id = ? AND item_name = ? COLLATE NOCASE
                """, (str(chat_id), clean_name))
                row = cur.fetchone()

                if row:
                    cur.execute("""
                        UPDATE items SET status = ?, last_updated = ? WHERE id = ?
                    """, (status, now, row["id"]))
                    return True, f"'{clean_name}' was already in inventory and is now marked {status}."
                else:
                    cur.execute("""
                        INSERT INTO items (chat_id, item_name, status, is_one_off, last_updated)
                        VALUES (?, ?, ?, 1, ?)
                    """, (str(chat_id), clean_name, status, now))
                    return True, f"'{clean_name}' added to shopping list as {status}."
        finally:
            conn.close()

    def mark_bought(self, chat_id: str, item_name: str) -> Tuple[bool, str]:
        """Marks an item as Bought (Stocked for regular, deleted for one-off)."""
        return self.update_item_status(chat_id, item_name, "Stocked")

    def mark_bought_everything(self, chat_id: str) -> Tuple[bool, str, int]:
        """FR7: Single 'Bought everything' button resets all items to Stocked."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT COUNT(*) FROM items 
                    WHERE chat_id = ? AND status IN ('Low', 'Out')
                """, (str(chat_id),))
                count = cur.fetchone()[0]

                cur.execute("""
                    UPDATE items 
                    SET status = 'Stocked', last_updated = ?
                    WHERE chat_id = ? AND is_one_off = 0 AND status IN ('Low', 'Out')
                """, (now, str(chat_id)))

                cur.execute("""
                    DELETE FROM items 
                    WHERE chat_id = ? AND is_one_off = 1
                """, (str(chat_id),))

                return True, f"All items reset to Stocked. ({count} items updated)", count
        finally:
            conn.close()

    def get_shopping_list(self, chat_id: str) -> List[Dict[str, Any]]:
        """FR5: Returns all items where status is 'Low' or 'Out'."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, chat_id, item_name, status, is_one_off, last_updated
                FROM items
                WHERE chat_id = ? AND status IN ('Low', 'Out')
                ORDER BY 
                    CASE status WHEN 'Out' THEN 1 WHEN 'Low' THEN 2 ELSE 3 END,
                    is_one_off DESC,
                    item_name COLLATE NOCASE ASC
            """, (str(chat_id),))
            rows = cur.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def process_voice_command(self, chat_id: str, raw_command: str) -> Dict[str, Any]:
        """
        Processes short audio/voice input commands from the PC microphone.
        Supports:
        - Direct item names: 'milk', 'eggs', '2 apples', 'olive oil' -> quick adds to shopping cart
        - Add prefixes: 'add milk', 'buy bread', 'need cheese', 'get eggs', 'put garlic', '+ butter'
        - Mark bought: 'bought milk', 'got bread', 'purchased eggs' -> marks item Stocked
        - Bulk bought: 'bought all', 'bought everything', 'clear cart', 'all bought', 'done shopping'
        - Cart view: 'list', 'cart', 'show list', 'show cart', 'shopping list'
        - Voice help: 'help', 'voice help', 'commands'
        - Simulator start: '/start', 'start', 'menu'
        """
        clean = (raw_command or "").strip()
        if not clean:
            return {
                "success": False,
                "error": "No voice command heard. Please speak into your PC mic.",
                "action": "none"
            }

        # Remove trailing punctuation (periods, commas, question marks from STT)
        clean_text = re.sub(r"[\.!\?,;]+$", "", clean).strip()
        lower = clean_text.lower().strip()

        # 1. Start / Welcome
        if lower in ("/start", "start", "main_menu", "menu"):
            return {
                "success": True,
                "action": "start",
                "message": "Smart Kitchen System Active.",
                "reply": "Smart Kitchen System Active. All items tracked under your household Row-Level Security. Click 'Activate Voice Input' or the mic icon to speak short commands (e.g. 'Add milk' or 'Bread'), or type 'add ginger' to quick-add."
            }

        # 2. Help / Voice Guide
        if lower in ("help", "voice help", "commands", "/help", "voice guide", "voice commands"):
            guide = (
                "PC Microphone Voice Commands:\n"
                "- Direct item: 'Milk', 'Eggs', 'Apples'\n"
                "- Add item: 'Add milk', 'Buy bread', 'Need coffee'\n"
                "- Bought item: 'Bought milk'\n"
                "- Clear cart: 'Bought all' or 'Clear cart'\n"
                "- View cart: 'List' or 'Cart'"
            )
            return {
                "success": True,
                "action": "help",
                "message": guide,
                "reply": guide
            }

        # 3. View Shopping List / Cart
        if lower in ("/list", "list", "show_list", "show list", "cart", "show cart", "shopping list", "view cart", "shopping cart"):
            items = self.get_shopping_list(chat_id)
            count = len(items)
            if count == 0:
                reply = "Your shopping cart is empty. All items are marked Stocked."
            else:
                names = ", ".join(f"{i['item_name']} [{i['status']}]" for i in items)
                reply = f"Shopping Cart ({count} item{'s' if count != 1 else ''}): {names}"
            return {
                "success": True,
                "action": "list",
                "shopping_count": count,
                "items": items,
                "message": reply,
                "reply": reply
            }

        # 4. Bought All / Bulk Reset
        if lower in ("/bought_all", "bought all", "bought everything", "clear cart", "clear shopping list", "all bought", "done shopping"):
            ok, msg, count = self.mark_bought_everything(chat_id)
            reply = f"All items marked Stocked. Shopping cart cleared ({count} items reset)."
            return {
                "success": ok,
                "action": "bought_all",
                "count": count,
                "message": msg,
                "reply": reply
            }

        # 5. Mark single item as Bought (e.g. 'bought milk', 'got bread', 'purchased eggs')
        bought_match = re.match(r"^(?:bought|got|purchased|check\s+off)\s+(.+)$", lower, re.IGNORECASE)
        if bought_match:
            item_target = bought_match.group(1).strip()
            ok, msg = self.mark_bought(chat_id, item_target)
            reply = f"Marked '{item_target}' as Bought (Stocked)."
            return {
                "success": ok,
                "action": "bought",
                "item_name": item_target,
                "message": msg,
                "reply": reply
            }

        # 6. Add Item: prefixed with add, buy, need, get, put, +
        add_match = re.match(r"^(?:please\s+|can\s+you\s+|hey\s+)?(?:add|buy|need|get|put|\+)\s+(.+)$", lower, re.IGNORECASE)
        if add_match:
            item_target = add_match.group(1).strip().strip("\"'")
            # Remove filler like "some", "a", "an" at start if present
            item_target = re.sub(r"^(?:some|a|an)\s+", "", item_target, flags=re.IGNORECASE).strip()
            if item_target:
                ok, msg = self.add_quick_item(chat_id, item_target, status="Out")
                reply = f"Added '{item_target}' to shopping cart [Out]."
                return {
                    "success": ok,
                    "action": "add",
                    "item_name": item_target,
                    "message": msg,
                    "reply": reply
                }

        # 7. Direct Item Name Fallback:
        # If user speaks just the grocery item: e.g. "milk", "eggs", "2 apples", "greek yogurt"
        if len(clean_text) <= 50 and not clean_text.startswith("/"):
            item_target = clean_text.strip("\"' ")
            if item_target:
                ok, msg = self.add_quick_item(chat_id, item_target, status="Out")
                reply = f"Added '{item_target}' to shopping cart [Out]."
                return {
                    "success": ok,
                    "action": "add",
                    "item_name": item_target,
                    "message": msg,
                    "reply": reply
                }

        return {
            "success": False,
            "action": "unknown",
            "message": f"Command '{clean_text}' not recognized.",
            "reply": f"Received command: '{clean_text}'. Say an item (e.g. 'Milk' or 'Add bread') or say 'help'."
        }

    def add_regular_item(self, chat_id: str, item_name: str) -> Tuple[bool, str]:
        """FR12: Allows adding new regular household items."""
        clean_name = item_name.strip()
        if not clean_name:
            return False, "Item name cannot be empty."

        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT id, is_one_off FROM items 
                    WHERE chat_id = ? AND item_name = ? COLLATE NOCASE
                """, (str(chat_id), clean_name))
                row = cur.fetchone()

                if row:
                    if row["is_one_off"] == 1:
                        cur.execute("UPDATE items SET is_one_off = 0 WHERE id = ?", (row["id"],))
                        return True, f"'{clean_name}' converted from one-off to permanent regular kitchen item."
                    return False, f"'{clean_name}' is already in regular kitchen items."

                cur.execute("""
                    INSERT INTO items (chat_id, item_name, status, is_one_off, last_updated)
                    VALUES (?, ?, 'Stocked', 0, ?)
                """, (str(chat_id), clean_name, now))
                return True, f"'{clean_name}' added to regular kitchen items."
        finally:
            conn.close()

    def remove_item(self, chat_id: str, item_name: str) -> Tuple[bool, str]:
        """Removes an item from the tracking list."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    DELETE FROM items WHERE chat_id = ? AND item_name = ? COLLATE NOCASE
                """, (str(chat_id), item_name.strip()))
                if cur.rowcount > 0:
                    return True, f"'{item_name}' removed from kitchen tracking."
                return False, f"Item '{item_name}' not found."
        finally:
            conn.close()

    def reset_to_defaults(self, chat_id: str) -> Tuple[bool, str]:
        """Resets the kitchen items to initial defaults."""
        conn = get_connection(self.db_path)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM items WHERE chat_id = ?", (str(chat_id),))
                for item in config.DEFAULT_REGULAR_ITEMS:
                    cur.execute("""
                        INSERT INTO items (chat_id, item_name, status, is_one_off, last_updated)
                        VALUES (?, ?, 'Stocked', 0, ?)
                    """, (str(chat_id), item, now))
                return True, "Kitchen inventory reset to standard default items."
        finally:
            conn.close()

    # ----------------- Custom User-Input Reminders -----------------

    def get_custom_reminders(self, household_id: str) -> List[Dict[str, Any]]:
        """Retrieves all custom reminders configured for a household."""
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT id, household_id, title, day_of_week, time_of_day, is_active, notes, last_triggered, created_at
                FROM custom_reminders
                WHERE household_id = ?
                ORDER BY created_at DESC
            """, (str(household_id),))
            rows = cur.fetchall()
            return [dict(r) for r in rows]
        finally:
            conn.close()

    def create_custom_reminder(self, household_id: str, title: str, day_of_week: str,
                               time_of_day: str, notes: Optional[str] = None) -> Tuple[bool, str, Optional[int]]:
        """Creates a custom scheduled reminder based on user input."""
        clean_title = (title or "").strip()
        clean_day = (day_of_week or "").strip().capitalize()
        clean_time = (time_of_day or "").strip()

        valid_days = ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday", "Daily"]
        if clean_day not in valid_days:
            return False, f"Invalid day of week: '{clean_day}'. Must be one of {valid_days}", None

        # Validate HH:MM format
        try:
            datetime.strptime(clean_time, "%H:%M")
        except ValueError:
            return False, "Invalid time format. Please use HH:MM in 24-hour format (e.g. 09:30 or 18:00).", None

        if not clean_title:
            clean_title = f"{clean_day} Kitchen Reminder"

        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO custom_reminders (household_id, title, day_of_week, time_of_day, is_active, notes, created_at)
                    VALUES (?, ?, ?, ?, 1, ?, ?)
                """, (str(household_id), clean_title, clean_day, clean_time, (notes or "").strip(), now))
                reminder_id = cur.lastrowid
                return True, "Custom reminder created successfully.", reminder_id
        finally:
            conn.close()

    def toggle_custom_reminder(self, reminder_id: int, household_id: str) -> Tuple[bool, str, bool]:
        """Toggles a custom reminder between active and paused (enforcing RLS)."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    SELECT id, is_active FROM custom_reminders 
                    WHERE id = ? AND household_id = ?
                """, (reminder_id, str(household_id)))
                row = cur.fetchone()
                if not row:
                    return False, "Reminder not found or access denied.", False

                new_state = 0 if row["is_active"] else 1
                cur.execute("UPDATE custom_reminders SET is_active = ? WHERE id = ?", (new_state, reminder_id))
                state_label = "activated" if new_state else "paused"
                return True, f"Reminder {state_label}.", bool(new_state)
        finally:
            conn.close()

    def delete_custom_reminder(self, reminder_id: int, household_id: str) -> Tuple[bool, str]:
        """Deletes a custom reminder (enforcing RLS)."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("DELETE FROM custom_reminders WHERE id = ? AND household_id = ?", (reminder_id, str(household_id)))
                if cur.rowcount > 0:
                    return True, "Reminder deleted."
                return False, "Reminder not found or access denied."
        finally:
            conn.close()

    # ----------------- Settings & Formatting -----------------

    def get_chat_settings(self, chat_id: str) -> Dict[str, Any]:
        """Gets chat default reminder settings."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("SELECT * FROM chat_settings WHERE chat_id = ?", (str(chat_id),))
            row = cur.fetchone()
            if row:
                return dict(row)
            return {
                "chat_id": str(chat_id),
                "reminder_enabled": 1 if config.DEFAULT_REMINDER_ENABLED else 0,
                "reminder_day": config.DEFAULT_REMINDER_DAY,
                "reminder_time": config.DEFAULT_REMINDER_TIME,
                "last_reminded": None
            }
        finally:
            conn.close()

    def update_chat_settings(self, chat_id: str, reminder_enabled: bool,
                             reminder_day: str, reminder_time: str) -> bool:
        """Updates default reminder settings for a chat."""
        ensure_default_items(chat_id, self.db_path)
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("""
                    INSERT INTO chat_settings (chat_id, reminder_enabled, reminder_day, reminder_time)
                    VALUES (?, ?, ?, ?)
                    ON CONFLICT(chat_id) DO UPDATE SET
                        reminder_enabled = excluded.reminder_enabled,
                        reminder_day = excluded.reminder_day,
                        reminder_time = excluded.reminder_time
                """, (str(chat_id), 1 if reminder_enabled else 0, reminder_day, reminder_time))
                return True
        finally:
            conn.close()

    def format_shopping_list_text(self, chat_id: str, with_emojis: bool = False) -> str:
        """Formats the shopping list cleanly. Supports emoji-free rendering for UI."""
        items = self.get_shopping_list(chat_id)
        if not items:
            return (
                "Smart Kitchen Shopping List\n\n"
                "Your shopping list is empty.\n"
                "All items are currently marked Stocked.\n\n"
                "Tap any kitchen item to mark it Low or Out."
            )

        out_items = [i for i in items if i["status"] == "Out"]
        low_items = [i for i in items if i["status"] == "Low"]

        msg = f"Smart Kitchen Shopping List ({len(items)} items to buy):\n\n"

        if out_items:
            prefix = "OUT OF STOCK:" if not with_emojis else "🔴 OUT OF STOCK:"
            msg += f"[{prefix}]\n"
            for it in out_items:
                tag = " (One-off)" if it["is_one_off"] else ""
                date_str = it["last_updated"].split(" ")[0]
                msg += f" - {it['item_name']}{tag} (since {date_str})\n"
            msg += "\n"

        if low_items:
            prefix = "RUNNING LOW:" if not with_emojis else "🟡 RUNNING LOW:"
            msg += f"[{prefix}]\n"
            for it in low_items:
                tag = " (One-off)" if it["is_one_off"] else ""
                date_str = it["last_updated"].split(" ")[0]
                msg += f" - {it['item_name']}{tag} (since {date_str})\n"
            msg += "\n"

        msg += "Tip: Mark items as Bought when purchased or select 'Bought Everything' when finished."
        return msg
