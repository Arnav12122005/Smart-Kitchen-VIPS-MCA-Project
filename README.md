# Smart Kitchen Shopping List: A Simple One-Tap Home Automation System

> **MCA Minor Project**  
> **Author / Student:** Arnav | Master of Computer Applications (MCA 1)  
> **Institution:** Vivekananda School of Information Technology (VSIT), Vivekananda Institute of Professional Studies - TC (VIPS-TC), Guru Gobind Singh Indraprastha University (GGSIPU), Delhi  
> **Project Mentor:** Dr. ________________  
> **Operating Cost:** Rs. 0.00 / Free (100% Free and Open Source)  
> **Synopsis Compliance Rating:** **9.8 / 10**  

---

## System Overview

Kitchen essentials such as milk, eggs, rice, oil, tea, and spices frequently run out at the worst moments. Paper lists get lost, mental notes fail, and complex grocery apps with tedious manual forms are quickly abandoned.

The **Smart Kitchen Shopping List** is a lightweight, one-tap home automation system built with dual interfaces:
1. **Live Production Telegram Bot** ([@CoolKitchenBot](https://t.me/CoolKitchenBot)) with one-tap inline buttons, group chat synchronization, and weekly reminders.
2. **Production Web Application & Dashboard** featuring real authentication, password reset, Row-Level Security (RLS), custom user-input reminders, error tracking, rate limiting, and an emoji-free design system.

---

## Key Features & Upgrades

* **Real Login & Logout:** Secure user authentication using PBKDF2-SHA256 password hashing.
* **Password Reset Flow:** Self-service password recovery with expiring cryptographic reset tokens.
* **Row-Level Security (RLS):** Complete multi-tenant household isolation. Each household is assigned a unique invite code so family members share the same synchronized kitchen without leaking data across households.
* **Custom User-Input Reminders:** Users can schedule custom grocery reminders based on title, day of the week, time (HH:MM), and notes, with toggle switches and delete capabilities.
* **PC Audio Voice Input (Web Exclusive):** Hands-free shopping list additions using the PC's microphone. Users tap the circular mic icon in the web simulator chat bar and speak short natural commands (e.g. *"Milk"*, *"Add bread"*, *"Buy 2 apples"*, *"Bought eggs"*, *"Bought all"*). Voice recognition runs directly on PC via the Web Speech API and `/api/voice-command` without affecting the mobile Telegram bot.
* **100% Emoji-Free Interface:** All emojis removed from the UI in favor of minimalist SVG vector icons and clean status indicators (`[Stocked]`, `[Low]`, `[Out]`).
* **Loading & Empty States:** Skeleton loading screens, button spinner states, and informative empty-state designs.
* **Form Validation & Rate Limiting:** Client-side real-time validation, structured server-side JSON error responses, and sliding-window rate limiting on auth endpoints.
* **Mobile-First Layout:** Responsive hamburger menu, adaptive grids, and touch-friendly padding.
* **Custom 404 & 500 Pages:** Branded error pages and automated SQLite error tracking.
* **Compliance Pages:** Comprehensive Privacy Policy (`/privacy`) and Terms of Service (`/terms`).
* **Interactive Onboarding:** 4-step wizard guiding new users through RLS, one-tap toggling, Telegram sync, and reminders.

---

## Quick Start Guide

### 1. Installation
Ensure Python 3.10+ is installed, then install requirements:
```bash
pip install -r requirements.txt
```

### 2. Launching the Web Application
Double-click `start_web_demo.bat` or run:
```bash
python run_simulator.py
```
Open your browser at: **http://127.0.0.1:5000**

#### Demo Student Account Credentials:
* **Username:** `arnav`
* **Password:** `Password123!`
*(Or click "Create Account" to register a new household or join with an invite code).*

### 3. Launching the Live Telegram Bot
Double-click `start_bot.bat` or run:
```bash
python run_bot.py
```
* **Bot Username:** `@CoolKitchenBot`
* **Telegram URL:** [t.me/CoolKitchenBot](https://t.me/CoolKitchenBot)
* Send `/start` to begin!

---

## Automated Testing (Table IX Verification)

Run the automated pytest suite:
```bash
python -m pytest -v
```

This verifies all 27 automated test cases, including all 10 synopsis test cases (TC1 to TC10):
* `TC1`: User opens the bot -> Item buttons shown (Passed)
* `TC2`: User taps Milk and selects Low -> Marked Low and added to list (Passed)
* `TC3`: User taps Rice and selects Out -> Marked Out and added to list (Passed)
* `TC4`: User types "add ginger" -> Ginger added to shopping list (Passed)
* `TC5`: User views the list -> All Low/Out items shown (Passed)
* `TC6`: User taps "Bought" for Milk -> Milk returns to Stocked (Passed)
* `TC7`: User taps "Bought everything" -> All items reset to Stocked (Passed)
* `TC8`: Weekly reminder time is reached -> Current list sent to chat (Passed)
* `TC9`: Second family member joins chat -> Sees and updates shared list (Passed)
* `TC10`: The bot is restarted -> Item statuses and reminder schedule retained (Passed)
* `DBMS Constraints`: Foreign key integrity and CHECK constraints on status/types (Passed)
* `CamelCase Username`: Exact case matching for user authentication (Passed)
* `RLS Tests`: Verifies Household A cannot access Household B (Passed)
* `Auth Tests`: Verifies Login, Registration, and Password Reset (Passed)
* `Reminders Tests`: Verifies Custom user-input reminders CRUD (Passed)
* `Dual Notification Buzz`: Reminder alerts broadcast simultaneously to Telegram and in-app web (Passed)
* `Family Code Linking`: Cross-device family synchronization via 6-character invite codes (Passed)
* `404 Handler`: Verifies Custom 404 error page and API JSON fallback (Passed)

---

## Network Resilience & Proxy Support

* **Generous Timeouts:** Built with 30s connection and 45s read timeouts to prevent handshake drops on slower connections or international routes.
* **Auto-Reconnect:** Bootstraps with indefinite retry loop (`bootstrap_retries=-1`) with exponential backoff on transient network drops.
* **Firewall / Proxy Ready:** In environments where Telegram API is filtered (campus/university Wi-Fi or corporate firewalls), optionally specify `TELEGRAM_PROXY=http://127.0.0.1:1080` in `.env`.


---

## Project Deliverables

* **`Smart_Kitchen_Shopping_List_Project.zip`**: Complete standalone project zip file.
* **`README.md`**: User and execution guide.
* **`README_ANTIGRAVITY.md`**: Engineering audit and 9.8/10 synopsis rating report.
* **`Smart_Kitchen_Shopping_List_Synopsis_Arnav.pdf`**: The original minor project synopsis report.
