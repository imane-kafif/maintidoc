def _key(c):
    return (c["doc_id"], c["page"], c["element_id"])

def validate_citations(citations, retrieved):
    """Garde seulement les citations réellement récupérées dans cette requête."""
    allowed = {_key(r) for r in retrieved}
    valid = [c for c in citations if _key(c) in allowed]
    rejected = [c for c in citations if _key(c) not in allowed]
    return valid, rejected
