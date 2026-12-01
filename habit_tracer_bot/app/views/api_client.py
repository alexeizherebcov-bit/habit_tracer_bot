# клиент к нашему FastAPI
# токены храню в json, чтобы после рестарта бота не логиниться каждый раз
import json
import os

import requests

from app.config import API_BASE_URL

TOKENS_PATH = "bot_tokens.json"


def read_tokens():
    if os.path.exists(TOKENS_PATH) == False:
        return {}
    try:
        f = open(TOKENS_PATH, "r", encoding="utf-8")
        raw = json.load(f)
        f.close()
        converted = {}
        for k in raw:
            converted[int(k)] = raw[k]
        return converted
    except Exception:
        return {}


def write_tokens(tokens_map):
    raw = {}
    for k in tokens_map:
        raw[str(k)] = tokens_map[k]
    f = open(TOKENS_PATH, "w", encoding="utf-8")
    json.dump(raw, f)
    f.close()


class ApiClient:
    def __init__(self):
        if API_BASE_URL is None:
            self.base_url = ""
        else:
            self.base_url = API_BASE_URL.rstrip("/")
        # telegram_id -> access_token
        self.tokens = read_tokens()

    def save_token(self, telegram_id, token):
        self.tokens[telegram_id] = token
        write_tokens(self.tokens)

    def get_token(self, telegram_id):
        if telegram_id in self.tokens:
            return self.tokens[telegram_id]
        return None

    def clear_token(self, telegram_id):
        if telegram_id in self.tokens:
            del self.tokens[telegram_id]
            write_tokens(self.tokens)

    def is_logged_in(self, telegram_id):
        return self.get_token(telegram_id) is not None

    def auth_headers(self, telegram_id):
        token = self.get_token(telegram_id)
        if token is None:
            return {}
        return {"Authorization": "Bearer " + token}

    def register_user(self, telegram_id, username, password):
        url = self.base_url + "/auth/register"
        body = {
            "telegram_id": telegram_id,
            "username": username,
            "password": password,
        }
        return requests.post(url, json=body, timeout=30)

    def login_user(self, telegram_id, username, password):
        url = self.base_url + "/auth/login"
        body = {
            "telegram_id": telegram_id,
            "username": username,
            "password": password,
        }
        return requests.post(url, json=body, timeout=30)

    def create_habit(self, telegram_id, title, description=None):
        url = self.base_url + "/habits"
        body = {"title": title, "description": description}
        return requests.post(
            url,
            json=body,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def list_habits(self, telegram_id):
        url = self.base_url + "/habits"
        return requests.get(
            url,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def update_habit(self, telegram_id, habit_id, title=None, description=None):
        url = self.base_url + "/habits/" + str(habit_id)
        body = {}
        if title is not None:
            body["title"] = title
        if description is not None:
            body["description"] = description
        return requests.put(
            url,
            json=body,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def delete_habit(self, telegram_id, habit_id):
        url = self.base_url + "/habits/" + str(habit_id)
        return requests.delete(
            url,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def mark_habit(self, telegram_id, habit_id, is_completed):
        url = self.base_url + "/habits/" + str(habit_id) + "/mark"
        body = {"is_completed": is_completed}
        return requests.post(
            url,
            json=body,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def update_reminder(self, telegram_id, reminder_hour, reminder_minute):
        url = self.base_url + "/users/me/reminder"
        body = {
            "reminder_hour": reminder_hour,
            "reminder_minute": reminder_minute,
        }
        return requests.put(
            url,
            json=body,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )

    def get_my_profile(self, telegram_id):
        url = self.base_url + "/users/me"
        return requests.get(
            url,
            headers=self.auth_headers(telegram_id),
            timeout=30,
        )


api_client = ApiClient()
