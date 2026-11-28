import base64
import io
import json
import re
import unicodedata
from pathlib import Path

from PIL import Image

ALLOWED_EXT = {".png", ".jpg", ".jpeg", ".webp"}
MAX_BYTES = 8 * 1024 * 1024
MAX_SIDE = 1024
COLORS = {"vert", "orange", "rouge", "eteint"}
QUALITIES = {"bonne", "moyenne", "illisible"}
CODE_RE = re.compile(r"\bAL-\d{2}\b", re.I)


def prepare_image(path):
    """Valide l'image (format, taille), la reduit et la renvoie en base64 JPEG."""
    p = Path(path)
    if p.suffix.lower() not in ALLOWED_EXT:
        raise ValueError("format_non_supporte")
    if not p.is_file():
        raise ValueError("fichier_introuvable")
    if p.stat().st_size > MAX_BYTES:
        raise ValueError("image_trop_lourde")
    with Image.open(p) as im:
        im = im.convert("RGB")
        im.thumbnail((MAX_SIDE, MAX_SIDE))
        buf = io.BytesIO()
        im.save(buf, "JPEG", quality=85)
    return base64.b64encode(buf.getvalue()).decode("ascii")


def _norm(s):
    s = unicodedata.normalize("NFD", str(s))
    return "".join(c for c in s if unicodedata.category(c) != "Mn").lower().strip()


def _as_list(v):
    if v is None:
        return []
    return v if isinstance(v, list) else [v]


def parse_obs(raw):
    """Transforme la sortie JSON du VLM en observations nettoyees (donnees non fiables)."""
    raw = re.sub(r"^```(?:json)?|```$", "", raw.strip(), flags=re.M).strip()
    start, end = raw.find("{"), raw.rfind("}")
    if start < 0 or end < start:
        raise ValueError("json_absent")
    data = json.loads(raw[start:end + 1])
    if not isinstance(data, dict):
        raise ValueError("json_invalide")

    quality = _norm(data.get("image_quality", ""))
    if quality not in QUALITIES:
        quality = "moyenne"

    colors = []
    for c in _as_list(data.get("led_colors")):
        c = _norm(c)
        if c in COLORS and c not in colors:
            colors.append(c)

    texts = []
    for t in _as_list(data.get("readable_text")):
        t = " ".join(str(t).split())[:80]
        if t:
            texts.append(t)

    m = CODE_RE.search(str(data.get("alarm_code_visible") or ""))
    label = " ".join(str(data.get("equipment_label_visible") or "").split())[:60] or None

    return {
        "image_quality": quality,
        "led_colors": colors,
        "readable_text": texts[:8],
        "alarm_code_visible": m.group(0).upper() if m else None,
        "equipment_label_visible": label,
    }
