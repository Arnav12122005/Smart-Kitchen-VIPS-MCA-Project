"""
Reminder scheduler module.
Handles both default weekly scheduled reminders and custom user-input reminders.
Synchronizes notifications to BOTH the Telegram bot and the web application database.
"""

import logging
from datetime import datetime
from typing import Optional
from telegram.ext import ContextTypes
from kitchen_service import KitchenService
from database import get_connection, create_notification, get_household_by_telegram_chat
import config

logger = logging.getLogger(__name__)

async def send_reminder_job(context: ContextTypes.DEFAULT_TYPE):
    """
    Scheduled job that checks both default chat reminders and user-created custom reminders.
    Sends notifications to BOTH Telegram and the Web Application.
    """
    service = KitchenService()
    conn = get_connection()
    try:
        now = datetime.now()
        current_day_name = now.strftime("%A").lower()
        current_time_str = now.strftime("%H:%M")
        now_str = now.strftime("%Y-%m-%d %H:%M:%S")

        # 1. Check default chat settings
        cur = conn.cursor()
        cur.execute("SELECT chat_id, reminder_enabled, reminder_day, reminder_time FROM chat_settings")
        default_rows = cur.fetchall()

        for row in default_rows:
            chat_id = row["chat_id"]
            if not row["reminder_enabled"]:
                continue

            target_day = (row["reminder_day"] or config.DEFAULT_REMINDER_DAY).strip().lower()
            target_time = (row["reminder_time"] or config.DEFAULT_REMINDER_TIME).strip()

            if target_day == current_day_name and target_time == current_time_str:
                items = service.get_shopping_list(chat_id)
                if items:
                    header = "Weekly Kitchen Reminder\nHere is your shopping list for the upcoming trip:\n\n"
                    body = service.format_shopping_list_text(chat_id, with_emojis=False)
                    
                    # 1. Send to Telegram
                    try:
                        await context.bot.send_message(
                            chat_id=chat_id,
                            text=header + body
                        )
                        logger.info(f"Sent default weekly reminder to Telegram chat {chat_id}")
                    except Exception as e:
                        logger.warning(f"Could not send reminder to Telegram chat {chat_id}: {e}")

                    # 2. Buzzed In-App Notification (Web Application)
                    create_notification(
                        household_id=chat_id,
                        title="Weekly Grocery Reminder Buzzed",
                        message=f"You have {len(items)} items pending on your shopping list.",
                        notif_type="reminder"
                    )

        # 2. Check user-input custom reminders
        cur.execute("""
            SELECT r.id, r.household_id, r.title, r.day_of_week, r.time_of_day, r.notes, h.telegram_chat_id
            FROM custom_reminders r
            LEFT JOIN households h ON r.household_id = h.id
            WHERE r.is_active = 1
        """)
        custom_rows = cur.fetchall()

        for crow in custom_rows:
            day_target = (crow["day_of_week"] or "").strip().lower()
            time_target = (crow["time_of_day"] or "").strip()
            dest_chat_id = crow["telegram_chat_id"] or crow["household_id"]

            is_match = (day_target in (current_day_name, "daily")) and (time_target == current_time_str)

            if is_match:
                items = service.get_shopping_list(crow["household_id"])
                title = crow["title"] or "Custom Kitchen Reminder"
                notes = f"\nNote: {crow['notes']}\n" if crow["notes"] else ""
                header = f"Reminder: {title}\n{notes}\n"
                body = service.format_shopping_list_text(crow["household_id"], with_emojis=False)

                # 1. Send to Telegram
                try:
                    await context.bot.send_message(
                        chat_id=dest_chat_id,
                        text=header + body
                    )
                    with conn:
                        conn.execute("UPDATE custom_reminders SET last_triggered = ? WHERE id = ?", (now_str, crow["id"]))
                    logger.info(f"Sent custom reminder '{title}' to Telegram {dest_chat_id}")
                except Exception as e:
                    logger.warning(f"Could not send custom reminder to Telegram {dest_chat_id}: {e}")

                # 2. Buzzed In-App Notification (Web Application)
                create_notification(
                    household_id=crow["household_id"],
                    title=f"Reminder Buzzed: {title}",
                    message=f"{len(items)} items need buying. {crow['notes'] or ''}".strip(),
                    notif_type="reminder"
                )

    finally:
        conn.close()

def setup_scheduler(application):
    """Configures the background JobQueue if available."""
    if application.job_queue:
        application.job_queue.run_repeating(
            send_reminder_job,
            interval=60,
            first=10,
            name="weekly_kitchen_reminder"
        )
        logger.info("Weekly and custom reminder job queue initialized.")
    else:
        logger.warning("JobQueue not available on application.")
