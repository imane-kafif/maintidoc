# MaintiDoc - Assistant documentaire multimodal pour la maintenance

Prototype (etapes 1 a 4) : RAG sourcé, workflow LangGraph, serveur MCP, validation humaine.
Corpus fictif : manuel SAN-LAB 2000 (SAN-MAN-001).

## Prerequis
Python 3.12, Docker Desktop, Ollama (`ollama pull qwen2.5vl:3b`).

## Installation
    python -m venv .venv
    .venv\Scripts\Activate.ps1
    pip install torch --index-url https://download.pytorch.org/whl/cpu
    pip install -r requirements.lock.txt
    copy .env.example .env      # puis renseigner APPROVAL_SECRET
    docker compose up -d
    python download_models.py

## Utilisation
    $env:PYTHONPATH="src"
    python -m maintidoc.index    # indexation du manuel dans Qdrant
    python eval_retrieval.py     # Recall@5 avec/sans reranker
    python run_agent.py          # 3 scenarios : reponse, abstention, clarification
    python run_e2e.py            # brouillon -> approbation -> ticket MCP
    python -m pytest tests -q    # 19 tests

## Resultats
- Recall@5 : 0,83 sans reranker, 0,92 avec (12 questions, mesure par mots-cles)

## Limites
- Recherche textuelle uniquement (pas d'index visuel CLIP, pas d'OCR)
- L'image n'est pas envoyee au modele de vision
- Pas de verification semantique des citations
- Identite transmise en parametres au serveur MCP (demo)
- Corpus et incidents entierement fictifs ; aide documentaire, aucun pilotage d'equipement
