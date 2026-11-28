import re
import gradio as gr

from maintidoc import agent, config, ticketing

TICKET_RE = re.compile(r"ticket", re.I)

# Utilisateurs de demonstration (fictifs)
USERS = {
    "Technicien (groupe maintenance)": ("tech1", ["maintenance"]),
    "Visiteur (autre groupe, sans droit)": ("visiteur1", ["autre"]),
    "Sans groupe (acces refuse)": ("anonyme", []),
}

TITRES = {
    "answered": "Réponse sourcée",
    "needs_clarification": "Clarification nécessaire",
    "abstain": "Abstention",
    "denied": "Accès refusé",
    "ticket_pending": "Réponse sourcée, brouillon de ticket proposé",
}


def formater(final):
    parts = [f"### {TITRES.get(final['status'], final['status'])}", final["answer"]]
    if final.get("clarification_question"):
        parts.append(f"**Question de clarification :** {final['clarification_question']}")
    if final.get("citations"):
        lignes = [f"- {c['document_id']}, page {c['page']}, `{c['element_id']}`"
                  for c in final["citations"]]
        parts.append("**Sources :**\n" + "\n".join(lignes))
    if final.get("uncertainties"):
        parts.append("**Incertitudes :**\n" + "\n".join(f"- {u}" for u in final["uncertainties"]))
    return "\n\n".join(parts)


def pages_citees(final):
    pages = sorted({c["page"] for c in final.get("citations", [])})
    chemins = [config.EXTRACTED_DIR / f"{config.DOC_ID}_p{p}.png" for p in pages]
    return [(str(c), f"Page {p}") for p, c in zip(pages, chemins) if c.exists()]


def soumettre(question, image, user_label):
    vide = (gr.update(visible=False), "", "", "", None, "")
    if not question or not question.strip():
        return ("Saisissez une question.", [], *vide)
    user_id, groups = USERS[user_label]
    try:
        if TICKET_RE.search(question):
            r = ticketing.prepare_draft(question, groups, user_id=user_id, image_path=image)
            final, draft = r["final"], r["draft"]
        else:
            final, draft = agent.ask(question, groups, image_path=image, user_id=user_id), None
    except Exception as e:
        return (f"Erreur technique ({type(e).__name__}). Vérifiez Qdrant, Ollama et le terminal.", [], *vide)

    if draft:
        return (formater(final), pages_citees(final), gr.update(visible=True),
                draft["equipment_id"], draft["title"], draft["description"],
                {"draft": draft, "user": user_label}, "")
    return (formater(final), pages_citees(final), *vide)


def approuver(eq, title, desc, state):
    cache = (gr.update(visible=False), "", "", "", None)
    if not state:
        return ("Aucun brouillon à approuver.", *cache)
    user_id, groups = USERS[state["user"]]
    affiche = {"equipment_id": eq, "title": title, "description": desc}
    # Approbation = contenu EXACT affiché a l'ecran, comparé au brouillon propose
    res = ticketing.create_after_approval(state["draft"], affiche, True, groups, user_id=user_id)

    if res["status"] == "needs_new_approval":
        nouveau = {"draft": affiche, "user": state["user"]}
        return ("Le brouillon a été modifié. Relisez le contenu affiché, puis cliquez de nouveau sur Approuver.",
                gr.update(visible=True), eq, title, desc, nouveau)
    if res["status"] == "created":
        txt = f"Ticket **{res['ticket_id']}** créé."
        if res.get("duplicate"):
            txt = f"Ticket **{res['ticket_id']}** déjà existant (aucun doublon créé)."
        return (txt, *cache)
    return (f"Création impossible : {res.get('message', 'erreur')}.",
            gr.update(visible=True), eq, title, desc, state)


def refuser(state):
    if not state:
        return ("Aucun brouillon.", gr.update(visible=False), "", "", "", None)
    res = ticketing.create_after_approval(state["draft"], state["draft"], False, [], user_id="n/a")
    return (res["message"], gr.update(visible=False), "", "", "", None)


with gr.Blocks(title="MaintiDoc") as demo:
    gr.Markdown("# MaintiDoc\nAssistant documentaire de maintenance (corpus fictif SAN-LAB 2000). "
                "Aide documentaire uniquement : aucun pilotage d'équipement.")
    state = gr.State(None)

    with gr.Row():
        with gr.Column():
            user = gr.Dropdown(list(USERS), value=list(USERS)[0], label="Utilisateur de démonstration")
            question = gr.Textbox(label="Question", lines=3,
                                  placeholder="Ex. : Que signifie AL-01 ? Prépare un ticket si nécessaire.")
            image = gr.Image(type="filepath", label="Photographie (optionnelle)")
            envoyer = gr.Button("Envoyer", variant="primary")
        with gr.Column():
            reponse = gr.Markdown("La réponse apparaîtra ici (comptez 1 à 3 minutes sur CPU).")
            pages = gr.Gallery(label="Pages citées", columns=2, height=300)

    with gr.Group(visible=False) as zone_ticket:
        gr.Markdown("### Brouillon de ticket : approbation requise\n"
                    "Rien n'est créé tant que vous n'avez pas cliqué sur **Approuver**.")
        eq = gr.Textbox(label="Équipement", interactive=False)
        titre = gr.Textbox(label="Titre")
        desc = gr.Textbox(label="Description", lines=4)
        with gr.Row():
            ok = gr.Button("Approuver et créer", variant="primary")
            non = gr.Button("Refuser")
    statut = gr.Markdown("")

    envoyer.click(soumettre, [question, image, user],
                  [reponse, pages, zone_ticket, eq, titre, desc, state, statut])
    ok.click(approuver, [eq, titre, desc, state], [statut, zone_ticket, eq, titre, desc, state])
    non.click(refuser, [state], [statut, zone_ticket, eq, titre, desc, state])

if __name__ == "__main__":
    demo.launch(server_name="127.0.0.1", server_port=7860)
