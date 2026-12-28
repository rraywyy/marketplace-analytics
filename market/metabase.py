"""Клиент для локального Metabase 0.56.9. Секреты берутся только из среды."""
import os
import requests

from . import config  # Загружает настройки проекта из .env.


class Metabase:
    def __init__(self):
        self.base = os.getenv("MB_URL", "http://127.0.0.1:3300").rstrip("/")
        self.session = requests.Session()
        self.session.trust_env = False

    def request(self, method, path, body=None):
        response = self.session.request(method, self.base + "/api/" + path, json=body, timeout=120)
        if not response.ok:
            raise RuntimeError(f"Metabase {method} {path}: HTTP {response.status_code}")
        return response.json() if response.content else None

    def login(self):
        email, password = os.environ["MB_EMAIL"], os.environ["MB_PASSWORD"]
        props = self.request("GET", "session/properties")
        token = props.get("setup-token")
        if token and not props.get("has-user-setup"):
            self.request("POST", "setup", {
                "token": token,
                "user": {"first_name": "Market", "last_name": "Admin",
                         "email": email, "password": password, "site_name": "Маркетплейс"},
                "prefs": {"site_name": "Маркетплейс", "allow_tracking": False},
                "database": None,
            })
        result = self.request("POST", "session", {"username": email, "password": password})
        self.session.headers["X-Metabase-Session"] = result["id"]

    def connect_store(self):
        name = "Продажи маркетплейса"
        databases = self.request("GET", "database")["data"]
        for db in databases:
            if db["name"] == name:
                return db["id"]
        details = {"host": os.getenv("MB_PG_HOST", "127.0.0.1"),
                   "port": int(os.getenv("MB_PG_PORT", "55438")),
                   "dbname": "market", "user": "analyst",
                   "password": os.environ["READ_PASSWORD"], "ssl": False}
        db = self.request("POST", "database", {"name": name, "engine": "postgres",
                                              "details": details, "is_full_sync": True})
        return db["id"]
