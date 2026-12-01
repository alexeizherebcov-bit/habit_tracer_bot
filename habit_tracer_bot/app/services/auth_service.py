# пароли хешируем bcrypt, токены делаем через PyJWT
from datetime import datetime, timedelta

import bcrypt
import jwt

from app.config import SECRET_KEY, TOKEN_EXPIRE_HOURS


def create_password_hash(password_text):
    # в ТЗ просят хранить пароли в хеше, plaintext нельзя
    raw = password_text.encode("utf-8")
    salt = bcrypt.gensalt()
    hashed = bcrypt.hashpw(raw, salt)
    return hashed.decode("utf-8")


def check_password(password_text, password_hash):
    raw = password_text.encode("utf-8")
    hashed = password_hash.encode("utf-8")
    ok = bcrypt.checkpw(raw, hashed)
    return ok


def create_access_token(user_id, telegram_id):
    if SECRET_KEY is None:
        raise ValueError("SECRET_KEY не задан в .env")

    expire_time = datetime.utcnow() + timedelta(hours=TOKEN_EXPIRE_HOURS)
    payload = {
        "user_id": user_id,
        "telegram_id": telegram_id,
        "exp": expire_time,
    }
    token = jwt.encode(payload, SECRET_KEY, algorithm="HS256")
    return token


def decode_access_token(token):
    if SECRET_KEY is None:
        return None
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.ExpiredSignatureError:
        # просто считаем что пользователь не залогинен
        return None
    except jwt.InvalidTokenError:
        return None
