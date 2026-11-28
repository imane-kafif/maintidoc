import time
from maintidoc.search import search

GROUPS = ["maintenance"]
# (question, mots-clés dont AU MOINS UN doit apparaître dans un des 5 résultats)
TESTS = [
    ("Quel est le role des deux fabrics ?", ["FIG-01", "FIG-02", "Fabric"]),
    ("Ou intervient le zoning ?", ["FIG-02", "Zoning"]),
    ("Que signifie MPIO ?", ["MPIO"]),
    ("Le disque B03 a-t-il un antecedent ?", ["INC-117", "B03"]),
    ("Quel est le sens de AL-01 ?", ["Chemin FC degrade"]),
    ("Le voyant orange permet-il un diagnostic certain ?", ["ne suffit PAS", "code d"]),
    ("Que faut-il verifier avant un ticket ?", ["PROC-SAN-01", "Preparer un brouillon"]),
    ("Qui doit approuver la creation du ticket ?", ["approbation", "approuver"]),
    ("Quelle procedure correspond a une perte de chemin ?", ["DIAG-FC-01", "perte de chemin"]),
    ("Peut-on declencher un failover depuis MaintiDoc ?", ["failover"]),
    ("Quelle alerte touche la capacite ?", ["AL-04", "Capacite libre faible"]),
    ("Quels elements retrouve-t-on dans le ticket exemple ?", ["Equipment ID", "Preuves"]),
]

def recall(use_reranker):
    hits = 0
    for q, kws in TESTS:
        res = search(q, GROUPS, use_reranker=use_reranker)
        text = " ".join(r["text"] for r in res).lower()
        ok = any(k.lower() in text for k in kws)
        hits += ok
        print(("  OK  " if ok else "  MISS"), q)
    return hits / len(TESTS)

for flag in (False, True):
    t = time.time()
    print(f"\n=== reranker = {flag} ===")
    r = recall(flag)
    print(f"Recall@5 = {r:.2f}  ({time.time()-t:.0f}s)")
