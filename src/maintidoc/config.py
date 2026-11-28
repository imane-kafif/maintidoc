import os
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()

ROOT = Path(__file__).resolve().parents[2]
PDF_PATH = ROOT / "data" / "raw" / "SAN-MAN-001.pdf"
EXTRACTED_DIR = ROOT / "data" / "extracted"
QDRANT_PATH = ROOT / "storage" / "qdrant_local"

QDRANT_URL = os.getenv("QDRANT_URL", "http://localhost:6333")
USE_DOCKER_QDRANT = os.getenv("USE_DOCKER_QDRANT", "1") == "1"

OLLAMA_MODEL = os.getenv("OLLAMA_MODEL", "qwen2.5vl:3b")

TEXT_MODEL = "BAAI/bge-m3"
TEXT_COLLECTION = "text_chunks"
TEXT_DIM = 1024

DOC_ID = "SAN-MAN-001"
DOC_VERSION = "1.1"   # la page de garde indique Revision 1.1
DEFAULT_GROUPS = ["maintenance", "responsables"]
EQUIPMENT_TYPE = "SAN-LAB-2000"

# --- Etape 3 : limites et seuils ---
MAX_RETRIEVAL = 2
MAX_LLM_CALLS = 6
MAX_MCP_CALLS = 3
USE_RERANKER = os.getenv("USE_RERANKER", "1") == "1"
RERANK_CANDIDATES = 10
MIN_RERANK_SCORE = 0.05
MIN_VECTOR_SCORE = 0.45

# --- Etape 4 : MCP ---
DB_PATH = ROOT / "storage" / "maintenance.sqlite"
APPROVAL_SECRET = os.getenv("APPROVAL_SECRET", "")
# groupes autorises par equipement (controle cote serveur MCP)
EQUIPMENT_ACL = {"SAN-LAB-2000": ["maintenance", "responsables"]}
