import hashlib
import hmac
import json

from maintidoc import config


def content_hash(equipment_id, title, description):
    payload = json.dumps([equipment_id, title, description], ensure_ascii=False)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def make_token(user_id, equipment_id, title, description):
    if not config.APPROVAL_SECRET:
        raise RuntimeError("APPROVAL_SECRET manquant dans .env")
    msg = f"{user_id}|{content_hash(equipment_id, title, description)}".encode("utf-8")
    return hmac.new(config.APPROVAL_SECRET.encode("utf-8"), msg, "sha256").hexdigest()


def verify_token(token, user_id, equipment_id, title, description):
    if not config.APPROVAL_SECRET or not token:
        return False
    expected = make_token(user_id, equipment_id, title, description)
    return hmac.compare_digest(expected, token)


def idempotency_key(user_id, equipment_id, title, description):
    return "idem-" + content_hash(equipment_id, title + "|" + user_id, description)[:32]
