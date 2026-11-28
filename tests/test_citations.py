from maintidoc.citations import validate_citations

RETRIEVED = [{"doc_id": "SAN-MAN-001", "page": 5, "element_id": "table_p5_t1_r1"}]

def test_citation_inventee_rejetee():
    fake = {"doc_id": "SAN-MAN-001", "page": 99, "element_id": "figure_inventee"}
    valid, rejected = validate_citations([fake], RETRIEVED)
    assert valid == [] and rejected == [fake]

def test_citation_reelle_acceptee():
    real = dict(RETRIEVED[0])
    valid, rejected = validate_citations([real], RETRIEVED)
    assert valid == [real] and rejected == []
