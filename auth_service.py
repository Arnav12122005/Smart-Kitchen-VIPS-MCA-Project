"""
Authentication & Row-Level Security Service.
Handles registration, secure password hashing (PBKDF2-SHA256), login,
session token generation, and password reset flows.
"""

import re
import secrets
from datetime import datetime, timedelta
from typing import Optional, Dict, Any, Tuple
from passlib.hash import pbkdf2_sha256
from database import get_connection, init_db
import config

EMAIL_REGEX = r"^[\w\.\+\-]+@[\w\.\-]+\.[a-zA-Z]{2,}$"
USERNAME_REGEX = r"^[a-zA-Z0-9_\-]{3,30}$"

class AuthService:
    def __init__(self, db_path: Optional[str] = None):
        self.db_path = db_path or config.DATABASE_PATH
        init_db(self.db_path)

    def validate_registration(self, username: str, email: str, password: str,
                              confirm_password: Optional[str] = None) -> Tuple[bool, str]:
        """Validates user inputs for registration."""
        username = (username or "").strip()
        email = (email or "").strip().lower()
        password = password or ""

        if not re.match(USERNAME_REGEX, username):
            return False, "Username must be 3-30 characters containing only letters, numbers, hyphens, or underscores."

        if not re.match(EMAIL_REGEX, email):
            return False, "Please enter a valid email address."

        if len(password) < 8:
            return False, "Password must be at least 8 characters long."

        if confirm_password is not None and password != confirm_password:
            return False, "Passwords do not match."

        return True, ""

    def register_user(self, username: str, email: str, password: str,
                      household_name: Optional[str] = None,
                      invite_code: Optional[str] = None) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Registers a new user and either creates a new household or attaches to existing via invite_code.
        Enforces Row-Level Security (RLS) isolation.
        """
        valid, err = self.validate_registration(username, email, password)
        if not valid:
            return False, err, None

        clean_username = username.strip()
        clean_email = email.strip().lower()
        password_hash = pbkdf2_sha256.hash(password)
        now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                
                # Check for existing username or email
                cur.execute("SELECT id FROM users WHERE username = ? COLLATE NOCASE", (clean_username,))
                if cur.fetchone():
                    return False, f"Username '{clean_username}' is already taken.", None

                cur.execute("SELECT id FROM users WHERE email = ? COLLATE NOCASE", (clean_email,))
                if cur.fetchone():
                    return False, f"Email '{clean_email}' is already registered.", None

                # Determine Household (Row-Level Security boundary)
                target_household_id = None
                role = "owner"

                if invite_code and invite_code.strip():
                    clean_code = invite_code.strip().upper()
                    cur.execute("SELECT id FROM households WHERE invite_code = ?", (clean_code,))
                    hh_row = cur.fetchone()
                    if not hh_row:
                        return False, f"Invalid family invite code: '{clean_code}'.", None
                    target_household_id = hh_row["id"]
                    role = "member"
                else:
                    # Create new isolated household
                    target_household_id = f"hh_{secrets.token_hex(6)}"
                    new_invite_code = secrets.token_hex(4).upper()
                    display_hh_name = (household_name or f"{clean_username}'s Kitchen").strip()
                    cur.execute("""
                        INSERT INTO households (id, name, invite_code, created_at)
                        VALUES (?, ?, ?, ?)
                    """, (target_household_id, display_hh_name, new_invite_code, now))

                # Insert user
                cur.execute("""
                    INSERT INTO users (username, email, password_hash, household_id, role, created_at)
                    VALUES (?, ?, ?, ?, ?, ?)
                """, (clean_username, clean_email, password_hash, target_household_id, role, now))
                user_id = cur.lastrowid

                user_data = {
                    "id": user_id,
                    "username": clean_username,
                    "email": clean_email,
                    "household_id": target_household_id,
                    "role": role,
                    "onboarding_completed": 0
                }
                return True, "Account registered successfully.", user_data
        finally:
            conn.close()

    def authenticate(self, username_or_email: str, password: str) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
        """
        Authenticates user with username or email against hashed password.
        Enforces exact case-sensitivity for usernames (e.g. CamelCase).
        """
        ident = (username_or_email or "").strip()
        if not ident or not password:
            return False, "Please enter both username/email and password.", None

        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            # If input contains '@', match email (case-insensitive)
            # If input is a username, query matching candidate
            cur.execute("""
                SELECT u.id, u.username, u.email, u.password_hash, u.household_id, u.role,
                       u.onboarding_completed, h.name as household_name, h.invite_code
                FROM users u
                JOIN households h ON u.household_id = h.id
                WHERE u.username = ? COLLATE NOCASE OR u.email = ? COLLATE NOCASE
            """, (ident, ident.lower()))
            row = cur.fetchone()

            if not row:
                return False, "Invalid credentials. Please check your username and password.", None

            # Case-sensitivity check for username (exact casing required)
            if "@" not in ident:
                if row["username"] != ident:
                    return False, f"Username is case-sensitive. Expected exact casing for '{row['username']}'.", None

            if not pbkdf2_sha256.verify(password, row["password_hash"]):
                return False, "Invalid credentials. Please check your username and password.", None

            user_data = {
                "id": row["id"],
                "username": row["username"],
                "email": row["email"],
                "household_id": row["household_id"],
                "household_name": row["household_name"],
                "invite_code": row["invite_code"],
                "role": row["role"],
                "onboarding_completed": bool(row["onboarding_completed"])
            }
            return True, "Authentication successful.", user_data
        finally:
            conn.close()

    def get_user_by_id(self, user_id: int) -> Optional[Dict[str, Any]]:
        """Retrieves user profile and household metadata."""
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT u.id, u.username, u.email, u.household_id, u.role,
                       u.onboarding_completed, h.name as household_name, h.invite_code
                FROM users u
                JOIN households h ON u.household_id = h.id
                WHERE u.id = ?
            """, (user_id,))
            row = cur.fetchone()
            return dict(row) if row else None
        finally:
            conn.close()

    def set_onboarding_completed(self, user_id: int):
        """Marks onboarding wizard as completed for a user."""
        conn = get_connection(self.db_path)
        try:
            with conn:
                conn.execute("UPDATE users SET onboarding_completed = 1 WHERE id = ?", (user_id,))
        finally:
            conn.close()

    def create_password_reset_token(self, email: str) -> Tuple[bool, str, Optional[str]]:
        """Generates a secure password reset token valid for 1 hour."""
        clean_email = (email or "").strip().lower()
        if not re.match(EMAIL_REGEX, clean_email):
            return False, "Please enter a valid email address.", None

        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("SELECT id FROM users WHERE email = ? COLLATE NOCASE", (clean_email,))
                user_row = cur.fetchone()
                if not user_row:
                    # Generic response to prevent user enumeration
                    return True, "If an account exists with this email, a reset link has been generated.", None

                user_id = user_row["id"]
                token = secrets.token_urlsafe(32)
                now = datetime.now()
                expires_at = (now + timedelta(hours=1)).strftime("%Y-%m-%d %H:%M:%S")
                created_at = now.strftime("%Y-%m-%d %H:%M:%S")

                cur.execute("""
                    INSERT INTO password_resets (user_id, token, expires_at, used, created_at)
                    VALUES (?, ?, ?, 0, ?)
                """, (user_id, token, expires_at, created_at))

                return True, "Password reset token generated successfully.", token
        finally:
            conn.close()

    def verify_reset_token(self, token: str) -> Tuple[bool, str, Optional[int]]:
        """Verifies if a reset token is valid and unexpired."""
        clean_token = (token or "").strip()
        if not clean_token:
            return False, "Token is required.", None

        conn = get_connection(self.db_path)
        now_str = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        try:
            cur = conn.cursor()
            cur.execute("""
                SELECT user_id, expires_at, used FROM password_resets
                WHERE token = ?
            """, (clean_token,))
            row = cur.fetchone()

            if not row:
                return False, "Invalid or non-existent reset token.", None
            if row["used"] == 1:
                return False, "This reset token has already been used.", None
            if row["expires_at"] < now_str:
                return False, "This reset token has expired. Please request a new one.", None

            return True, "Token is valid.", row["user_id"]
        finally:
            conn.close()

    def reset_password(self, token: str, new_password: str, confirm_password: Optional[str] = None) -> Tuple[bool, str]:
        """Resets the password using a valid token."""
        if len(new_password or "") < 8:
            return False, "New password must be at least 8 characters long."
        if confirm_password is not None and new_password != confirm_password:
            return False, "Passwords do not match."

        valid, err, user_id = self.verify_reset_token(token)
        if not valid or not user_id:
            return False, err

        new_hash = pbkdf2_sha256.hash(new_password)
        conn = get_connection(self.db_path)
        try:
            with conn:
                cur = conn.cursor()
                cur.execute("UPDATE users SET password_hash = ? WHERE id = ?", (new_hash, user_id))
                cur.execute("UPDATE password_resets SET used = 1 WHERE token = ?", (token.strip(),))
                return True, "Password has been successfully updated. You can now log in."
        finally:
            conn.close()

    def ensure_demo_user(self) -> Dict[str, Any]:
        """Seeds default 'arnav' student user for minor project demonstration if not already present."""
        conn = get_connection(self.db_path)
        try:
            cur = conn.cursor()
            cur.execute("SELECT id, username FROM users WHERE username = 'arnav'")
            row = cur.fetchone()
            if not row:
                ok, msg, user = self.register_user(
                    username="arnav",
                    email="arnav@vips.edu",
                    password="Password123!",
                    household_name="Home Kitchen"
                )
                return user or {}
            return self.get_user_by_id(row["id"]) or {}
        finally:
            conn.close()

