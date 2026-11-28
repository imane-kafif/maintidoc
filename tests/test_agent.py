import json
from maintidoc import agent

G = ["maintenance"]
EV = [{"doc_id": "SAN-MAN-001", "page": 5, "element_id": "table_p5_t1_r1",
       "text": "Code: AL-01 ; Etat: Orange ; Signification: Chemin FC degrade",
       "score": 0.7, "rerank_score": 0.9}]

def llm_ok(system, user):
    return json.dumps({"status": "answered", "answer": "AL-01 indique un chemin FC degrade.",
                       "sources": ["E1"], "uncertainties": []})

def llm_invente(system, user):
    return json.dumps({"status": "answered", "answer": "Reponse.", "sources": ["E9"]})


def test_photo_sans_code_demande_clarification(monkeypatch):
    monkeypatch.setattr(agent, "run_search", lambda q, g: (_ for _ in ()).throw(AssertionError("pas de recherche")))
    s = agent.run("Que signifie ce voyant orange ?", G, image_path="photo.png")
    assert s["final"]["status"] == "needs_clarification"
    assert s["final"]["clarification_question"]
    assert s.get("llm_calls", 0) == 0


def test_corpus_vide_abstention_sans_boucle(monkeypatch):
    monkeypatch.setattr(agent, "run_search", lambda q, g: [])
    s = agent.run("Question quelconque ?", G)
    assert s["final"]["status"] == "abstain"
    assert s["retrieval_attempts"] == 2
    assert s["llm_calls"] == 0


def test_source_sous_le_seuil_abstention(monkeypatch):
    faible = [dict(EV[0], rerank_score=0.001)]
    monkeypatch.setattr(agent, "run_search", lambda q, g: faible)
    s = agent.run("Recette du couscous ?", G)
    assert s["final"]["status"] == "abstain"


def test_question_claire_reponse_sourcee(monkeypatch):
    monkeypatch.setattr(agent, "run_search", lambda q, g: EV)
    monkeypatch.setattr(agent, "call_llm", llm_ok)
    s = agent.run("Quel est le sens de AL-01 ?", G)
    f = s["final"]
    assert f["status"] == "answered"
    assert f["citations"] == [{"document_id": "SAN-MAN-001", "page": 5, "element_id": "table_p5_t1_r1"}]
    assert s["llm_calls"] == 1


def test_citation_inventee_bornee_par_les_limites(monkeypatch):
    monkeypatch.setattr(agent, "run_search", lambda q, g: EV)
    monkeypatch.setattr(agent, "call_llm", llm_invente)
    s = agent.run("Quel est le sens de AL-01 ?", G)
    assert s["final"]["status"] == "abstain"
    assert s["llm_calls"] <= agent.config.MAX_LLM_CALLS


def test_sans_groupe_acces_refuse():
    s = agent.run("Quel est le sens de AL-01 ?", [])
    assert s["final"]["status"] == "denied"
