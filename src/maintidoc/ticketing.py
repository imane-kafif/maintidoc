from maintidoc import agent
from maintidoc.approval import idempotency_key, make_token


def prepare_draft(question, groups, user_id="demo", image_path=None):
    """Execute le graphe puis prepare un BROUILLON. Aucun ticket n'est cree ici."""
    st = agent.run(question, groups, image_path=image_path, user_id=user_id)
    final = st["final"]
    if final["status"] != "answered":
        return {"final": final, "draft": None}
    refs = ", ".join(f"{c['element_id']} (p.{c['page']})" for c in final["citations"])
    inc = [i["ticket_id"] for i in (st.get("history") or {}).get("items", [])]
    code = st.get("alarm_code") or "alerte"
    draft = {
        "equipment_id": st.get("equipment_id") or agent.config.EQUIPMENT_TYPE,
        "title": f"Alerte {code} sur SAN-LAB 2000",
        "description": f"{final['answer']} Preuves : {refs}."
                       + (f" Historique : {', '.join(inc)}." if inc else ""),
    }
    final = dict(final, status="ticket_pending", proposed_action={"type": "create_ticket", **draft})
    return {"final": final, "draft": draft}


def create_after_approval(draft, approved_draft, approved, groups, user_id="demo"):
    """Cree le ticket seulement si l'utilisateur a approuve EXACTEMENT ce brouillon."""
    if not approved:
        return {"status": "refused", "message": "Creation refusee par l'utilisateur."}
    if approved_draft != draft:
        return {"status": "needs_new_approval",
                "message": "Le brouillon a ete modifie : une nouvelle approbation est necessaire."}
    args = {"user_id": user_id, "user_groups": ",".join(groups),
            "equipment_id": draft["equipment_id"], "title": draft["title"],
            "description": draft["description"],
            "approval_token": make_token(user_id, draft["equipment_id"], draft["title"], draft["description"]),
            "idempotency_key": idempotency_key(user_id, draft["equipment_id"], draft["title"], draft["description"])}
    res = agent.mcp_call("create_ticket", args)
    if "error" in res:
        return {"status": "error", "message": res["error"]}
    return {"status": "created", **res}
