import json
import time
from maintidoc import agent

G = ["maintenance"]
CAS = [
    ("A. Voyant orange, aucun code",
     "Voici une photo du panneau. Que signifie ce voyant orange ?", "data/test_photos/panneau_orange.png"),
    ("B. Question avec code + photo",
     "Que signifie AL-01 ?", "data/test_photos/panneau_al01.png"),
]
for titre, q, img in CAS:
    print("\n=====", titre, "=====")
    t = time.time()
    st = agent.run(q, G, image_path=img)
    print("observation visuelle :", json.dumps(st.get("visual_obs"), ensure_ascii=False))
    print(json.dumps(st["final"], ensure_ascii=False, indent=2))
    print("compteurs :", {k: st.get(k) for k in ("retrieval_attempts", "llm_calls", "mcp_calls")},
          f"({time.time() - t:.0f}s)")
