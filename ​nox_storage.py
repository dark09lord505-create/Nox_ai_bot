import hashlib
import json
import os
from datetime import datetime

DB_FILE = "nox_store.json"


def _hash_pw(password: str) -> str:
    return hashlib.sha256(password.encode("utf-8")).hexdigest()


def load_db() -> dict:
    if not os.path.exists(DB_FILE):
        return {"users": {}, "chats": {}}
    try:
        with open(DB_FILE, "r", encoding="utf-8") as f:
            data = json.load(f)
            data.setdefault("users", {})
            data.setdefault("chats", {})
            return data
    except Exception:
        return {"users": {}, "chats": {}}


def save_db(data: dict) -> None:
    with open(DB_FILE, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def register_user(username: str, email: str, password: str) -> tuple[bool, str]:
    email = email.strip().lower()
    db = load_db()
    if email in db["users"]:
        return False, "Account already exists."
    db["users"][email] = {
        "username": username.strip(),
        "password_hash": _hash_pw(password),
        "created_at": datetime.now().strftime("%Y-%m-%d %H:%M"),
    }
    db["chats"][email] = {"Chat 1": []}
    save_db(db)
    return True, "Account created."


def verify_user(email: str, password: str) -> tuple[bool, str]:
    email = email.strip().lower()
    db = load_db()
    user = db["users"].get(email)
    if not user or user["password_hash"] != _hash_pw(password):
        return False, "Invalid credentials."
    return True, user["username"]


def load_user_chats(email: str) -> dict:
    db = load_db()
    return db["chats"].get(email.strip().lower(), {"Chat 1": []})


def save_user_chats(email: str, chats: dict) -> None:
    db = load_db()
    db["chats"][email.strip().lower()] = chats
    save_db(db)
