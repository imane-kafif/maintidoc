import json
import re
from functools import lru_cache
from typing import Optional, TypedDict

import yaml
from langgraph.graph import END, START, StateGraph

from maintidoc import config
from maintidoc.citations import validate_citations
from maintidoc.schemas import AgentAnswer, Citation, LLMOut

PROMPT = yaml.safe_load(
    (config.ROOT / "prompts" / "answer_v1.yaml").read_text(encoding="utf-8-sig")
)

ALARM_RE = re.compile(r"\bAL-\d{2}\b", re.I)
AMBIGUOUS_RE = re.compile(r"\b(voyant|led|orange|rouge|vert)\b|allum|clignot", re.I)
ASKS_CAUSE_RE = re.compile(r"cause|signifie|veut dire|pourquoi|allum|c'est quoi", re.I)
TICKET_RE = re.compile(r"ticket", re.I)


class AgentState(TypedDict, total=False):
    user: dict
    question: str
    image_path: Optional[str]
    equipment_id: Optional[str]
    alarm_code: Optional[str]
    wants_ticket: bool
    route: str
    evidence: list
    retrieval_attempts: int
    llm_calls: int
    mcp_calls: int
    llm_out: Optional[dict]
    verdict: str
    draft: Optional[dict]
    history: Optional[dict]
    ticket: Optional[dict]
    final: dict


# ---------- dependances externes (remplacees par des faux dans les tests) ----------

def run_search(query, groups):
    from maintidoc.search import search  # import tardif : charge les modeles seulement si utilise
    return search(query, groups, use_reranker=config.USE_RERANKER,
                  k=config.RERANK_CANDIDATES, top_k=5)


@lru_cache(maxsize=1)
def _llm():
    from langchain_ollama import ChatOllama
    return ChatOllama(model=config.OLLAMA_MODEL, temperature=0,
                      num_ctx=4096, num_predict=400, format="json")


def call_llm(system, user):
    return _llm().invoke([("system", system), ("human", user)]).content


import asyncio
import sys


def _mcp_call_sync(tool, args):
    """Appelle un outil du serveur MCP (stdio). Remplace par un faux dans les tests."""
    from mcp import ClientSession, StdioServerParameters
    from mcp.client.stdio import stdio_client

    async def _go():
        params = StdioServerParameters(
            command=sys.executable, args=["-m", "maintidoc.mcp_server"],
            env={**__import__("os").environ, "PYTHONPATH": str(config.ROOT / "src")})
        async with stdio_client(params) as (r, w):
            async with ClientSession(r, w) as s:
                await s.initialize()
                res = await s.call_tool(tool, args)
                return json.loads(res.content[0].text)
    return asyncio.run(_go())


def mcp_call(tool, args):
    return _mcp_call_sync(tool, args)


# ---------- utilitaires ----------

def parse_json(raw):
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    return json.loads(raw[start:end + 1])


def _relevant(c):
    if "rerank_score" in c:
        return c["rerank_score"] >= config.MIN_RERANK_SCORE
    return c.get("score", 0) >= config.MIN_VECTOR_SCORE


def _final(**kw):
    return AgentAnswer(**kw).model_dump()


# ---------- noeuds ----------

def check_access(state):
    groups = (state.get("user") or {}).get("groups")
    if not groups:
        return {"route": "denied", "final": _final(
            status="denied", answer="Acces refuse : aucun groupe autorise pour cet utilisateur.")}
    return {"route": "ok", "retrieval_attempts": 0, "llm_calls": 0, "mcp_calls": 0}


def analyze(state):
    q = state["question"]
    m = ALARM_RE.search(q)
    code = m.group(0).upper() if m else None
    ambiguous = (not code and AMBIGUOUS_RE.search(q)
                 and (state.get("image_path") or ASKS_CAUSE_RE.search(q)))
    return {
        "alarm_code": code,
        "equipment_id": config.EQUIPMENT_TYPE,
        "wants_ticket": bool(TICKET_RE.search(q)),
        "route": "clarify" if ambiguous else "retrieve",
    }


def clarify(state):
    return {"final": _final(
        status="needs_clarification",
        answer=("Une photographie de voyant ne suffit pas a identifier la cause : "
                "le code d'alarme et le modele sont necessaires (manuel SAN-MAN-001, section 4)."),
        uncertainties=["Le code d'alarme n'est pas connu.", "Le modele et le contexte du panneau ne sont pas confirmes."],
        clarification_question=("Pouvez-vous indiquer le code d'alarme affiche (par exemple AL-01), "
                                "le modele de l'equipement et le contexte du panneau ?"))}


def retrieve(state):
    n = state.get("retrieval_attempts", 0)
    query = state["question"] if n == 0 else state["question"].rstrip(" ?") + " ?"
    results = run_search(query, state["user"]["groups"])
    return {"evidence": [c for c in results if _relevant(c)], "retrieval_attempts": n + 1}


def history(state):
    u = state["user"]
    args = {"user_id": u["id"], "user_groups": ",".join(u["groups"]),
            "equipment_id": state.get("equipment_id") or config.EQUIPMENT_TYPE}
    calls, hist = state.get("mcp_calls", 0), None
    if calls < config.MAX_MCP_CALLS and (state.get("wants_ticket") or state.get("alarm_code")):
        try:
            hist = mcp_call("get_equipment_history", args)
        except Exception as e:  # le serveur MCP ne doit pas faire tomber la reponse
            hist = {"error": f"mcp_unavailable: {type(e).__name__}"}
        calls += 1
    return {"history": hist, "mcp_calls": calls}


def build_answer(state):
    ev = state["evidence"]
    ev_txt = "\n".join(f"[E{i}] (page {c['page']}, {c['element_id']}) {c['text']}"
                       for i, c in enumerate(ev, 1))
    user = (PROMPT["user"].replace("<<QUESTION>>", state["question"])
            .replace("<<EVIDENCE>>", ev_txt))
    raw = call_llm(PROMPT["system"], user)
    out = None
    try:
        out = LLMOut.model_validate(parse_json(raw)).model_dump()
    except Exception:
        out = None
    return {"llm_out": out, "llm_calls": state.get("llm_calls", 0) + 1}


def verify(state):
    out = state.get("llm_out")
    if not out:
        return {"verdict": "retry"}
    if out["status"] == "needs_clarification" and out.get("clarification_question"):
        return {"verdict": "ok", "final": _final(
            status="needs_clarification", answer=out["answer"] or "Information manquante.",
            uncertainties=out["uncertainties"],
            clarification_question=out["clarification_question"])}
    if out["status"] == "abstain":
        return {"verdict": "abstain"}

    ev = state.get("evidence", [])
    candidates = []
    for s in out["sources"]:
        m = re.fullmatch(r"E(\d+)", s.strip("[] ").upper())
        if m and 1 <= int(m.group(1)) <= len(ev):
            e = ev[int(m.group(1)) - 1]
            candidates.append({"doc_id": e["doc_id"], "page": e["page"], "element_id": e["element_id"]})
    valid, _rejected = validate_citations(candidates, ev)
    if not valid or not out["answer"].strip():
        return {"verdict": "retry"}

    seen, citations = set(), []
    for c in valid:
        k = (c["doc_id"], c["page"], c["element_id"])
        if k not in seen:
            seen.add(k)
            citations.append(Citation(document_id=c["doc_id"], page=c["page"], element_id=c["element_id"]))
    return {"verdict": "ok", "final": _final(
        status="answered", answer=out["answer"], citations=citations,
        uncertainties=out["uncertainties"])}


def abstain(state):
    if not state.get("evidence"):
        msg = "Aucune source pertinente dans les documents autorises : je prefere ne pas repondre."
    else:
        msg = "Je n'ai pas pu produire une reponse verifiable a partir des sources : escalade vers un technicien habilite."
    return {"final": _final(status="abstain", answer=msg)}


# ---------- routage ----------

def after_access(state):
    return "analyze" if state["route"] == "ok" else END

def after_analyze(state):
    return state["route"]

def after_retrieve(state):
    if state.get("evidence"):
        return "history"
    if state["retrieval_attempts"] < config.MAX_RETRIEVAL:
        return "retrieve"
    return "abstain"

def after_verify(state):
    if state["verdict"] == "ok":
        return END
    if state["verdict"] == "retry" and state["llm_calls"] < config.MAX_LLM_CALLS:
        return "answer"
    return "abstain"


@lru_cache(maxsize=1)
def build_graph():
    g = StateGraph(AgentState)
    g.add_node("check_access", check_access)
    g.add_node("analyze", analyze)
    g.add_node("clarify", clarify)
    g.add_node("retrieve", retrieve)
    g.add_node("history", history)
    g.add_node("answer", build_answer)
    g.add_node("verify", verify)
    g.add_node("abstain", abstain)

    g.add_edge(START, "check_access")
    g.add_conditional_edges("check_access", after_access, {"analyze": "analyze", END: END})
    g.add_conditional_edges("analyze", after_analyze, {"clarify": "clarify", "retrieve": "retrieve"})
    g.add_conditional_edges("retrieve", after_retrieve,
                            {"history": "history", "retrieve": "retrieve", "abstain": "abstain"})
    g.add_edge("history", "answer")
    g.add_edge("answer", "verify")
    g.add_conditional_edges("verify", after_verify,
                            {END: END, "answer": "answer", "abstain": "abstain"})
    g.add_edge("clarify", END)
    g.add_edge("abstain", END)
    return g.compile()


def run(question, groups, image_path=None, user_id="demo"):
    """Retourne l'etat complet (utile pour les tests et les compteurs)."""
    return build_graph().invoke(
        {"user": {"id": user_id, "groups": list(groups)},
         "question": question, "image_path": image_path},
        config={"recursion_limit": 25})


def ask(question, groups, image_path=None, user_id="demo"):
    return run(question, groups, image_path, user_id)["final"]
