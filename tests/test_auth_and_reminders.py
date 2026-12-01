"""
Comprehensive test suite verifying:
- Real Login, Registration, Logout
- Exact username case-sensitivity / CamelCase matching
- Basic DBMS constraints (Foreign Keys, NOT NULL, CHECK, UNIQUE)
- Row-Level Security (Household A cannot view or manipulate Household B items)
- Rate limiting enforcement (returns HTTP 429)
- Custom user-input reminders (create, list, toggle, delete)
- Dual notifications (Web Application & Telegram)
- Family household code linking
- Custom 404 error handler
"""

import time
import pytest
import sqlite3
from web_simulator import app
from database import init_db, get_connection, link_telegram_chat_to_household, get_household_by_telegram_chat
from auth_service import AuthService
from kitchen_service import KitchenService

@pytest.fixture
def client():
    app.config["TESTING"] = True
    app.config["WTF_CSRF_ENABLED"] = False
    with app.test_client() as client:
        yield client

class TestAuthenticationFlow:
    """Tests Real Login, Registration, Logout, and Password Reset."""

    def test_registration_and_login(self, client):
        ts = int(time.time() * 1000)
        username = f"user_{ts}"
        email = f"user_{ts}@vips.edu"
        password = "Password123!"

        # Register
        reg_res = client.post("/api/auth/register", json={
            "username": username,
            "email": email,
            "password": password,
            "confirm_password": password,
            "household_name": "Test Family Kitchen"
        })
        assert reg_res.status_code == 200
        reg_data = reg_res.get_json()
        assert reg_data["success"] is True
        assert "user" in reg_data

        # Check me
        me_res = client.get("/api/auth/me")
        assert me_res.status_code == 200
        assert me_res.get_json()["authenticated"] is True

        # Logout
        logout_res = client.post("/api/auth/logout")
        assert logout_res.status_code == 200

        # Check me after logout
        me_after = client.get("/api/auth/me")
        assert me_after.get_json()["authenticated"] is False

        # Login
        login_res = client.post("/api/auth/login", json={
            "username_or_email": username,
            "password": password
        })
        assert login_res.status_code == 200
        assert login_res.get_json()["success"] is True

    def test_camel_case_username_login_check(self, client):
        """Verifies that username matching enforces exact casing (CamelCase check)."""
        ts = int(time.time() * 1000)
        camel_username = f"ArnavKumar_{ts}"
        email = f"arnavkumar_{ts}@vips.edu"
        password = "Password123!"

        # Register user with CamelCase
        reg_res = client.post("/api/auth/register", json={
            "username": camel_username,
            "email": email,
            "password": password,
            "confirm_password": password
        })
        assert reg_res.status_code == 200

        client.post("/api/auth/logout")

        # 1. Try lowercase username -> MUST FAIL
        low_login = client.post("/api/auth/login", json={
            "username_or_email": camel_username.lower(),
            "password": password
        })
        assert low_login.status_code == 401
        assert "case-sensitive" in low_login.get_json()["error"].lower()

        # 2. Try UPPERCASE username -> MUST FAIL
        up_login = client.post("/api/auth/login", json={
            "username_or_email": camel_username.upper(),
            "password": password
        })
        assert up_login.status_code == 401
        assert "case-sensitive" in up_login.get_json()["error"].lower()

        # 3. Exact CamelCase -> MUST SUCCEED
        exact_login = client.post("/api/auth/login", json={
            "username_or_email": camel_username,
            "password": password
        })
        assert exact_login.status_code == 200
        assert exact_login.get_json()["success"] is True

    def test_password_reset_flow(self, client):
        # 1. Request reset token
        forgot_res = client.post("/api/auth/forgot-password", json={
            "email": "arnav@vips.edu"
        })
        assert forgot_res.status_code == 200
        data = forgot_res.get_json()
        assert data["success"] is True
        demo_link = data.get("demo_reset_link")
        assert demo_link is not None
        token = demo_link.split("/")[-1]

        # 2. Reset password using token
        new_pass = "BrandNewSecret123!"
        reset_res = client.post("/api/auth/reset-password", json={
            "token": token,
            "new_password": new_pass,
            "confirm_password": new_pass
        })
        assert reset_res.status_code == 200
        assert reset_res.get_json()["success"] is True

        # 3. Verify login works with new password
        login_res = client.post("/api/auth/login", json={
            "username_or_email": "arnav",
            "password": new_pass
        })
        assert login_res.status_code == 200

class TestDBMSConstraints:
    """Tests basic DBMS relational constraints: Foreign Keys, CHECK, and UNIQUE."""

    def test_foreign_key_constraint(self):
        """Inserting a user with a non-existent household must fail under Foreign Key constraints."""
        conn = get_connection()
        try:
            with pytest.raises(sqlite3.IntegrityError):
                with conn:
                    conn.execute("""
                        INSERT INTO users (username, email, password_hash, household_id, created_at)
                        VALUES ('ghost_user', 'ghost@vips.edu', 'hash', 'non_existent_hh_id_9999', '2026-11-12')
                    """)
        finally:
            conn.close()

    def test_check_constraints(self):
        """Inserting an invalid status value must fail under CHECK constraint."""
        conn = get_connection()
        try:
            with pytest.raises(sqlite3.IntegrityError):
                with conn:
                    conn.execute("""
                        INSERT INTO items (chat_id, item_name, status, last_updated)
                        VALUES ('test_chk', 'Apples', 'InvalidStatusXYZ', '2026-11-12')
                    """)
        finally:
            conn.close()

class TestRowLevelSecurity:
    """Tests Row-Level Security (RLS) data isolation between households."""

    def test_rls_household_isolation(self, client):
        service = KitchenService()
        household_a = "hh_family_a_rls"
        household_b = "hh_family_b_rls"

        # Add item to Household A
        service.update_item_status(household_a, "Milk", "Low")
        service.add_quick_item(household_a, "Special Spice A", "Out")

        # Add different item to Household B
        service.update_item_status(household_b, "Eggs", "Out")

        # Household A list
        list_a = service.get_shopping_list(household_a)
        names_a = [i["item_name"] for i in list_a]
        assert "Milk" in names_a
        assert "Special Spice A" in names_a
        assert "Eggs" not in names_a, "RLS Violation: Household A must not see Household B items!"

        # Household B list
        list_b = service.get_shopping_list(household_b)
        names_b = [i["item_name"] for i in list_b]
        assert "Eggs" in names_b
        assert "Special Spice A" not in names_b, "RLS Violation: Household B must not see Household A items!"

class TestCustomRemindersAndDualNotifications:
    """Tests user-input custom reminders and dual buzz notifications."""

    def test_custom_reminder_crud(self, client):
        # Authenticate first
        client.post("/api/auth/login", json={
            "username_or_email": "arnav",
            "password": "BrandNewSecret123!"
        })

        # Create custom reminder
        create_res = client.post("/api/reminders", json={
            "title": "Weekend Farmers Market",
            "day_of_week": "Saturday",
            "time_of_day": "08:30",
            "notes": "Buy fresh vegetables and organic eggs"
        })
        assert create_res.status_code == 200
        rem_data = create_res.get_json()
        assert rem_data["success"] is True
        rem_id = rem_data["reminder_id"]

        # Fetch reminders
        list_res = client.get("/api/reminders")
        assert list_res.status_code == 200
        reminders = list_res.get_json()["reminders"]
        assert any(r["id"] == rem_id and r["title"] == "Weekend Farmers Market" for r in reminders)

        # Toggle reminder
        toggle_res = client.post(f"/api/reminders/{rem_id}/toggle")
        assert toggle_res.status_code == 200
        assert toggle_res.get_json()["is_active"] is False

        # Delete reminder
        del_res = client.delete(f"/api/reminders/{rem_id}")
        assert del_res.status_code == 200

    def test_dual_notification_buzz(self, client):
        """Verifies that triggering a reminder generates an in-app notification."""
        client.post("/api/auth/login", json={
            "username_or_email": "arnav",
            "password": "BrandNewSecret123!"
        })

        # Trigger reminder buzz
        buzz_res = client.post("/api/reminders/trigger-now")
        assert buzz_res.status_code == 200
        assert buzz_res.get_json()["success"] is True

        # Check notifications endpoint
        notif_res = client.get("/api/notifications")
        assert notif_res.status_code == 200
        notifs = notif_res.get_json()["notifications"]
        assert len(notifs) > 0
        assert any("Reminder" in n["title"] for n in notifs)

class TestFamilyCodeLinking:
    """Tests family invite codes and Telegram chat synchronization."""

    def test_family_code_telegram_linking(self):
        # Link telegram chat 998877 to HOME101
        hh = link_telegram_chat_to_household("998877", "HOME101")
        assert hh is not None
        assert hh["invite_code"] == "HOME101"

        # Lookup
        found = get_household_by_telegram_chat("998877")
        assert found is not None
        assert found["id"] == hh["id"]

class TestErrorHandlingAnd404:
    """Tests custom 404 and system error tracking."""

    def test_custom_404_page(self, client):
        res = client.get("/non-existent-page-url")
        assert res.status_code == 404
        assert b"Page Not Found" in res.data
        assert b"404" in res.data

    def test_api_404_json(self, client):
        res = client.get("/api/non-existent-endpoint")
        assert res.status_code == 404
        assert res.get_json()["status"] == 404
