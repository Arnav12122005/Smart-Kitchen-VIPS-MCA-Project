"""
Rate limiting utility to prevent brute force attacks and API abuse.
Uses in-memory sliding window algorithm.
"""

import time
from functools import wraps
from typing import Dict, List, Tuple
from flask import request, jsonify

class RateLimiter:
    def __init__(self):
        # key -> list of float timestamps
        self.requests: Dict[str, List[float]] = {}

    def is_allowed(self, key: str, max_requests: int, window_seconds: int) -> Tuple[bool, int]:
        """
        Checks if the request is permitted within the sliding window.
        Returns (allowed: bool, retry_after_seconds: int).
        """
        now = time.time()
        window_start = now - window_seconds

        timestamps = self.requests.get(key, [])
        # Filter timestamps within current window
        valid_timestamps = [t for t in timestamps if t > window_start]

        if len(valid_timestamps) >= max_requests:
            oldest_in_window = valid_timestamps[0]
            retry_after = int(window_seconds - (now - oldest_in_window)) + 1
            self.requests[key] = valid_timestamps
            return False, max(1, retry_after)

        valid_timestamps.append(now)
        self.requests[key] = valid_timestamps
        return True, 0

    def cleanup(self, max_idle_seconds: int = 3600):
        """Cleans up keys older than max_idle_seconds."""
        now = time.time()
        expired_keys = [
            k for k, v in self.requests.items()
            if not v or (now - v[-1]) > max_idle_seconds
        ]
        for k in expired_keys:
            del self.requests[k]

limiter = RateLimiter()

def rate_limit(max_requests: int = 60, window_seconds: int = 60, key_prefix: str = ""):
    """
    Flask route decorator to enforce rate limits per client IP.
    Bypassed during automated testing (app.config['TESTING']).
    """
    def decorator(f):
        @wraps(f)
        def wrapper(*args, **kwargs):
            from flask import current_app
            if current_app and current_app.config.get("TESTING"):
                return f(*args, **kwargs)

            client_ip = request.headers.get("X-Forwarded-For", request.remote_addr or "unknown")
            key = f"{key_prefix}:{client_ip}"
            allowed, retry_after = limiter.is_allowed(key, max_requests, window_seconds)
            if not allowed:
                return jsonify({
                    "error": "Rate limit exceeded. Too many requests.",
                    "retry_after_seconds": retry_after,
                    "message": f"Please wait {retry_after} second(s) before trying again."
                }), 429
            return f(*args, **kwargs)
        return wrapper
    return decorator

