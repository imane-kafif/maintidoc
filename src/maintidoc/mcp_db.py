import sqlite3
from maintidoc import config

HISTORY = [
    ("INC-104", "2026-09-18", "SAN-LAB-2000", "Fabric A", "Perte temporaire de chemin HBA1 ; surveillance", "closed"),
    ("INC-117", "2026-10-02", "SAN-LAB-2000", "Disque B03", "Pre-alerte ; examen du groupe de protection", "open"),
    ("INC-125", "2026-10-20", "SAN-LAB-2000", "Volume VOL-DB", "Capacite a 88 % ; analyse de tendance", "open"),
    ("INC-130", "2026-10-25", "SAN-LAB-2000", "Controleur B", "Evenement non reproductible ; suivi", "closed"),
]


def connect():
    config.DB_PATH.parent.mkdir(parents=True, exist_ok=True)
    con = sqlite3.connect(config.DB_PATH)
    con.row_factory = sqlite3.Row
    con.execute("""CREATE TABLE IF NOT EXISTS tickets (
        ticket_id TEXT PRIMARY KEY, date TEXT, equipment_id TEXT,
        asset TEXT, note TEXT, status TEXT,
        idempotency_key TEXT UNIQUE, created_by TEXT)""")
    con.execute("""CREATE TABLE IF NOT EXISTS audit (
        id INTEGER PRIMARY KEY AUTOINCREMENT, ts TEXT DEFAULT CURRENT_TIMESTAMP,
        user_id TEXT, tool TEXT, equipment_id TEXT, outcome TEXT)""")
    if con.execute("SELECT COUNT(*) FROM tickets").fetchone()[0] == 0:
        con.executemany(
            "INSERT INTO tickets (ticket_id,date,equipment_id,asset,note,status) VALUES (?,?,?,?,?,?)",
            HISTORY)
        con.commit()
    return con
