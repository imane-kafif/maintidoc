import pytest
from maintidoc import config, mcp_logic
from maintidoc.approval import make_token, idempotency_key

G = ["maintenance"]
EQ = "SAN-LAB-2000"
T, D = "Alerte AL-01 sur fabric A", "Chemin FC degrade sur HBA1"


@pytest.fixture(autouse=True)
def base_temporaire(tmp_path, monkeypatch):
    monkeypatch.setattr(config, "DB_PATH", tmp_path / "test.sqlite")
    monkeypatch.setattr(config, "APPROVAL_SECRET", "secret-de-test")


def test_historique_contient_inc_117():
    r = mcp_logic.history("u1", G, EQ)
    assert "INC-117" in [i["ticket_id"] for i in r["items"]]


def test_historique_refuse_sans_droit():
    assert mcp_logic.history("u2", ["autre"], EQ) == {"error": "access_denied"}


def test_creation_sans_jeton_refusee():
    r = mcp_logic.create_ticket("u1", G, EQ, T, D, "", "k1")
    assert r == {"error": "invalid_approval"}


def test_jeton_valide_mais_contenu_modifie_refuse():
    tok = make_token("u1", EQ, T, D)
    r = mcp_logic.create_ticket("u1", G, EQ, T, D + " (modifie)", tok, "k1")
    assert r == {"error": "invalid_approval"}


def test_jeton_d_un_autre_utilisateur_refuse():
    tok = make_token("u1", EQ, T, D)
    r = mcp_logic.create_ticket("u3", G, EQ, T, D, tok, "k1")
    assert r == {"error": "invalid_approval"}


def test_creation_sans_droit_refusee():
    tok = make_token("u2", EQ, T, D)
    r = mcp_logic.create_ticket("u2", ["autre"], EQ, T, D, tok, "k1")
    assert r == {"error": "access_denied"}


def test_idempotence_un_seul_ticket():
    tok = make_token("u1", EQ, T, D)
    key = idempotency_key("u1", EQ, T, D)
    a = mcp_logic.create_ticket("u1", G, EQ, T, D, tok, key)
    b = mcp_logic.create_ticket("u1", G, EQ, T, D, tok, key)
    assert a["duplicate"] is False and b["duplicate"] is True
    assert a["ticket_id"] == b["ticket_id"]
    n = len(mcp_logic.open_tickets("u1", G, EQ)["items"])
    assert n == 3  # INC-117, INC-125 + le nouveau
