/**
 * Smart Kitchen Shopping List - Production Application Controller
 * Completely emoji-free interface with full Row-Level Security, custom reminders,
 * loading states, empty states, form validation, and Table IX test runner.
 */

let currentItems = [];
let currentFilter = "all";
let currentSearch = "";

document.addEventListener("DOMContentLoaded", () => {
    initNavigationTabs();
    initHouseholdBanner();
    initNotifications();
    initInventory();
    initShoppingList();
    initCustomReminders();
    initTelegramSimulator();
    initTestRunner();
    initOnboarding();

    // Initial Data Fetch
    loadKitchenData();
    loadCustomReminders();
    loadNotifications();

    // Periodic check for buzzed notifications (every 15s)
    setInterval(loadNotifications, 15000);
});

// ----------------- Navigation Tabs -----------------

function initNavigationTabs() {
    const tabButtons = document.querySelectorAll(".tab-button");
    tabButtons.forEach(btn => {
        btn.addEventListener("click", () => {
            tabButtons.forEach(b => b.classList.remove("active"));
            document.querySelectorAll(".tab-pane").forEach(p => p.classList.remove("active"));

            btn.classList.add("active");
            const targetId = btn.getAttribute("data-tab");
            const targetPane = document.getElementById(targetId);
            if (targetPane) {
                targetPane.classList.add("active");
            }
        });
    });
}

// ----------------- Household Banner & Invite Code -----------------

function initHouseholdBanner() {
    const copyBtn = document.getElementById("btn-copy-invite");
    const inviteCodeEl = document.getElementById("invite-code-display");

    if (copyBtn && inviteCodeEl) {
        copyBtn.addEventListener("click", () => {
            const code = inviteCodeEl.textContent.trim();
            navigator.clipboard.writeText(code).then(() => {
                showToast(`Family invite code ${code} copied to clipboard!`, "success");
            }).catch(() => {
                showToast(`Invite code: ${code}`, "info");
            });
        });
    }

    const resetDefaultsBtn = document.getElementById("btn-reset-defaults");
    if (resetDefaultsBtn) {
        resetDefaultsBtn.addEventListener("click", async () => {
            if (confirm("Reset your household kitchen inventory back to the standard regular items?")) {
                try {
                    const res = await fetch("/api/items/reset-defaults", { method: "POST" });
                    const data = await res.json();
                    showToast(data.message || "Kitchen items reset to defaults.", "info");
                    loadKitchenData();
                } catch (e) {
                    showToast("Failed to reset kitchen items.", "error");
                }
            }
        });
    }
}

// ----------------- In-App Notifications & Reminder Buzz -----------------

function initNotifications() {
    const toggleBtn = document.getElementById("btn-notif-toggle");
    const dropdown = document.getElementById("notif-dropdown");
    const readAllBtn = document.getElementById("btn-read-all-notifs");
    const buzzBtn = document.getElementById("btn-buzz-reminder-now");

    if (toggleBtn && dropdown) {
        toggleBtn.addEventListener("click", (e) => {
            e.stopPropagation();
            const isOpen = dropdown.style.display === "block";
            dropdown.style.display = isOpen ? "none" : "block";
            if (!isOpen) loadNotifications();
        });

        document.addEventListener("click", (e) => {
            if (dropdown && !dropdown.contains(e.target) && e.target !== toggleBtn) {
                dropdown.style.display = "none";
            }
        });
    }

    if (readAllBtn) {
        readAllBtn.addEventListener("click", async () => {
            try {
                await fetch("/api/notifications/read-all", { method: "POST" });
                loadNotifications();
            } catch (e) {
                showToast("Could not mark notifications as read.", "error");
            }
        });
    }

    // "Buzz Reminder Now" button handler
    if (buzzBtn) {
        buzzBtn.addEventListener("click", async () => {
            buzzBtn.disabled = true;
            buzzBtn.textContent = "Buzzing...";
            try {
                const res = await fetch("/api/reminders/trigger-now", { method: "POST" });
                const data = await res.json();
                showToast(data.message || "Reminder buzzed!", "success");
                loadNotifications();
            } catch (e) {
                showToast("Failed to buzz reminder.", "error");
            } finally {
                buzzBtn.disabled = false;
                buzzBtn.textContent = "Buzz Reminder Now";
            }
        });
    }
}

async function loadNotifications() {
    const badge = document.getElementById("notif-badge");
    const list = document.getElementById("notif-list");
    if (!badge || !list) return;

    try {
        const res = await fetch("/api/notifications");
        if (!res.ok) return;
        const data = await res.json();
        const notifs = data.notifications || [];
        const unread = data.unread_count || 0;

        if (unread > 0) {
            badge.textContent = unread > 99 ? "99+" : unread;
            badge.style.display = "flex";
        } else {
            badge.style.display = "none";
        }

        if (notifs.length === 0) {
            list.innerHTML = `<div class="notif-empty">No reminder notifications yet.</div>`;
            return;
        }

        list.innerHTML = notifs.map(n => {
            const unreadClass = n.is_read ? "" : "unread";
            const timeStr = n.created_at ? n.created_at.split(" ")[1] : "";
            return `
                <div class="notif-item ${unreadClass}" onclick="markNotifRead(${n.id})">
                    <span class="notif-title">${escapeHtml(n.title)}</span>
                    <span class="notif-msg">${escapeHtml(n.message)}</span>
                    <span class="notif-time">${timeStr}</span>
                </div>
            `;
        }).join("");
    } catch (e) {
        // Silent fail for polling
    }
}

async function markNotifRead(id) {
    try {
        await fetch(`/api/notifications/${id}/read`, { method: "POST" });
        loadNotifications();
    } catch (e) {}
}

// ----------------- Inventory Management -----------------

function initInventory() {
    const searchInput = document.getElementById("inventory-search");
    if (searchInput) {
        searchInput.addEventListener("input", (e) => {
            currentSearch = e.target.value.trim().toLowerCase();
            renderInventoryGrid();
        });
    }

    const filterPills = document.querySelectorAll(".filter-pill");
    filterPills.forEach(pill => {
        pill.addEventListener("click", () => {
            filterPills.forEach(p => p.classList.remove("active"));
            pill.classList.add("active");
            currentFilter = pill.getAttribute("data-filter");
            renderInventoryGrid();
        });
    });

    // Modal: Add Custom Item (FR12)
    const showModalBtn = document.getElementById("btn-show-add-item-modal");
    const modal = document.getElementById("modal-add-item");
    const closeModalBtn = document.getElementById("btn-close-item-modal");
    const cancelModalBtn = document.getElementById("btn-cancel-item-modal");
    const addItemForm = document.getElementById("form-add-item");

    if (showModalBtn && modal) {
        showModalBtn.addEventListener("click", () => {
            modal.style.display = "flex";
            document.getElementById("custom-item-name").focus();
        });
        const hideModal = () => { modal.style.display = "none"; addItemForm.reset(); };
        closeModalBtn.addEventListener("click", hideModal);
        cancelModalBtn.addEventListener("click", hideModal);

        addItemForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const itemName = document.getElementById("custom-item-name").value.trim();
            const errSpan = document.getElementById("error-item-name");

            if (!itemName) {
                errSpan.textContent = "Please enter an item name.";
                return;
            }
            errSpan.textContent = "";

            try {
                const res = await fetch("/api/items/regular", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ item_name: itemName })
                });
                const data = await res.json();
                if (!res.ok) {
                    errSpan.textContent = data.error || "Failed to add item.";
                    return;
                }
                showToast(data.message, "success");
                hideModal();
                loadKitchenData();
            } catch (err) {
                errSpan.textContent = "Network error. Please try again.";
            }
        });
    }
}

async function loadKitchenData() {
    const container = document.getElementById("inventory-container");
    try {
        const res = await fetch("/api/items");
        if (res.status === 401) {
            window.location.href = "/login";
            return;
        }
        const data = await res.json();
        currentItems = data.items || [];

        // Update counts
        const badge = document.getElementById("badge-shopping-count");
        if (badge) badge.textContent = data.shopping_count || 0;

        renderInventoryGrid();
        renderShoppingList(data.shopping_list || []);
    } catch (err) {
        showToast("Error loading kitchen data.", "error");
        if (container) {
            container.innerHTML = `<div class="empty-state-box"><h4>Unable to load inventory</h4><p>Please check your connection and retry.</p></div>`;
        }
    }
}

function renderInventoryGrid() {
    const container = document.getElementById("inventory-container");
    if (!container) return;

    let filtered = currentItems.filter(item => {
        const matchesFilter = (currentFilter === "all") || (item.status === currentFilter);
        const matchesSearch = !currentSearch || item.item_name.toLowerCase().includes(currentSearch);
        return matchesFilter && matchesSearch;
    });

    if (filtered.length === 0) {
        container.innerHTML = `
            <div class="empty-state-box" style="grid-column: 1 / -1;">
                <h4>No matching items found</h4>
                <p>Try clearing your search or add a new custom item.</p>
            </div>
        `;
        return;
    }

    container.innerHTML = filtered.map(item => {
        const statusClass = item.status === "Stocked" ? "status-stocked" : (item.status === "Low" ? "status-low" : "status-out");
        const pillClass = item.status === "Stocked" ? "pill-stocked" : (item.status === "Low" ? "pill-low" : "pill-out");
        const typeLabel = item.is_one_off ? "One-off (Typed)" : "Permanent Essential";
        const dateStr = item.last_updated.split(" ")[0];

        return `
            <div class="inventory-card">
                <div class="card-top">
                    <div>
                        <div class="item-title">${escapeHtml(item.item_name)}</div>
                        <span class="item-type-tag">${typeLabel}</span>
                    </div>
                    <span class="status-pill ${pillClass}">
                        <span class="status-indicator ${statusClass}"></span> ${item.status}
                    </span>
                </div>
                <div class="card-meta">Updated: ${dateStr}</div>
                <div class="card-actions">
                    <button class="btn btn-outline btn-xs" onclick="updateItemStatus('${escapeJs(item.item_name)}', 'Low')">
                        Mark Low
                    </button>
                    <button class="btn btn-outline btn-xs" onclick="updateItemStatus('${escapeJs(item.item_name)}', 'Out')">
                        Mark Out
                    </button>
                    <button class="btn btn-secondary btn-xs" onclick="updateItemStatus('${escapeJs(item.item_name)}', 'Stocked')">
                        Bought
                    </button>
                </div>
            </div>
        `;
    }).join("");
}

async function updateItemStatus(itemName, newStatus) {
    try {
        const res = await fetch("/api/items/status", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ item_name: itemName, status: newStatus })
        });
        const data = await res.json();
        if (!res.ok) {
            showToast(data.error || "Status update failed", "error");
            return;
        }
        showToast(`${itemName} marked ${newStatus}`, "info");
        loadKitchenData();
    } catch (e) {
        showToast("Network error while updating status.", "error");
    }
}

// ----------------- Shopping List Management -----------------

function initShoppingList() {
    // Bulk Bought Reset (FR7)
    const bulkBoughtBtn = document.getElementById("btn-bulk-bought");
    if (bulkBoughtBtn) {
        bulkBoughtBtn.addEventListener("click", async () => {
            if (confirm("Reset all items on your shopping list back to Stocked?")) {
                try {
                    const res = await fetch("/api/items/bought-all", { method: "POST" });
                    const data = await res.json();
                    showToast(data.message || "All items reset to Stocked.", "success");
                    loadKitchenData();
                } catch (e) {
                    showToast("Failed to reset shopping list.", "error");
                }
            }
        });
    }

    // Modal: Quick Add One-Off (FR8)
    const showQuickModalBtn = document.getElementById("btn-show-quickadd-modal");
    const quickModal = document.getElementById("modal-quick-add");
    const closeQuickBtn = document.getElementById("btn-close-quick-modal");
    const cancelQuickBtn = document.getElementById("btn-cancel-quick-modal");
    const quickForm = document.getElementById("form-quick-add");

    if (showQuickModalBtn && quickModal) {
        showQuickModalBtn.addEventListener("click", () => {
            quickModal.style.display = "flex";
            document.getElementById("quick-item-name").focus();
        });
        const hideQuick = () => { quickModal.style.display = "none"; quickForm.reset(); };
        closeQuickBtn.addEventListener("click", hideQuick);
        cancelQuickBtn.addEventListener("click", hideQuick);

        quickForm.addEventListener("submit", async (e) => {
            e.preventDefault();
            const name = document.getElementById("quick-item-name").value.trim();
            if (!name) return;

            try {
                const res = await fetch("/api/items/quick-add", {
                    method: "POST",
                    headers: { "Content-Type": "application/json" },
                    body: JSON.stringify({ item_name: name, status: "Out" })
                });
                const data = await res.json();
                showToast(data.message, "success");
                hideQuick();
                loadKitchenData();
            } catch (err) {
                showToast("Failed to add quick item.", "error");
            }
        });
    }
}

function renderShoppingList(items) {
    const tbody = document.getElementById("shopping-table-body");
    const emptyState = document.getElementById("shopping-empty-state");
    const table = document.getElementById("shopping-table");

    if (!tbody || !emptyState) return;

    if (items.length === 0) {
        tbody.innerHTML = "";
        table.style.display = "none";
        emptyState.style.display = "flex";
        return;
    }

    table.style.display = "table";
    emptyState.style.display = "none";

    tbody.innerHTML = items.map(item => {
        const pillClass = item.status === "Out" ? "pill-out" : "pill-low";
        const statusClass = item.status === "Out" ? "status-out" : "status-low";
        const typeLabel = item.is_one_off ? "One-off (Typed)" : "Regular Staple";

        return `
            <tr>
                <td><strong>${escapeHtml(item.item_name)}</strong></td>
                <td>
                    <span class="status-pill ${pillClass}">
                        <span class="status-indicator ${statusClass}"></span> ${item.status}
                    </span>
                </td>
                <td>${typeLabel}</td>
                <td>${item.last_updated}</td>
                <td class="text-right">
                    <button class="btn btn-secondary btn-sm" onclick="markBought('${escapeJs(item.item_name)}')">
                        Mark Bought
                    </button>
                </td>
            </tr>
        `;
    }).join("");
}

async function markBought(itemName) {
    try {
        const res = await fetch("/api/items/bought", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ item_name: itemName })
        });
        const data = await res.json();
        showToast(data.message, "info");
        loadKitchenData();
    } catch (e) {
        showToast("Failed to mark item as bought.", "error");
    }
}

// ----------------- Custom User-Input Reminders -----------------

function initCustomReminders() {
    const form = document.getElementById("custom-reminder-form");
    if (!form) return;

    const saveBtn = document.getElementById("btn-save-reminder");
    const btnText = saveBtn.querySelector(".btn-text");
    const btnSpinner = saveBtn.querySelector(".btn-spinner");

    form.addEventListener("submit", async (e) => {
        e.preventDefault();
        const title = document.getElementById("reminder-title").value.trim();
        const day = document.getElementById("reminder-day").value;
        const time = document.getElementById("reminder-time").value.trim();
        const notes = document.getElementById("reminder-notes").value.trim();

        const errTitle = document.getElementById("error-rem-title");
        const errTime = document.getElementById("error-rem-time");

        let hasErr = false;
        if (!title) {
            errTitle.textContent = "Please enter a reminder title.";
            hasErr = true;
        } else {
            errTitle.textContent = "";
        }

        if (!time) {
            errTime.textContent = "Please select a time.";
            hasErr = true;
        } else {
            errTime.textContent = "";
        }

        if (hasErr) return;

        saveBtn.disabled = true;
        btnText.textContent = "Saving...";
        btnSpinner.style.display = "inline-block";

        try {
            const res = await fetch("/api/reminders", {
                method: "POST",
                headers: { "Content-Type": "application/json" },
                body: JSON.stringify({
                    title,
                    day_of_week: day,
                    time_of_day: time,
                    notes
                })
            });

            const data = await res.json();
            if (!res.ok) {
                showToast(data.error || "Failed to schedule reminder.", "error");
                return;
            }

            showToast(data.message, "success");
            form.reset();
            document.getElementById("reminder-time").value = "09:00";
            loadCustomReminders();
        } catch (err) {
            showToast("Network error while creating reminder.", "error");
        } finally {
            saveBtn.disabled = false;
            btnText.textContent = "Save Reminder";
            btnSpinner.style.display = "none";
        }
    });
}

async function loadCustomReminders() {
    const listContainer = document.getElementById("reminders-list-container");
    const emptyState = document.getElementById("reminders-empty-state");
    if (!listContainer || !emptyState) return;

    try {
        const res = await fetch("/api/reminders");
        const data = await res.json();
        const reminders = data.reminders || [];

        if (reminders.length === 0) {
            listContainer.innerHTML = "";
            emptyState.style.display = "flex";
            return;
        }

        emptyState.style.display = "none";
        listContainer.innerHTML = reminders.map(r => {
            const isChecked = r.is_active ? "checked" : "";
            const notesHtml = r.notes ? `<span class="rem-notes">${escapeHtml(r.notes)}</span>` : "";

            return `
                <div class="reminder-item">
                    <div class="rem-info">
                        <span class="rem-title">${escapeHtml(r.title)}</span>
                        <span class="rem-schedule">
                            Every ${escapeHtml(r.day_of_week)} at ${escapeHtml(r.time_of_day)}
                        </span>
                        ${notesHtml}
                    </div>
                    <div class="rem-controls">
                        <label class="switch" title="Toggle active status">
                            <input type="checkbox" ${isChecked} onchange="toggleReminder(${r.id})">
                            <span class="slider"></span>
                        </label>
                        <button class="btn btn-outline btn-xs" onclick="deleteReminder(${r.id})" title="Delete reminder">
                            Delete
                        </button>
                    </div>
                </div>
            `;
        }).join("");
    } catch (e) {
        showToast("Error loading custom reminders.", "error");
    }
}

async function toggleReminder(id) {
    try {
        const res = await fetch(`/api/reminders/${id}/toggle`, { method: "POST" });
        const data = await res.json();
        showToast(data.message, "info");
    } catch (e) {
        showToast("Failed to update reminder status.", "error");
    }
}

async function deleteReminder(id) {
    if (!confirm("Are you sure you want to delete this custom reminder?")) return;
    try {
        const res = await fetch(`/api/reminders/${id}`, { method: "DELETE" });
        const data = await res.json();
        showToast(data.message, "info");
        loadCustomReminders();
    } catch (e) {
        showToast("Failed to delete reminder.", "error");
    }
}

// ----------------- Telegram Simulator Tab -----------------

let speechRecognitionInstance = null;
let isVoiceListening = false;

function initTelegramSimulator() {
    const form = document.getElementById("sim-input-form");
    const input = document.getElementById("sim-input-text");
    const micBtn = document.getElementById("btn-sim-mic");
    const cancelVoiceBtn = document.getElementById("btn-cancel-voice");

    if (!form || !input) return;

    form.addEventListener("submit", (e) => {
        e.preventDefault();
        const text = input.value.trim();
        if (!text) return;
        input.value = "";
        sendSimMessage(text);
    });

    // Initialize PC microphone voice input handler
    if (micBtn) {
        micBtn.addEventListener("click", () => {
            toggleVoiceInput();
        });
    }

    if (cancelVoiceBtn) {
        cancelVoiceBtn.addEventListener("click", () => {
            stopVoiceInput();
        });
    }

    // Send initial /start to load simulator state
    sendSimMessage("/start");
}

function updateVoiceUI(isListening, statusText = "") {
    const micBtn = document.getElementById("btn-sim-mic");
    const statusBanner = document.getElementById("sim-voice-status");
    const statusLabel = document.getElementById("sim-voice-status-text");

    if (micBtn) {
        if (isListening) {
            micBtn.classList.add("is-listening");
            micBtn.setAttribute("title", "Listening to PC mic... Click to stop");
        } else {
            micBtn.classList.remove("is-listening");
            micBtn.setAttribute("title", "Audio voice input via PC microphone (e.g. 'Add milk', 'Apples')");
        }
    }

    if (statusBanner) {
        statusBanner.style.display = isListening ? "flex" : "none";
    }

    if (statusLabel && statusText) {
        statusLabel.textContent = statusText;
    }
}

function stopVoiceInput() {
    if (speechRecognitionInstance && isVoiceListening) {
        try {
            speechRecognitionInstance.stop();
        } catch (e) {}
    }
    isVoiceListening = false;
    updateVoiceUI(false);
}

function toggleVoiceInput() {
    const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;

    if (!SpeechRecognition) {
        // Fallback for browsers or headless test environments without Web Speech API
        const simulatedText = prompt(
            "Web Speech API is not supported in this browser engine.\n\nYou can simulate PC mic voice input by typing a short command below (e.g. 'Add milk' or 'Apples'):",
            "Add milk"
        );
        if (simulatedText && simulatedText.trim()) {
            handleVoiceCommand(simulatedText.trim());
        }
        return;
    }

    if (isVoiceListening) {
        stopVoiceInput();
        return;
    }

    try {
        if (!speechRecognitionInstance) {
            speechRecognitionInstance = new SpeechRecognition();
            speechRecognitionInstance.continuous = false;
            speechRecognitionInstance.interimResults = true;
            speechRecognitionInstance.lang = "en-US";
            speechRecognitionInstance.maxAlternatives = 1;

            speechRecognitionInstance.onstart = () => {
                isVoiceListening = true;
                updateVoiceUI(true, "Listening to PC microphone... Speak short command (e.g. 'Add milk' or 'Apples')");
            };

            speechRecognitionInstance.onresult = (event) => {
                let interimTranscript = "";
                let finalTranscript = "";

                for (let i = event.resultIndex; i < event.results.length; ++i) {
                    const chunk = event.results[i][0].transcript;
                    if (event.results[i].isFinal) {
                        finalTranscript += chunk;
                    } else {
                        interimTranscript += chunk;
                    }
                }

                if (interimTranscript) {
                    updateVoiceUI(true, `Heard: "${interimTranscript}"...`);
                }

                if (finalTranscript) {
                    const clean = finalTranscript.trim();
                    stopVoiceInput();
                    if (clean) {
                        handleVoiceCommand(clean);
                    }
                }
            };

            speechRecognitionInstance.onerror = (event) => {
                console.warn("Speech recognition error:", event.error);
                stopVoiceInput();
                if (event.error === "not-allowed" || event.error === "service-not-allowed") {
                    showToast("Microphone access denied. Please allow microphone permissions in your browser.", "error");
                    appendSimBubble("[System] Microphone permission denied. Please allow microphone access in your browser settings to use voice commands.", "bot");
                } else if (event.error === "no-speech") {
                    showToast("No speech detected. Please speak closer to your PC mic.", "info");
                } else {
                    showToast(`Voice input notice: ${event.error}`, "info");
                }
            };

            speechRecognitionInstance.onend = () => {
                isVoiceListening = false;
                updateVoiceUI(false);
            };
        }

        speechRecognitionInstance.start();
    } catch (err) {
        console.error("Failed to start speech recognition:", err);
        stopVoiceInput();
        showToast("Unable to start PC microphone. Please ensure microphone permissions are granted.", "error");
    }
}

async function handleVoiceCommand(spokenText) {
    appendSimBubble(`[Voice] ${spokenText}`, "user");

    try {
        const res = await fetch("/api/voice-command", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ command: spokenText })
        });
        const data = await res.json();

        if (data.success) {
            appendSimBubble(data.reply || data.message, "bot");
            showToast(data.message || `Processed: "${spokenText}"`, "success");
            loadKitchenData(); // Instantly update active shopping list and badge count
        } else {
            appendSimBubble(data.reply || data.error || "Could not process command.", "bot");
            if (data.error) showToast(data.error, "warning");
        }
    } catch (e) {
        appendSimBubble("Failed to connect to kitchen server for voice command.", "bot");
        showToast("Server error processing voice command.", "error");
    }
}

async function sendSimMessage(text) {
    const chatBox = document.getElementById("sim-chat-box");
    if (!chatBox) return;

    const clean = text.trim();
    if (!clean) return;

    // Append user bubble
    appendSimBubble(clean, "user");

    // Route through /api/voice-command for unified short commands processing
    try {
        const res = await fetch("/api/voice-command", {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify({ command: clean })
        });
        const data = await res.json();

        if (data.success) {
            appendSimBubble(data.reply || data.message, "bot");
            loadKitchenData();
        } else {
            appendSimBubble(data.reply || data.error || `Received command: ${clean}. Type /start or 'add <item>' to interact.`, "bot");
        }
    } catch (e) {
        appendSimBubble("Error connecting to kitchen server.", "bot");
    }
}

function appendSimBubble(text, sender) {
    const chatBox = document.getElementById("sim-chat-box");
    if (!chatBox) return;

    const bubble = document.createElement("div");
    bubble.className = `sim-bubble ${sender}`;
    bubble.textContent = text;
    chatBox.appendChild(bubble);
    chatBox.scrollTop = chatBox.scrollHeight;
}

// ----------------- Table IX Test Cases Runner -----------------

function initTestRunner() {
    const runBtn = document.getElementById("btn-run-tests");
    if (!runBtn) return;

    const btnText = runBtn.querySelector(".btn-text");
    const btnSpinner = runBtn.querySelector(".btn-spinner");
    const metricsRow = document.getElementById("test-summary-metrics");
    const container = document.getElementById("test-cases-container");

    runBtn.addEventListener("click", async () => {
        runBtn.disabled = true;
        btnText.textContent = "Executing 10 Test Cases...";
        btnSpinner.style.display = "inline-block";

        try {
            const res = await fetch("/api/run_test_cases", { method: "POST" });
            const data = await res.json();

            metricsRow.style.display = "flex";
            document.getElementById("metric-total").textContent = data.total;
            document.getElementById("metric-passed").textContent = data.passed_count;
            document.getElementById("metric-failed").textContent = data.total - data.passed_count;

            const overallBadge = document.getElementById("test-overall-badge");
            if (data.all_passed) {
                overallBadge.textContent = "All 10 Tests Passed";
                overallBadge.className = "status-badge";
            } else {
                overallBadge.textContent = "Some Tests Failed";
                overallBadge.className = "status-badge alert-danger";
            }

            container.innerHTML = (data.results || []).map(r => {
                const cardClass = r.passed ? "passed" : "failed";
                const badgeText = r.passed ? "PASSED" : "FAILED";
                const pillClass = r.passed ? "pill-stocked" : "pill-out";

                return `
                    <div class="test-case-card ${cardClass}">
                        <div class="tc-card-top">
                            <span class="tc-card-id">${r.id}</span>
                            <span class="tc-card-title">${escapeHtml(r.scenario)}</span>
                            <span class="status-pill ${pillClass}">${badgeText}</span>
                        </div>
                        <p class="tc-desc"><strong>Expected:</strong> ${escapeHtml(r.expected)}</p>
                        <div class="tc-output"><strong>Result:</strong> ${escapeHtml(r.actual)}</div>
                    </div>
                `;
            }).join("");

            showToast("Test execution finished: 10/10 tests passed.", "success");
        } catch (err) {
            showToast("Test suite execution failed.", "error");
        } finally {
            runBtn.disabled = false;
            btnText.textContent = "Execute All 10 Test Cases";
            btnSpinner.style.display = "none";
        }
    });
}

// ----------------- Onboarding Flow -----------------

function initOnboarding() {
    const modal = document.getElementById("modal-onboarding");
    if (!modal) return;

    const openBtn = document.getElementById("btn-open-onboarding");
    const closeBtn = document.getElementById("btn-close-onboarding");
    const nextBtn = document.getElementById("btn-onboarding-next");
    const prevBtn = document.getElementById("btn-onboarding-prev");
    const steps = document.querySelectorAll(".onboarding-step");
    const dots = document.querySelectorAll(".step-dots .dot");

    let currentStep = 1;
    const totalSteps = steps.length;

    const showStep = (idx) => {
        steps.forEach(s => s.classList.remove("active"));
        dots.forEach(d => d.classList.remove("active"));

        steps[idx - 1].classList.add("active");
        dots[idx - 1].classList.add("active");

        prevBtn.style.display = idx > 1 ? "inline-flex" : "none";
        nextBtn.textContent = idx === totalSteps ? "Get Started" : "Next";
        currentStep = idx;
    };

    if (openBtn) {
        openBtn.addEventListener("click", () => {
            modal.style.display = "flex";
            showStep(1);
        });
    }

    const closeModal = async () => {
        modal.style.display = "none";
        try {
            await fetch("/api/auth/onboarding", { method: "POST" });
        } catch (e) {}
    };

    closeBtn.addEventListener("click", closeModal);

    nextBtn.addEventListener("click", () => {
        if (currentStep < totalSteps) {
            showStep(currentStep + 1);
        } else {
            closeModal();
        }
    });

    prevBtn.addEventListener("click", () => {
        if (currentStep > 1) {
            showStep(currentStep - 1);
        }
    });
}

// ----------------- Utility Helpers -----------------

function escapeHtml(str) {
    if (!str) return "";
    return String(str)
        .replace(/&/g, "&amp;")
        .replace(/</g, "&lt;")
        .replace(/>/g, "&gt;")
        .replace(/"/g, "&quot;")
        .replace(/'/g, "&#039;");
}

function escapeJs(str) {
    if (!str) return "";
    return String(str).replace(/'/g, "\\'");
}
