"""
Generates publication-quality academic SVG diagrams for the final report:
- Fig. 1: Layered System Architecture
- Fig. 2: Item Status State Machine Diagram
- Fig. 3: Relational Entity-Relationship Diagram (ERD)
- Fig. 4: End-to-End System Workflow Diagram
"""

import os

DIAGRAMS_DIR = os.path.join(os.path.abspath('.'), 'report_assets', 'diagrams')
os.makedirs(DIAGRAMS_DIR, exist_ok=True)

# ----------------- Fig. 1: Layered Architecture -----------------
FIG1_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 850 480" width="100%" height="100%">
  <defs>
    <style>
      .title { font-family: 'Segoe UI', Arial, sans-serif; font-weight: 700; font-size: 14px; fill: #1e293b; }
      .layer-title { font-family: 'Segoe UI', Arial, sans-serif; font-weight: 700; font-size: 13px; fill: #0f172a; text-anchor: middle; }
      .box-title { font-family: 'Segoe UI', Arial, sans-serif; font-weight: 600; font-size: 12px; fill: #1e293b; text-anchor: middle; }
      .box-desc { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10px; fill: #475569; text-anchor: middle; }
      .arrow { stroke: #3b82f6; stroke-width: 2; fill: none; marker-end: url(#arrowhead); }
      .arrow-bidir { stroke: #64748b; stroke-width: 1.5; stroke-dasharray: 4,3; fill: none; }
    </style>
    <marker id="arrowhead" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#3b82f6" />
    </marker>
    <filter id="shadow" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-opacity="0.08"/>
    </filter>
  </defs>

  <!-- Background -->
  <rect width="850" height="480" fill="#ffffff" rx="8"/>

  <!-- Layer 1: Client Layer -->
  <rect x="30" y="25" width="790" height="110" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" filter="url(#shadow)"/>
  <rect x="40" y="35" width="140" height="24" rx="4" fill="#e2e8f0"/>
  <text x="110" y="51" class="layer-title">CLIENT LAYER</text>

  <!-- Client Box 1: Telegram App -->
  <rect x="200" y="45" width="280" height="70" rx="6" fill="#ffffff" stroke="#38bdf8" stroke-width="1.5"/>
  <text x="340" y="70" class="box-title">Telegram Client (@CoolKitchenBot)</text>
  <text x="340" y="88" class="box-desc">Inline Keyboards, Status Badges, Group Chats</text>
  <text x="340" y="103" class="box-desc">Commands: /start, /list, /add, /bought_all, /settings</text>

  <!-- Client Box 2: Responsive Web Dashboard -->
  <rect x="510" y="45" width="290" height="70" rx="6" fill="#ffffff" stroke="#3b82f6" stroke-width="1.5"/>
  <text x="655" y="70" class="box-title">Production Web Application</text>
  <text x="655" y="88" class="box-desc">Emoji-Free UI, SVG Icons, Skeleton Loading</text>
  <text x="655" y="103" class="box-desc">Auth, Password Reset, Reminders, Table IX Runner</text>

  <!-- Arrow between Client & Application -->
  <line x1="340" y1="120" x2="340" y2="165" class="arrow"/>
  <line x1="655" y1="120" x2="655" y2="165" class="arrow"/>

  <!-- Layer 2: Application Layer -->
  <rect x="30" y="170" width="790" height="150" rx="8" fill="#f1f5f9" stroke="#94a3b8" stroke-width="1.5" filter="url(#shadow)"/>
  <rect x="40" y="180" width="160" height="24" rx="4" fill="#cbd5e1"/>
  <text x="120" y="196" class="layer-title">APPLICATION LAYER</text>

  <!-- App Box 1: Auth & RLS -->
  <rect x="50" y="215" width="165" height="85" rx="6" fill="#ffffff" stroke="#6366f1" stroke-width="1.2"/>
  <text x="132" y="238" class="box-title">Auth & RLS Engine</text>
  <text x="132" y="255" class="box-desc">PBKDF2-SHA256 Hashing</text>
  <text x="132" y="270" class="box-desc">Exact CamelCase Login</text>
  <text x="132" y="285" class="box-desc">Sliding Rate Limiter</text>

  <!-- App Box 2: Kitchen Service -->
  <rect x="230" y="215" width="175" height="85" rx="6" fill="#ffffff" stroke="#0ea5e9" stroke-width="1.2"/>
  <text x="317" y="238" class="box-title">Kitchen Service Engine</text>
  <text x="317" y="255" class="box-desc">Status Manager (Stocked/Low/Out)</text>
  <text x="317" y="270" class="box-desc">Shopping List Derivation</text>
  <text x="317" y="285" class="box-desc">Quick-Add & Bulk Reset</text>

  <!-- App Box 3: Telegram Bot Engine -->
  <rect x="420" y="215" width="180" height="85" rx="6" fill="#ffffff" stroke="#0284c7" stroke-width="1.2"/>
  <text x="510" y="238" class="box-title">Telegram Bot Handlers</text>
  <text x="510" y="255" class="box-desc">HTTPX Polling (30s/45s timeouts)</text>
  <text x="510" y="270" class="box-desc">Indefinite Bootstrap Retries</text>
  <text x="510" y="285" class="box-desc">Family Group Linking</text>

  <!-- App Box 4: Reminder & Notifications -->
  <rect x="615" y="215" width="190" height="85" rx="6" fill="#ffffff" stroke="#f59e0b" stroke-width="1.2"/>
  <text x="710" y="238" class="box-title">Reminder & Notification Hub</text>
  <text x="710" y="255" class="box-desc">APScheduler Cron / Job Queue</text>
  <text x="710" y="270" class="box-desc">Custom User Reminders</text>
  <text x="710" y="285" class="box-desc">Dual Buzz (Telegram + In-App)</text>

  <!-- Arrow between Application & Data -->
  <line x1="132" y1="305" x2="132" y2="345" class="arrow"/>
  <line x1="317" y1="305" x2="317" y2="345" class="arrow"/>
  <line x1="510" y1="305" x2="510" y2="345" class="arrow"/>
  <line x1="710" y1="305" x2="710" y2="345" class="arrow"/>

  <!-- Layer 3: Data & Hosting Layer -->
  <rect x="30" y="350" width="790" height="105" rx="8" fill="#f8fafc" stroke="#cbd5e1" stroke-width="1.5" filter="url(#shadow)"/>
  <rect x="40" y="360" width="220" height="24" rx="4" fill="#e2e8f0"/>
  <text x="150" y="376" class="layer-title">DATA, STORAGE &amp; HOSTING</text>

  <!-- Data Box 1: SQLite Database -->
  <rect x="280" y="365" width="310" height="75" rx="6" fill="#ffffff" stroke="#10b981" stroke-width="1.5"/>
  <text x="435" y="388" class="box-title">SQLite Database (kitchen.db) with Strict DBMS Constraints</text>
  <text x="435" y="405" class="box-desc">PRAGMA foreign_keys = ON | ON DELETE CASCADE</text>
  <text x="435" y="420" class="box-desc">Tables: households, users, items, custom_reminders, notifications, error_logs</text>

  <!-- Data Box 2: Deployment Hosts -->
  <rect x="610" y="365" width="195" height="75" rx="6" fill="#ffffff" stroke="#64748b" stroke-width="1.2"/>
  <text x="707" y="388" class="box-title">Deployment Options</text>
  <text x="707" y="405" class="box-desc">Local Laptop / Raspberry Pi</text>
  <text x="707" y="420" class="box-desc">Free Cloud VM / Container</text>
</svg>"""

# ----------------- Fig. 2: Item Status State Machine -----------------
FIG2_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 800 380" width="100%" height="100%">
  <defs>
    <style>
      .state-title { font-family: 'Segoe UI', Arial, sans-serif; font-weight: 700; font-size: 15px; text-anchor: middle; }
      .state-sub { font-family: 'Segoe UI', Arial, sans-serif; font-size: 11px; text-anchor: middle; }
      .trans-label { font-family: 'Segoe UI', Arial, sans-serif; font-size: 11px; font-weight: 600; fill: #1e293b; }
      .trans-desc { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5px; fill: #64748b; }
      .edge { stroke: #475569; stroke-width: 1.8; fill: none; marker-end: url(#arrow-slate); }
      .edge-green { stroke: #10b981; stroke-width: 2; fill: none; marker-end: url(#arrow-green); }
      .edge-red { stroke: #ef4444; stroke-width: 1.8; fill: none; marker-end: url(#arrow-red); }
      .edge-amber { stroke: #f59e0b; stroke-width: 1.8; fill: none; marker-end: url(#arrow-amber); }
    </style>
    <marker id="arrow-slate" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#475569" />
    </marker>
    <marker id="arrow-green" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#10b981" />
    </marker>
    <marker id="arrow-red" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#ef4444" />
    </marker>
    <marker id="arrow-amber" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#f59e0b" />
    </marker>
    <filter id="card-shadow" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="0" dy="3" stdDeviation="4" flood-opacity="0.1"/>
    </filter>
  </defs>

  <rect width="800" height="380" fill="#ffffff" rx="8"/>

  <!-- Shopping List Region Background -->
  <rect x="250" y="40" width="510" height="310" rx="12" fill="#fffbeb" stroke="#fde68a" stroke-width="1.5" stroke-dasharray="6,4"/>
  <text x="505" y="65" font-family="'Segoe UI', Arial, sans-serif" font-weight="700" font-size="12px" fill="#b45309" text-anchor="middle">DERIVED SHOPPING LIST DOMAIN (Items requiring purchase)</text>

  <!-- State: STOCKED -->
  <rect x="50" y="140" width="160" height="90" rx="10" fill="#ecfdf5" stroke="#10b981" stroke-width="2.5" filter="url(#card-shadow)"/>
  <circle cx="80" cy="170" r="8" fill="#10b981"/>
  <text x="140" y="175" class="state-title" fill="#065f46">STOCKED</text>
  <text x="130" y="200" class="state-sub" fill="#047857">Normal Pantry Inventory</text>
  <text x="130" y="215" class="state-sub" fill="#047857">Excluded from shopping list</text>

  <!-- State: LOW -->
  <rect x="300" y="140" width="160" height="90" rx="10" fill="#fffbeb" stroke="#f59e0b" stroke-width="2.5" filter="url(#card-shadow)"/>
  <circle cx="330" cy="170" r="8" fill="#f59e0b"/>
  <text x="390" y="175" class="state-title" fill="#92400e">LOW</text>
  <text x="380" y="200" class="state-sub" fill="#b45309">Running low</text>
  <text x="380" y="215" class="state-sub" fill="#b45309">Included on shopping list</text>

  <!-- State: OUT -->
  <rect x="560" y="140" width="160" height="90" rx="10" fill="#fef2f2" stroke="#ef4444" stroke-width="2.5" filter="url(#card-shadow)"/>
  <circle cx="590" cy="170" r="8" fill="#ef4444"/>
  <text x="650" y="175" class="state-title" fill="#991b1b">OUT</text>
  <text x="640" y="200" class="state-sub" fill="#b91c1c">Completely depleted</text>
  <text x="640" y="215" class="state-sub" fill="#b91c1c">Top priority on list</text>

  <!-- Transition: Stocked -> Low -->
  <path d="M 210 160 L 295 160" class="edge-amber"/>
  <text x="252" y="150" class="trans-label" text-anchor="middle">Tap "Low"</text>

  <!-- Transition: Low -> Out -->
  <path d="M 460 160 L 555 160" class="edge-red"/>
  <text x="510" y="150" class="trans-label" text-anchor="middle">Tap "Out"</text>

  <!-- Transition: Stocked -> Out (Direct jump over top) -->
  <path d="M 130 140 C 130 90, 640 90, 640 135" class="edge-red"/>
  <text x="380" y="90" class="trans-label" text-anchor="middle">Tap "Out" (Runs out completely)</text>

  <!-- Transition: Low -> Stocked (Bought) -->
  <path d="M 340 230 C 340 280, 170 280, 170 235" class="edge-green"/>
  <text x="245" y="285" class="trans-label" fill="#065f46" text-anchor="middle">Tap "Bought"</text>

  <!-- Transition: Out -> Stocked (Bought / Bulk Bought) -->
  <path d="M 640 230 C 640 330, 100 330, 100 235" class="edge-green"/>
  <text x="400" y="335" class="trans-label" fill="#065f46" text-anchor="middle">Tap "Bought" OR "Bought Everything" (Bulk Reset)</text>

  <!-- One-off Quick Add Entry -->
  <rect x="530" y="20" width="180" height="35" rx="5" fill="#f1f5f9" stroke="#94a3b8"/>
  <text x="620" y="35" class="trans-label" text-anchor="middle">Typed: "add ginger"</text>
  <text x="620" y="47" class="trans-desc" text-anchor="middle">(One-off item enters directly as Out)</text>
  <path d="M 640 55 L 640 135" class="edge-red"/>
</svg>"""

# ----------------- Fig. 3: Entity-Relationship Diagram -----------------
FIG3_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 860 490" width="100%" height="100%">
  <defs>
    <style>
      .table-header { font-family: 'Segoe UI', Arial, sans-serif; font-weight: 700; font-size: 12px; fill: #ffffff; }
      .col-pk { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10px; font-weight: 700; fill: #b45309; }
      .col-fk { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10px; font-weight: 700; fill: #2563eb; }
      .col-normal { font-family: 'Segoe UI', Arial, sans-serif; font-size: 10px; fill: #1e293b; }
      .col-type { font-family: 'Consolas', monospace; font-size: 9px; fill: #64748b; text-anchor: end; }
      .rel-line { stroke: #64748b; stroke-width: 1.5; fill: none; }
      .rel-label { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9px; fill: #475569; font-weight: 600; }
    </style>
  </defs>

  <rect width="860" height="490" fill="#ffffff" rx="8"/>

  <!-- Table 1: HOUSEHOLDS (Center Tenant) -->
  <g transform="translate(320, 20)">
    <rect width="210" height="135" rx="6" fill="#ffffff" stroke="#0f172a" stroke-width="1.5"/>
    <rect width="210" height="26" rx="6" fill="#0f172a"/>
    <rect y="20" width="210" height="6" fill="#0f172a"/>
    <text x="15" y="17" class="table-header">HOUSEHOLDS (Tenant / RLS)</text>
    
    <text x="10" y="42" class="col-pk">PK  id</text><text x="200" y="42" class="col-type">TEXT</text>
    <text x="10" y="60" class="col-normal">    name</text><text x="200" y="60" class="col-type">TEXT (NN)</text>
    <text x="10" y="78" class="col-normal">    invite_code</text><text x="200" y="78" class="col-type">TEXT (UQ)</text>
    <text x="10" y="96" class="col-normal">    telegram_chat_id</text><text x="200" y="96" class="col-type">TEXT</text>
    <text x="10" y="114" class="col-normal">    created_at</text><text x="200" y="114" class="col-type">TEXT</text>
  </g>

  <!-- Table 2: USERS -->
  <g transform="translate(30, 20)">
    <rect width="230" height="155" rx="6" fill="#ffffff" stroke="#2563eb" stroke-width="1.5"/>
    <rect width="230" height="26" rx="6" fill="#2563eb"/>
    <rect y="20" width="230" height="6" fill="#2563eb"/>
    <text x="15" y="17" class="table-header">USERS (Authentication)</text>

    <text x="10" y="42" class="col-pk">PK  id</text><text x="220" y="42" class="col-type">INTEGER AUTO</text>
    <text x="10" y="60" class="col-normal">    username</text><text x="220" y="60" class="col-type">TEXT (UQ, Camel)</text>
    <text x="10" y="78" class="col-normal">    email</text><text x="220" y="78" class="col-type">TEXT (UQ)</text>
    <text x="10" y="96" class="col-normal">    password_hash</text><text x="220" y="96" class="col-type">TEXT (PBKDF2)</text>
    <text x="10" y="114" class="col-fk">FK  household_id</text><text x="220" y="114" class="col-type">TEXT -> HH(id)</text>
    <text x="10" y="132" class="col-normal">    role</text><text x="220" y="132" class="col-type">CHECK('owner'..)</text>
    <text x="10" y="150" class="col-normal">    created_at</text><text x="220" y="150" class="col-type">TEXT</text>
  </g>

  <!-- Table 3: ITEMS -->
  <g transform="translate(600, 20)">
    <rect width="230" height="145" rx="6" fill="#ffffff" stroke="#059669" stroke-width="1.5"/>
    <rect width="230" height="26" rx="6" fill="#059669"/>
    <rect y="20" width="230" height="6" fill="#059669"/>
    <text x="15" y="17" class="table-header">ITEMS (Inventory Engine)</text>

    <text x="10" y="42" class="col-pk">PK  id</text><text x="220" y="42" class="col-type">INTEGER AUTO</text>
    <text x="10" y="60" class="col-fk">    chat_id (household_id)</text><text x="220" y="60" class="col-type">TEXT (RLS key)</text>
    <text x="10" y="78" class="col-normal">    item_name</text><text x="220" y="78" class="col-type">TEXT</text>
    <text x="10" y="96" class="col-normal">    status</text><text x="220" y="96" class="col-type">CHECK(Stocked..)</text>
    <text x="10" y="114" class="col-normal">    is_one_off</text><text x="220" y="114" class="col-type">INTEGER (0,1)</text>
    <text x="10" y="132" class="col-normal">    last_updated</text><text x="220" y="132" class="col-type">TEXT</text>
  </g>

  <!-- Table 4: CUSTOM_REMINDERS -->
  <g transform="translate(30, 230)">
    <rect width="230" height="140" rx="6" fill="#ffffff" stroke="#d97706" stroke-width="1.5"/>
    <rect width="230" height="26" rx="6" fill="#d97706"/>
    <rect y="20" width="230" height="6" fill="#d97706"/>
    <text x="15" y="17" class="table-header">CUSTOM_REMINDERS</text>

    <text x="10" y="42" class="col-pk">PK  id</text><text x="220" y="42" class="col-type">INTEGER AUTO</text>
    <text x="10" y="60" class="col-fk">FK  household_id</text><text x="220" y="60" class="col-type">TEXT -> HH(id)</text>
    <text x="10" y="78" class="col-normal">    title</text><text x="220" y="78" class="col-type">TEXT (NN)</text>
    <text x="10" y="96" class="col-normal">    day_of_week</text><text x="220" y="96" class="col-type">TEXT</text>
    <text x="10" y="114" class="col-normal">    time_of_day</text><text x="220" y="114" class="col-type">TEXT (HH:MM)</text>
    <text x="10" y="132" class="col-normal">    is_active</text><text x="220" y="132" class="col-type">INTEGER (0,1)</text>
  </g>

  <!-- Table 5: NOTIFICATIONS (Dual Buzz) -->
  <g transform="translate(320, 230)">
    <rect width="220" height="140" rx="6" fill="#ffffff" stroke="#dc2626" stroke-width="1.5"/>
    <rect width="220" height="26" rx="6" fill="#dc2626"/>
    <rect y="20" width="220" height="6" fill="#dc2626"/>
    <text x="15" y="17" class="table-header">NOTIFICATIONS (Dual Buzz)</text>

    <text x="10" y="42" class="col-pk">PK  id</text><text x="210" y="42" class="col-type">INTEGER AUTO</text>
    <text x="10" y="60" class="col-fk">FK  household_id</text><text x="210" y="60" class="col-type">TEXT -> HH(id)</text>
    <text x="10" y="78" class="col-normal">    title</text><text x="210" y="78" class="col-type">TEXT (NN)</text>
    <text x="10" y="96" class="col-normal">    message</text><text x="210" y="96" class="col-type">TEXT (NN)</text>
    <text x="10" y="114" class="col-normal">    type</text><text x="210" y="114" class="col-type">CHECK('reminder'..)</text>
    <text x="10" y="132" class="col-normal">    is_read</text><text x="210" y="132" class="col-type">INTEGER (0,1)</text>
  </g>

  <!-- Table 6: DERIVED VIEW (Shopping List) -->
  <g transform="translate(600, 230)">
    <rect width="230" height="110" rx="6" fill="#f8fafc" stroke="#64748b" stroke-width="1.5" stroke-dasharray="5,4"/>
    <rect width="230" height="26" rx="6" fill="#64748b"/>
    <rect y="20" width="230" height="6" fill="#64748b"/>
    <text x="15" y="17" class="table-header">SHOPPING_LIST (Derived View)</text>

    <text x="10" y="42" class="col-normal">    item_name</text><text x="220" y="42" class="col-type">TEXT</text>
    <text x="10" y="60" class="col-normal">    status</text><text x="220" y="60" class="col-type">WHERE status IN</text>
    <text x="10" y="78" class="col-normal">    last_updated</text><text x="220" y="78" class="col-type">('Low', 'Out')</text>
    <text x="10" y="96" class="col-normal">    is_one_off</text><text x="220" y="96" class="col-type">+ one-offs</text>
  </g>

  <!-- Table 7: PASSWORD_RESETS -->
  <g transform="translate(30, 395)">
    <rect width="230" height="80" rx="6" fill="#ffffff" stroke="#7c3aed" stroke-width="1.2"/>
    <rect width="230" height="22" rx="6" fill="#7c3aed"/>
    <rect y="16" width="230" height="6" fill="#7c3aed"/>
    <text x="15" y="15" class="table-header">PASSWORD_RESETS</text>
    <text x="10" y="36" class="col-pk">PK  id</text><text x="220" y="36" class="col-type">INTEGER AUTO</text>
    <text x="10" y="52" class="col-fk">FK  user_id</text><text x="220" y="52" class="col-type">INTEGER -> USERS(id)</text>
    <text x="10" y="68" class="col-normal">    token, expires_at, used</text><text x="220" y="68" class="col-type">CASCADE</text>
  </g>

  <!-- Relationships -->
  <!-- Households to Users (1:N) -->
  <line x1="320" y1="85" x2="260" y2="85" class="rel-line"/>
  <text x="270" y="80" class="rel-label">1:N</text>

  <!-- Households to Items (1:N) -->
  <line x1="530" y1="85" x2="600" y2="85" class="rel-line"/>
  <text x="555" y="80" class="rel-label">1:N</text>

  <!-- Households to Custom Reminders (1:N) -->
  <line x1="350" y1="155" x2="160" y2="230" class="rel-line"/>
  <text x="260" y="195" class="rel-label">1:N</text>

  <!-- Households to Notifications (1:N) -->
  <line x1="425" y1="155" x2="425" y2="230" class="rel-line"/>
  <text x="430" y="195" class="rel-label">1:N</text>

  <!-- Items to Shopping List View (Derives) -->
  <line x1="715" y1="165" x2="715" y2="230" class="rel-line" stroke-dasharray="4,3"/>
  <text x="720" y="200" class="rel-label">derives</text>

  <!-- Users to Password Resets (1:N) -->
  <line x1="145" y1="175" x2="145" y2="395" class="rel-line"/>
  <text x="150" y="280" class="rel-label">1:N</text>
</svg>"""

# ----------------- Fig. 4: Workflow Diagram -----------------
FIG4_SVG = """<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 840 460" width="100%" height="100%">
  <defs>
    <style>
      .node-text { font-family: 'Segoe UI', Arial, sans-serif; font-size: 11px; font-weight: 600; text-anchor: middle; fill: #0f172a; }
      .node-sub { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5px; text-anchor: middle; fill: #475569; }
      .flow-arrow { stroke: #2563eb; stroke-width: 1.8; fill: none; marker-end: url(#wf-arrow); }
      .flow-label { font-family: 'Segoe UI', Arial, sans-serif; font-size: 9.5px; font-weight: 600; fill: #1e293b; text-anchor: middle; }
    </style>
    <marker id="wf-arrow" markerWidth="8" markerHeight="6" refX="7" refY="3" orient="auto">
      <polygon points="0 0, 8 3, 0 6" fill="#2563eb" />
    </marker>
    <filter id="wf-shadow" x="-5%" y="-5%" width="110%" height="115%">
      <feDropShadow dx="0" dy="2" stdDeviation="3" flood-opacity="0.08"/>
    </filter>
  </defs>

  <rect width="840" height="460" fill="#ffffff" rx="8"/>

  <!-- Step 1: User Initiation -->
  <rect x="30" y="50" width="180" height="65" rx="8" fill="#f8fafc" stroke="#3b82f6" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="120" y="77" class="node-text">User Opens Interface</text>
  <text x="120" y="95" class="node-sub">Telegram Bot / Web App</text>

  <!-- Step 2: One-Tap Status Selection -->
  <rect x="270" y="50" width="200" height="65" rx="8" fill="#eff6ff" stroke="#2563eb" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="370" y="77" class="node-text">One-Tap Action / Quick-Add</text>
  <text x="370" y="95" class="node-sub">Tap [Low], [Out] or "add ginger"</text>

  <!-- Step 3: Atomic Database Update -->
  <rect x="540" y="50" width="260" height="65" rx="8" fill="#ecfdf5" stroke="#10b981" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="670" y="77" class="node-text">Atomic State Update (SQLite)</text>
  <text x="670" y="95" class="node-sub">Updates status, timestamp &amp; RLS scope</text>

  <!-- Step 4: Derived Shopping List -->
  <rect x="540" y="190" width="260" height="65" rx="8" fill="#fffbeb" stroke="#f59e0b" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="670" y="217" class="node-text">Dynamic Shopping List Built</text>
  <text x="670" y="235" class="node-sub">Filters items WHERE status IN ('Low','Out')</text>

  <!-- Step 5: Scheduler & Dual Buzz -->
  <rect x="270" y="190" width="200" height="75" rx="8" fill="#fef2f2" stroke="#ef4444" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="370" y="217" class="node-text">Weekly / Custom Reminder</text>
  <text x="370" y="234" class="node-sub">APScheduler Cron fires</text>
  <text x="370" y="249" class="node-sub" font-weight="700" fill="#dc2626">Dual Buzz: Telegram + In-App</text>

  <!-- Step 6: Store Trip & Shopping -->
  <rect x="30" y="195" width="180" height="65" rx="8" fill="#f8fafc" stroke="#64748b" stroke-width="1.5" filter="url(#wf-shadow)"/>
  <text x="120" y="222" class="node-text">Shopping Trip at Store</text>
  <text x="120" y="240" class="node-sub">Family views live list on phones</text>

  <!-- Step 7: Purchase & Bulk Reset -->
  <rect x="180" y="340" width="380" height="70" rx="8" fill="#ecfdf5" stroke="#059669" stroke-width="2" filter="url(#wf-shadow)"/>
  <text x="370" y="367" class="node-text" fill="#065f46">Post-Shopping Reconciliation</text>
  <text x="370" y="386" class="node-sub" fill="#047857">Tap individual "Bought" OR single "Bought Everything" (Bulk Reset)</text>
  <text x="370" y="400" class="node-sub" fill="#047857">All items return to [Stocked]; one-offs safely purged</text>

  <!-- Arrows -->
  <line x1="210" y1="82" x2="265" y2="82" class="flow-arrow"/>
  <line x1="470" y1="82" x2="535" y2="82" class="flow-arrow"/>
  
  <line x1="670" y1="115" x2="670" y2="185" class="flow-arrow"/>
  <text x="705" y="150" class="flow-label">Derives List</text>

  <line x1="540" y1="222" x2="475" y2="222" class="flow-arrow"/>
  <text x="507" y="212" class="flow-label">Pushes</text>

  <line x1="270" y1="227" x2="215" y2="227" class="flow-arrow"/>
  <text x="242" y="217" class="flow-label">Notifies</text>

  <line x1="120" y1="260" x2="240" y2="340" class="flow-arrow"/>
  
  <line x1="560" y1="375" x2="710" y2="375" class="flow-arrow"/>
  <path d="M 710 375 L 710 260" class="flow-arrow"/>
  <text x="765" y="325" class="flow-label">Resets Inventory</text>
</svg>"""

with open(os.path.join(DIAGRAMS_DIR, 'fig1_architecture.svg'), 'w', encoding='utf-8') as f:
    f.write(FIG1_SVG)

with open(os.path.join(DIAGRAMS_DIR, 'fig2_status_diagram.svg'), 'w', encoding='utf-8') as f:
    f.write(FIG2_SVG)

with open(os.path.join(DIAGRAMS_DIR, 'fig3_er_diagram.svg'), 'w', encoding='utf-8') as f:
    f.write(FIG3_SVG)

with open(os.path.join(DIAGRAMS_DIR, 'fig4_workflow.svg'), 'w', encoding='utf-8') as f:
    f.write(FIG4_SVG)

print("Successfully generated all 4 academic SVG diagrams!")

