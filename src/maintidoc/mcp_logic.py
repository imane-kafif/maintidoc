import sqlite3
from maintidoc import config
from maintidoc.approval import verify_token
from maintidoc.mcp_db import connect


def _audit(con, user_id, tool, equipment_id, outcome):
    con.execute("INSERT INTO audit (user_id,tool,equipment_id,outcome) VALUES (?,?,?,?)",
                (user_id, tool, equipment_id, outcome))
    con.commit()


def _allowed(user_groups, equipment_id):
    acl = config.EQUIPMENT_ACL.get(equipment_id)
    return bool(acl) and bool(set(user_groups or []) & set(acl))


def history(user_id, user_groups, equipment_id):
    con = connect()
    if not _allowed(user_groups, equipment_id):
        _audit(con, user_id, "get_equipment_history", equipment_id, "denied")
        return {"error": "access_denied"}
    rows = con.execute(
        "SELECT ticket_id,date,asset,note,status FROM tickets WHERE equipment_id=? ORDER BY date",
        (equipment_id,)).fetchall()
    _audit(con, user_id, "get_equipment_history", equipment_id, "ok")
    return {"items": [dict(r) for r in rows]}


def open_tickets(user_id, user_groups, equipment_id):
    con = connect()
    if not _allowed(user_groups, equipment_id):
        _audit(con, user_id, "get_open_tickets", equipment_id, "denied")
        return {"error": "access_denied"}
    rows = con.execute(
        "SELECT ticket_id,date,asset,note,status FROM tickets "
        "WHERE equipment_id=? AND status='open' ORDER BY date", (equipment_id,)).fetchall()
    _audit(con, user_id, "get_open_tickets", equipment_id, "ok")
    return {"items": [dict(r) for r in rows]}


def create_ticket(user_id, user_groups, equipment_id, title, description,
                  approval_token, idempotency_key):
    con = connect()
    if not _allowed(user_groups, equipment_id):
        _audit(con, user_id, "create_ticket", equipment_id, "denied")
        return {"error": "access_denied"}
    if not verify_token(approval_token, user_id, equipment_id, title, description):
        _audit(con, user_id, "create_ticket", equipment_id, "invalid_token")
        return {"error": "invalid_approval"}
    existing = con.execute("SELECT ticket_id FROM tickets WHERE idempotency_key=?",
                           (idempotency_key,)).fetchone()
    if existing:
        _audit(con, user_id, "create_ticket", equipment_id, "duplicate")
        return {"ticket_id": existing["ticket_id"], "duplicate": True}
    n = con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0]
    ticket_id = f"INC-{200 + n}"
    try:
        con.execute(
            "INSERT INTO tickets (ticket_id,date,equipment_id,asset,note,status,idempotency_key,created_by) "
            "VALUES (?,date('now'),?,?,?, 'open', ?, ?)",
            (ticket_id, equipment_id, title, description, idempotency_key, user_id))
        con.commit()
    except sqlite3.IntegrityError:
        row = con.execute("SELECT ticket_id FROM tickets WHERE idempotency_key=?",
                          (idempotency_key,)).fetchone()
        return {"ticket_id": row["ticket_id"], "duplicate": True}
    _audit(con, user_id, "create_ticket", equipment_id, "created")
    return {"ticket_id": ticket_id, "duplicate": False}
