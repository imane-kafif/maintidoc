import json
from maintidoc import agent
from maintidoc.search import search

G = ["maintenance"]
CAS = [
    ("1. Question claire", "Quel est le sens de AL-01 ?", None),
    ("2. Hors corpus", "Quelle est la recette du couscous ?", None),
    ("3. Photo ambigue", "Voici une photo du panneau. Que signifie ce voyant orange ?", "data/extracted/SAN-MAN-001_p5.png"),
]
for titre, q, img in CAS:
    print("\n=====", titre, "=====")
    st = agent.run(q, G, image_path=img)
    print(json.dumps(st["final"], ensure_ascii=False, indent=2))
    print("compteurs :", {k: st.get(k) for k in ("retrieval_attempts", "llm_calls", "mcp_calls")})

print("\n=== Calibrage du seuil (scores du reranker, hors corpus) ===")
for r in search("Quelle est la recette du couscous ?", G, use_reranker=True, k=10, top_k=3):
    print(round(r["rerank_score"], 4), r["element_id"])
