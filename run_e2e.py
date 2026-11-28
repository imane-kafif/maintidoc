import json
from maintidoc import ticketing

G = ["maintenance"]
print("1. Brouillon (rien n'est cree)")
r = ticketing.prepare_draft("Que signifie AL-01 ? Prepare un ticket si necessaire.", G)
print(json.dumps(r["final"], ensure_ascii=False, indent=2))
if not r["draft"]:
    raise SystemExit("Pas de brouillon : voir la reponse ci-dessus")

print("\n2. Approbation de l'utilisateur sur le contenu exact")
res = ticketing.create_after_approval(r["draft"], r["draft"], True, G)
print(res)

print("\n3. Meme approbation rejouee (doit etre un doublon, pas un 2e ticket)")
print(ticketing.create_after_approval(r["draft"], r["draft"], True, G))

print("\n4. Utilisateur sans droit")
print(ticketing.create_after_approval(r["draft"], r["draft"], True, ["autre"], user_id="intrus"))
