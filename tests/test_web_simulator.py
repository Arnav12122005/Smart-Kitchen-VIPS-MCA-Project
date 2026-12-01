"""
Test suite for Web Application endpoints and UI routes.
Verifies authentication redirects, login route, privacy/terms routes, and API responses.
"""

import pytest
from web_simulator import app

@pytest.fixture
def client():
    app.config["TESTING"] = True
    with app.test_client() as client:
        yield client

def test_unauthenticated_index_redirects_to_login(client):
    """Unauthenticated users visiting '/' must be redirected to '/login'."""
    res = client.get("/")
    assert res.status_code == 302
    assert "/login" in res.headers["Location"]

def test_login_and_legal_pages(client):
    """Verifies login, privacy policy, and terms pages render successfully."""
    login_res = client.get("/login")
    assert login_res.status_code == 200
    assert b"Sign In" in login_res.data

    privacy_res = client.get("/privacy")
    assert privacy_res.status_code == 200
    assert b"Privacy Policy" in privacy_res.data

    terms_res = client.get("/terms")
    assert terms_res.status_code == 200
    assert b"Terms of Service" in terms_res.data

def test_authenticated_dashboard_and_api(client):
    """Authenticates demo student user and verifies access to dashboard and items API."""
    # Login as demo user
    login_res = client.post("/api/auth/login", json={
        "username_or_email": "arnav",
        "password": "Password123!"
    })
    # If password was changed in another test, fallback authenticate
    if login_res.status_code != 200:
        login_res = client.post("/api/auth/login", json={
            "username_or_email": "arnav",
            "password": "BrandNewSecret123!"
        })
    assert login_res.status_code == 200

    # Dashboard now renders 200
    dash_res = client.get("/")
    assert dash_res.status_code == 200
    assert b"Smart Kitchen" in dash_res.data
    assert b"Row-Level Security Active" in dash_res.data

    # Items API (Row-Level Security)
    items_res = client.get("/api/items")
    assert items_res.status_code == 200
    items_data = items_res.get_json()
    assert "items" in items_data
    assert "household_id" in items_data

def test_api_run_test_cases_endpoint(client):
    """Verifies that the automated test case runner endpoint executes cleanly."""
    res = client.post("/api/run_test_cases")
    assert res.status_code == 200
    data = res.get_json()
    assert data["all_passed"] is True
    assert data["total"] == 10
    assert data["passed_count"] == 10

def test_api_voice_command_endpoints(client):
    """Verifies PC audio voice command API endpoint functionality and validation."""
    # Login as demo user
    login_res = client.post("/api/auth/login", json={
        "username_or_email": "arnav",
        "password": "Password123!"
    })
    if login_res.status_code != 200:
        client.post("/api/auth/login", json={
            "username_or_email": "arnav",
            "password": "BrandNewSecret123!"
        })

    # 1. Missing command gives 400
    res_empty = client.post("/api/voice-command", json={"command": ""})
    assert res_empty.status_code == 400

    # 2. Valid voice command to add item
    res_add = client.post("/api/voice-command", json={"command": "add olive oil"})
    assert res_add.status_code == 200
    data_add = res_add.get_json()
    assert data_add["success"] is True
    assert data_add["action"] == "add"
    assert "olive oil" in data_add["reply"].lower()

    # 3. Short direct voice input (e.g. "Milk")
    res_milk = client.post("/api/voice-command", json={"command": "Milk"})
    assert res_milk.status_code == 200
    data_milk = res_milk.get_json()
    assert data_milk["success"] is True

    # 4. Voice list cart
    res_list = client.post("/api/voice-command", json={"command": "cart"})
    assert res_list.status_code == 200
    assert res_list.get_json()["action"] == "list"

    # 5. Voice mark bought
    res_bought = client.post("/api/voice-command", json={"command": "bought milk"})
    assert res_bought.status_code == 200
    assert res_bought.get_json()["action"] == "bought"

    # 6. Voice clear cart
    res_clear = client.post("/api/voice-command", json={"command": "bought all"})
    assert res_clear.status_code == 200
    assert res_clear.get_json()["action"] == "bought_all"
