"""
Smart Kitchen Shopping List - Telegram Bot
Implements the full Telegram interface specified in the project synopsis:
- One-tap status updates (Stocked, Low, Out)
- Automatically generated shopping list
- Quick-add one-off items ('add ginger')
- Individual 'Bought' reset and bulk 'Bought everything' reset
- Scheduled weekly reminder
- Family group-chat sharing
"""

import logging
import re
import time
from typing import List
from telegram import (
    Update,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    BotCommand,
)
from telegram.ext import (
    ApplicationBuilder,
    CommandHandler,
    CallbackQueryHandler,
    MessageHandler,
    ContextTypes,
    filters,
)
from telegram.request import HTTPXRequest
from telegram.error import NetworkError, Conflict
from dotenv import load_dotenv

import config
from database import (
    init_db,
    link_telegram_chat_to_household,
    get_household_by_telegram_chat,
    create_notification,
)
from kitchen_service import KitchenService
from reminder import setup_scheduler

# Configure logging
logging.basicConfig(
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s", level=logging.INFO
)
logger = logging.getLogger(__name__)

kitchen_service = KitchenService()

def resolve_chat_household(chat_id: str) -> str:
    """Resolves whether this Telegram chat is linked to a web household."""
    hh = get_household_by_telegram_chat(chat_id)
    return hh["id"] if hh else str(chat_id)

STATUS_EMOJIS = {
    "Stocked": "🟢",
    "Low": "🟡",
    "Out": "🔴",
}

def build_kitchen_keyboard(chat_id: str) -> InlineKeyboardMarkup:
    """Builds inline keyboard showing all regular kitchen items with their status badges."""
    items = kitchen_service.get_all_items(chat_id)
    keyboard = []
    
    # Show items in 2 columns
    row = []
    for item in items:
        status = item["status"]
        emoji = STATUS_EMOJIS.get(status, "⚪")
        tag = " *" if item["is_one_off"] else ""
        button_text = f"{emoji} {item['item_name']}{tag}"
        callback_data = f"item:{item['item_name']}"
        row.append(InlineKeyboardButton(button_text, callback_data=callback_data))
        if len(row) == 2:
            keyboard.append(row)
            row = []
    if row:
        keyboard.append(row)

    # Action buttons
    shopping_items = kitchen_service.get_shopping_list(chat_id)
    count = len(shopping_items)
    list_label = f"🛒 View Shopping List ({count})" if count > 0 else "🛒 View Shopping List (Empty)"

    keyboard.append([InlineKeyboardButton(list_label, callback_data="show_list")])
    keyboard.append([
        InlineKeyboardButton("➕ Quick Add", callback_data="quick_add_info"),
        InlineKeyboardButton("⏰ Reminder", callback_data="remind_menu"),
    ])
    keyboard.append([
        InlineKeyboardButton("📋 All Items Status", callback_data="all_status"),
        InlineKeyboardButton("❓ Help", callback_data="help_menu"),
    ])

    return InlineKeyboardMarkup(keyboard)

def build_item_action_keyboard(item_name: str, current_status: str) -> InlineKeyboardMarkup:
    """Builds action buttons for a single selected kitchen item."""
    buttons = [
        [
            InlineKeyboardButton("🟡 Mark Low", callback_data=f"set_status:{item_name}:Low"),
            InlineKeyboardButton("🔴 Mark Out", callback_data=f"set_status:{item_name}:Out"),
        ],
        [
            InlineKeyboardButton("🟢 Mark Stocked (Bought)", callback_data=f"set_status:{item_name}:Stocked"),
        ],
        [
            InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu"),
        ]
    ]
    return InlineKeyboardMarkup(buttons)

def build_shopping_list_keyboard(chat_id: str) -> InlineKeyboardMarkup:
    """Builds inline buttons for shopping list items with individual 'Bought' and bulk reset."""
    items = kitchen_service.get_shopping_list(chat_id)
    keyboard = []

    if items:
        for item in items:
            name = item["item_name"]
            st = item["status"]
            emoji = "🔴" if st == "Out" else "🟡"
            keyboard.append([
                InlineKeyboardButton(f"✅ Bought: {emoji} {name}", callback_data=f"bought:{name}")
            ])

        keyboard.append([
            InlineKeyboardButton("🎉 Bought Everything (Reset All)", callback_data="bought_all")
        ])

    keyboard.append([
        InlineKeyboardButton("➕ Quick Add", callback_data="quick_add_info"),
        InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu"),
    ])
    return InlineKeyboardMarkup(keyboard)

# ----------------- Command Handlers -----------------

async def start_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /start command: displays the main kitchen dashboard."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    hh = get_household_by_telegram_chat(chat_id)
    keyboard = build_kitchen_keyboard(target_id)
    
    hh_info = f"Linked Family: *{hh['name']}* (`{hh['invite_code']}`)\n" if hh else "Tip: Sync with web by sending `/link <CODE>` (e.g. `/link HOME101`)\n"

    text = (
        "🍽️ *Smart Kitchen Shopping List*\n"
        "_A Simple One-Tap Home Automation System_\n\n"
        f"{hh_info}"
        "Tap any item to change its status between *Stocked* 🟢, *Low* 🟡, or *Out* 🔴.\n"
        "Items marked Low or Out are automatically added to your shopping list.\n\n"
        "👉 *Kitchen Inventory:*"
    )
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

async def link_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /link <invite_code> to bind a Telegram chat or group to a web household."""
    chat_id = str(update.effective_chat.id)
    if not context.args:
        await update.message.reply_text("⚠️ Usage: `/link <FAMILY_CODE>` (e.g. `/link HOME101`)", parse_mode="Markdown")
        return
    code = context.args[0].strip().upper()
    hh = link_telegram_chat_to_household(chat_id, code)
    if not hh:
        await update.message.reply_text(f"❌ Invalid family code: '{code}'. Please check your code in the web dashboard.")
        return
    
    create_notification(
        household_id=hh["id"],
        title="Telegram Chat Linked",
        message="A Telegram chat or family group was linked to this household.",
        notif_type="system"
    )
    
    keyboard = build_kitchen_keyboard(hh["id"])
    await update.message.reply_text(
        f"✅ *Successfully linked!* This chat is now connected to *{hh['name']}* (Code: `{code}`).\n"
        "All updates made here or on the web dashboard will synchronize in real time across all family devices.",
        reply_markup=keyboard,
        parse_mode="Markdown"
    )

async def list_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /list command: displays the current shopping list."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    text = kitchen_service.format_shopping_list_text(target_id)
    keyboard = build_shopping_list_keyboard(target_id)
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

async def items_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /items command: displays all tracked items and their statuses."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    items = kitchen_service.get_all_items(target_id)
    text = "📋 *Full Kitchen Inventory Status:*\n\n"
    for item in items:
        emoji = STATUS_EMOJIS.get(item["status"], "⚪")
        tag = " *(one-off)*" if item["is_one_off"] else ""
        date_str = item["last_updated"].split(" ")[0]
        text += f"{emoji} *{item['item_name']}*{tag}: {item['status']} _({date_str})_\n"
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")]])
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /help command: displays complete instruction manual."""
    help_text = (
        "📖 *Smart Kitchen Bot Guide*\n\n"
        "• *One-Tap Status*: Tap any kitchen item button to mark it `Low` or `Out`. It instantly appears on your shopping list.\n"
        "• *Quick-Add One-Off Items*: Just type `add <item>` (e.g., `add ginger` or `add brown bread`).\n"
        "• *Shopping List*: View anytime via `/list` or the 'View Shopping List' button.\n"
        "• *Marking Bought*: Tap `Bought` beside any item at the store, or tap `Bought Everything` to reset all items at once.\n"
        "• *Family Group Sharing*: Add this bot to your family Telegram group and type `/link <CODE>` to sync with your web dashboard!\n\n"
        "🔧 *Available Commands:*\n"
        "`/start` - Open main kitchen dashboard\n"
        "`/list` - View current shopping list\n"
        "`/items` - View all items and statuses\n"
        "`/link <CODE>` - Link this chat to your family's web kitchen code (e.g. `/link HOME101`)\n"
        "`/add <item>` - Quick add an item to shopping list\n"
        "`/bought <item>` - Mark an item as bought\n"
        "`/bought_all` - Reset all items to Stocked\n"
        "`/add_regular <item>` - Add a new permanent regular item\n"
        "`/remove_item <item>` - Remove item from kitchen\n"
        "`/remind` - Trigger immediate reminder\n"
        "`/settings` - View reminder settings\n"
        "`/help` - Show this guide"
    )
    await update.message.reply_text(help_text, parse_mode="Markdown")

async def add_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /add <item> command."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    if not context.args:
        await update.message.reply_text("⚠️ Usage: `/add <item name>` (e.g. `/add ginger`)", parse_mode="Markdown")
        return
    item_name = " ".join(context.args)
    ok, msg = kitchen_service.add_quick_item(target_id, item_name, status="Out")
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton("🛒 View Shopping List", callback_data="show_list")],
        [InlineKeyboardButton("🏠 Main Menu", callback_data="main_menu")],
    ])
    await update.message.reply_text(f"✅ {msg}", reply_markup=keyboard)

async def bought_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /bought <item> command."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    if not context.args:
        await update.message.reply_text("⚠️ Usage: `/bought <item name>`", parse_mode="Markdown")
        return
    item_name = " ".join(context.args)
    ok, msg = kitchen_service.mark_bought(target_id, item_name)
    await update.message.reply_text(f"✅ {msg}")

async def bought_all_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /bought_all command: resets all items to Stocked."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    ok, msg, count = kitchen_service.mark_bought_everything(target_id)
    keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🏠 Kitchen Dashboard", callback_data="main_menu")]])
    await update.message.reply_text(f"🎉 {msg}", reply_markup=keyboard)

async def add_regular_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /add_regular <item> (FR12: adjustable item list)."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    if not context.args:
        await update.message.reply_text("⚠️ Usage: `/add_regular <item name>`", parse_mode="Markdown")
        return
    item_name = " ".join(context.args)
    ok, msg = kitchen_service.add_regular_item(target_id, item_name)
    await update.message.reply_text(f"{'✅' if ok else 'ℹ️'} {msg}")

async def remove_item_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Handles /remove_item <item>."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    if not context.args:
        await update.message.reply_text("⚠️ Usage: `/remove_item <item name>`", parse_mode="Markdown")
        return
    item_name = " ".join(context.args)
    ok, msg = kitchen_service.remove_item(target_id, item_name)
    await update.message.reply_text(f"{'✅' if ok else '⚠️'} {msg}")

async def remind_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Triggers an immediate shopping list reminder."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    text = "⏰ *Weekly Shopping Reminder:*\n\n" + kitchen_service.format_shopping_list_text(target_id)
    keyboard = build_shopping_list_keyboard(target_id)
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

async def settings_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Displays reminder settings."""
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)
    settings = kitchen_service.get_chat_settings(target_id)
    status_str = "Enabled 🔔" if settings["reminder_enabled"] else "Disabled 🔕"
    text = (
        "⚙️ *Kitchen Reminder Settings*\n\n"
        f"• Status: *{status_str}*\n"
        f"• Scheduled Day: *{settings['reminder_day']}*\n"
        f"• Scheduled Time: *{settings['reminder_time']}*\n\n"
        "Tap below to toggle reminder status or trigger a test reminder:"
    )
    toggle_label = "🔕 Disable Reminder" if settings["reminder_enabled"] else "🔔 Enable Reminder"
    keyboard = InlineKeyboardMarkup([
        [InlineKeyboardButton(toggle_label, callback_data="toggle_reminder")],
        [InlineKeyboardButton("🔔 Send Test Reminder Now", callback_data="remind_now")],
        [InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")],
    ])
    await update.message.reply_text(text, reply_markup=keyboard, parse_mode="Markdown")

# ----------------- Natural Text Handler (Quick-Add) -----------------

async def handle_text_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """
    Handles natural typed messages such as 'add ginger', 'add olive oil', etc.
    Also strips leading bot mentions like '@CoolKitchenBot add ginger' for group chats.
    Matches synopsis requirement FR8 and Table VIII / Table IX TC4.
    """
    raw_text = update.message.text.strip()
    chat_id = str(update.effective_chat.id)

    # Strip leading @bot_username mention if present
    text = re.sub(r"^@\w+\s+", "", raw_text, flags=re.IGNORECASE)

    # Check for "add <item>" pattern
    match = re.match(r"^add\s+(.+)$", text, re.IGNORECASE)
    if match:
        target_id = resolve_chat_household(chat_id)
        item_name = match.group(1).strip()
        ok, msg = kitchen_service.add_quick_item(target_id, item_name, status="Out")
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🛒 View Shopping List", callback_data="show_list")],
            [InlineKeyboardButton("🏠 Kitchen Dashboard", callback_data="main_menu")],
        ])
        await update.message.reply_text(f"✅ {msg}", reply_markup=keyboard)
        return

    # If message is just "shopping list" or "list"
    if text.lower() in ("shopping list", "list", "show list"):
        target_id = resolve_chat_household(chat_id)
        list_text = kitchen_service.format_shopping_list_text(target_id)
        keyboard = build_shopping_list_keyboard(target_id)
        await update.message.reply_text(list_text, reply_markup=keyboard, parse_mode="Markdown")
        return

# ----------------- Callback Query Handler -----------------

async def callback_query_handler(update: Update, context: ContextTypes.DEFAULT_TYPE):
    """Processes all inline button clicks."""
    query = update.callback_query
    await query.answer()
    data = query.data
    chat_id = str(update.effective_chat.id)
    target_id = resolve_chat_household(chat_id)

    if data == "main_menu":
        keyboard = build_kitchen_keyboard(target_id)
        text = (
            "🍽️ *Smart Kitchen Shopping List*\n"
            "_A Simple One-Tap Home Automation System_\n\n"
            "Tap any item to change its status between *Stocked* 🟢, *Low* 🟡, or *Out* 🔴:\n"
        )
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data.startswith("item:"):
        item_name = data.split(":", 1)[1]
        item = kitchen_service.get_item(target_id, item_name)
        status = item["status"] if item else "Unknown"
        emoji = STATUS_EMOJIS.get(status, "⚪")
        last_up = item["last_updated"] if item else "Never"

        text = (
            f"📦 *Item Details:* *{item_name}*\n"
            f"• Current Status: *{status}* {emoji}\n"
            f"• Last Updated: `{last_up}`\n\n"
            "Select new status with a single tap:"
        )
        keyboard = build_item_action_keyboard(item_name, status)
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data.startswith("set_status:"):
        _, item_name, new_status = data.split(":", 2)
        ok, msg = kitchen_service.update_item_status(target_id, item_name, new_status)
        await query.answer(f"{new_status}: {item_name}", show_alert=False)

        # Refresh kitchen keyboard
        keyboard = build_kitchen_keyboard(target_id)
        text = (
            f"✅ *Updated:* `{item_name}` is now *{new_status}* {STATUS_EMOJIS.get(new_status, '')}!\n\n"
            "🍽️ *Kitchen Inventory:*"
        )
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "show_list":
        text = kitchen_service.format_shopping_list_text(target_id)
        keyboard = build_shopping_list_keyboard(target_id)
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data.startswith("bought:"):
        item_name = data.split(":", 1)[1]
        ok, msg = kitchen_service.mark_bought(target_id, item_name)
        await query.answer(f"Bought: {item_name}", show_alert=False)

        text = kitchen_service.format_shopping_list_text(target_id)
        keyboard = build_shopping_list_keyboard(target_id)
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "bought_all":
        ok, msg, count = kitchen_service.mark_bought_everything(target_id)
        await query.answer("🎉 All items marked Stocked!", show_alert=True)

        keyboard = build_kitchen_keyboard(target_id)
        text = (
            f"🎉 *{msg}*\n\n"
            "All regular kitchen essentials are marked *Stocked* 🟢 and your shopping list is clean!\n\n"
            "🍽️ *Kitchen Inventory:*"
        )
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "quick_add_info":
        text = (
            "➕ *Quick-Add One-Off Items*\n\n"
            "To add a quick item that's not on the regular list, simply type it in the chat:\n\n"
            "👉 `add ginger`\n"
            "👉 `add olive oil`\n"
            "👉 `add brown bread`\n\n"
            "It will immediately appear on the shopping list!"
        )
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton("🛒 View Shopping List", callback_data="show_list")],
            [InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")],
        ])
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "remind_menu":
        settings = kitchen_service.get_chat_settings(target_id)
        status_str = "Enabled 🔔" if settings["reminder_enabled"] else "Disabled 🔕"
        text = (
            "⚙️ *Weekly Reminder Settings*\n\n"
            f"• Reminder Status: *{status_str}*\n"
            f"• Scheduled Day: *{settings['reminder_day']}*\n"
            f"• Scheduled Time: *{settings['reminder_time']}*\n\n"
            "The bot automatically sends the current shopping list before your weekly grocery day."
        )
        toggle_label = "🔕 Disable Reminder" if settings["reminder_enabled"] else "🔔 Enable Reminder"
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(toggle_label, callback_data="toggle_reminder")],
            [InlineKeyboardButton("🔔 Send Shopping Reminder Now", callback_data="remind_now")],
            [InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")],
        ])
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "toggle_reminder":
        settings = kitchen_service.get_chat_settings(target_id)
        new_val = not bool(settings["reminder_enabled"])
        kitchen_service.update_chat_settings(
            target_id,
            reminder_enabled=new_val,
            reminder_day=settings["reminder_day"],
            reminder_time=settings["reminder_time"]
        )
        await query.answer("Reminder setting updated!")
        # Direct re-render of reminder menu
        status_str = "Enabled 🔔" if new_val else "Disabled 🔕"
        text = (
            "⚙️ *Weekly Reminder Settings*\n\n"
            f"• Reminder Status: *{status_str}*\n"
            f"• Scheduled Day: *{settings['reminder_day']}*\n"
            f"• Scheduled Time: *{settings['reminder_time']}*\n\n"
            "The bot automatically sends the current shopping list before your weekly grocery day."
        )
        toggle_label = "🔕 Disable Reminder" if new_val else "🔔 Enable Reminder"
        keyboard = InlineKeyboardMarkup([
            [InlineKeyboardButton(toggle_label, callback_data="toggle_reminder")],
            [InlineKeyboardButton("🔔 Send Shopping Reminder Now", callback_data="remind_now")],
            [InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")],
        ])
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "remind_now":
        text = "⏰ *Weekly Shopping Reminder:*\n\n" + kitchen_service.format_shopping_list_text(target_id)
        keyboard = build_shopping_list_keyboard(target_id)
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "all_status":
        items = kitchen_service.get_all_items(target_id)
        text = "📋 *Full Kitchen Inventory Status:*\n\n"
        for item in items:
            emoji = STATUS_EMOJIS.get(item["status"], "⚪")
            tag = " *(one-off)*" if item["is_one_off"] else ""
            date_str = item["last_updated"].split(" ")[0]
            text += f"{emoji} *{item['item_name']}*{tag}: {item['status']} _({date_str})_\n"
        
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")]])
        await query.edit_message_text(text, reply_markup=keyboard, parse_mode="Markdown")

    elif data == "help_menu":
        help_text = (
            "📖 *Quick Help Guide*\n\n"
            "• Tap an item button to toggle `Low` 🟡 or `Out` 🔴.\n"
            "• Type `add <item>` to quick-add one-offs (e.g. `add ginger`).\n"
            "• Tap `🛒 View Shopping List` to review and check off items.\n"
            "• Tap `🎉 Bought Everything` to reset all items after shopping.\n"
            "• Share in family group chats so everyone sees the exact same list!"
        )
        keyboard = InlineKeyboardMarkup([[InlineKeyboardButton("🔙 Back to Kitchen", callback_data="main_menu")]])
        await query.edit_message_text(help_text, reply_markup=keyboard, parse_mode="Markdown")

async def post_init(application):
    """Sets bot commands and descriptions on startup."""
    commands = [
        BotCommand("start", "🍽️ Open Kitchen Dashboard"),
        BotCommand("list", "🛒 View Active Shopping List"),
        BotCommand("items", "📋 View All Kitchen Inventory"),
        BotCommand("link", "🔗 Link Chat to Family Household Code"),
        BotCommand("add", "➕ Quick Add One-Off Item (e.g. /add ginger)"),
        BotCommand("bought", "✅ Mark Item as Bought (Stocked)"),
        BotCommand("bought_all", "🎉 Bulk Reset All Items to Stocked"),
        BotCommand("remind", "⏰ Send Shopping Reminder Now"),
        BotCommand("settings", "⚙️ Reminder Schedule Settings"),
        BotCommand("help", "📖 User Guide & Help"),
    ]
    try:
        await application.bot.set_my_commands(commands)
        logger.info("Bot commands registered successfully with Telegram API.")
    except Exception as e:
        logger.warning(f"Could not register bot commands: {e}")

async def error_handler(update: object, context: ContextTypes.DEFAULT_TYPE):
    """Logs unhandled exceptions."""
    err_str = str(context.error)
    if "Conflict" in err_str or "terminated by other getUpdates" in err_str:
        logger.warning(
            "Telegram Bot Polling Conflict: Another terminal or process is running this bot. "
            "Only one instance can run at a time."
        )
        return
    if "ConnectError" in err_str or "NetworkError" in err_str or "RemoteProtocolError" in err_str:
        logger.warning(
            f"Telegram Network connection jitter: {err_str}. The bot is retrying automatically."
        )
        return
    logger.error("Exception while handling an update:", exc_info=context.error)

def create_bot_app(token: str):
    """Builds and configures the python-telegram-bot application with resilient networking."""
    init_db()
    proxy = config.TELEGRAM_PROXY

    # Configure resilient HTTPXRequest with increased connect/read timeouts (30-45s)
    # Default 5.0s in HTTPX fails when TLS negotiation or DNS takes longer on slower connections.
    req = HTTPXRequest(
        connection_pool_size=16,
        connect_timeout=30.0,
        read_timeout=30.0,
        write_timeout=30.0,
        pool_timeout=30.0,
        proxy=proxy,
    )
    get_updates_req = HTTPXRequest(
        connection_pool_size=16,
        connect_timeout=30.0,
        read_timeout=45.0,
        write_timeout=30.0,
        pool_timeout=30.0,
        proxy=proxy,
    )

    app = (
        ApplicationBuilder()
        .token(token)
        .request(req)
        .get_updates_request(get_updates_req)
        .post_init(post_init)
        .build()
    )

    # Commands
    app.add_handler(CommandHandler("start", start_command))
    app.add_handler(CommandHandler("list", list_command))
    app.add_handler(CommandHandler("items", items_command))
    app.add_handler(CommandHandler("link", link_command))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("add", add_command))
    app.add_handler(CommandHandler("bought", bought_command))
    app.add_handler(CommandHandler("bought_all", bought_all_command))
    app.add_handler(CommandHandler("add_regular", add_regular_command))
    app.add_handler(CommandHandler("remove_item", remove_item_command))
    app.add_handler(CommandHandler("remind", remind_command))
    app.add_handler(CommandHandler("settings", settings_command))

    # Natural message handler ('add ginger', etc.)
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_text_message))

    # Callback Query (Inline button clicks)
    app.add_handler(CallbackQueryHandler(callback_query_handler))

    # Error handler
    app.add_error_handler(error_handler)

    # Reminder scheduler
    setup_scheduler(app)

    return app

def main():
    """Main entry point to start the Telegram bot with resilient connection handling."""
    load_dotenv(override=True)
    token = config.get_bot_token()
    if not token or token == "YOUR_TELEGRAM_BOT_TOKEN_HERE":
        print("\n" + "=" * 65)
        print("⚠️  TELEGRAM_BOT_TOKEN IS NOT CONFIGURED!")
        print("=" * 65)
        print("To run the live Telegram bot:")
        print("1. Open Telegram and search for @BotFather")
        print("2. Send /newbot and follow instructions to get your FREE bot token")
        print("3. Put your token in .env or run:")
        print("   set TELEGRAM_BOT_TOKEN=your_token_here")
        print("   python run_bot.py")
        print("=" * 65 + "\n")
        return

    print("=" * 65)
    print("🚀 Starting Smart Kitchen Shopping List Telegram Bot (@CoolKitchenBot)...")
    print("📡 Network configuration: Resilient timeouts (30s connect / 45s read)")
    if config.TELEGRAM_PROXY:
        print(f"🔒 Proxy enabled: {config.TELEGRAM_PROXY}")
    print("=" * 65)

    reconnect_delay = 5
    max_reconnect_delay = 30
    consecutive_net_errors = 0

    while True:
        try:
            app = create_bot_app(token)
            # bootstrap_retries=-1 retries indefinitely on startup network failure
            app.run_polling(
                drop_pending_updates=True,
                bootstrap_retries=-1,
                timeout=20,
            )
            break
        except KeyboardInterrupt:
            print("\nBot stopped cleanly by user.")
            break
        except Exception as e:
            err_str = str(e)
            if "Conflict" in err_str or "terminated by other getUpdates" in err_str:
                print("\n" + "=" * 65)
                print("Notice: Another bot instance was running and was terminated (Conflict 409).")
                print("Please run start_bot.bat again to start clean polling.")
                print("=" * 65 + "\n")
                break
            elif "ConnectError" in err_str or "NetworkError" in err_str or "RemoteProtocolError" in err_str:
                consecutive_net_errors += 1
                current_delay = min(reconnect_delay * consecutive_net_errors, max_reconnect_delay)
                print(f"\n⚠️ Telegram Network Connection Error: {err_str}")
                print(f"🔄 Reconnecting in {current_delay} seconds (Attempt {consecutive_net_errors})...")
                print("💡 Tip: If your network or ISP blocks api.telegram.org, configure TELEGRAM_PROXY in .env.")
                try:
                    time.sleep(current_delay)
                except KeyboardInterrupt:
                    print("\nBot stopped cleanly by user during reconnect delay.")
                    break
            else:
                logger.error(f"Fatal error starting bot: {e}", exc_info=True)
                raise e

if __name__ == "__main__":
    main()
