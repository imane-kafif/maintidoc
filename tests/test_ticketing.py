from maintidoc import ticketing, agent

G = ["maintenance"]
EV = [{"doc_id": "SAN-MAN-001", "page": 5, "element_id": "table_p5_t1_r1",
       "text": "AL-01 Orange Chemin FC degrade", "score": 0.7, "rerank_score": 0.9}]
DRAFT = {"equipment_id": "SAN-LAB-2000", "title": "Alerte AL-01 sur SAN-LAB 2000", "description": "Chemin FC degrade."}


def test_brouillon_sans_creation(monkeypatch):
    appels = []
    monkeypatch.setattr(agent, "run_search", lambda q, g: EV)
    monkeypatch.setattr(agent, "call_llm", lambda s, u: '{"status":"answered","answer":"Chemin FC degrade.","sources":["E1"]}')
    monkeypatch.setattr(agent, "mcp_call", lambda t, a: appels.append(t) or {"items": [{"ticket_id": "INC-104"}]})
    r = ticketing.prepare_draft("Prepare un ticket pour AL-01", G)
    assert r["final"]["status"] == "ticket_pending"
    assert "create_ticket" not in appels          # rien n'est cree
    assert "INC-104" in r["draft"]["description"]


def test_refus_ne_cree_rien(monkeypatch):
    monkeypatch.setattr(agent, "mcp_call", lambda t, a: (_ for _ in ()).throw(AssertionError("appel interdit")))
    r = ticketing.create_after_approval(DRAFT, DRAFT, False, G)
    assert r["status"] == "refused"


def test_brouillon_modifie_exige_nouvelle_approbation(monkeypatch):
    monkeypatch.setattr(agent, "mcp_call", lambda t, a: (_ for _ in ()).throw(AssertionError("appel interdit")))
    modifie = dict(DRAFT, description="Autre texte")
    r = ticketing.create_after_approval(DRAFT, modifie, True, G)
    assert r["status"] == "needs_new_approval"


def test_approbation_cree_le_ticket(monkeypatch):
    monkeypatch.setattr(ticketing.agent.config, "APPROVAL_SECRET", "secret-de-test")
    vus = {}
    monkeypatch.setattr(agent, "mcp_call", lambda t, a: vus.update(a, tool=t) or {"ticket_id": "INC-201", "duplicate": False})
    r = ticketing.create_after_approval(DRAFT, DRAFT, True, G)
    assert r == {"status": "created", "ticket_id": "INC-201", "duplicate": False}
    assert vus["tool"] == "create_ticket" and vus["approval_token"] and vus["idempotency_key"]
