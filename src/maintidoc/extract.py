import re
import fitz
from maintidoc import config

def render_pages(pdf_path, out_dir, zoom=2.0):
    out_dir.mkdir(parents=True, exist_ok=True)
    doc = fitz.open(pdf_path)
    paths = {}
    for i, page in enumerate(doc, start=1):
        p = out_dir / f"{config.DOC_ID}_p{i}.png"
        page.get_pixmap(matrix=fitz.Matrix(zoom, zoom)).save(p)
        paths[i] = str(p)
    return paths

def table_row_chunks(page, page_no):
    chunks = []
    for t_idx, table in enumerate(page.find_tables().tables, start=1):
        rows = table.extract()
        if not rows or len(rows) < 2:
            continue
        header = [(h or "").strip() for h in rows[0]]
        for r_idx, row in enumerate(rows[1:], start=1):
            cells = [(c or "").strip() for c in row]
            text = " ; ".join(f"{h}: {c}" for h, c in zip(header, cells))
            chunks.append({
                "page": page_no,
                "element_id": f"table_p{page_no}_t{t_idx}_r{r_idx}",
                "type": "table_row",
                "text": text,
            })
    return chunks

def figure_chunks(text, page_no):
    chunks = []
    for m in re.finditer(r"FIG-0\d\s*:[^\n]*(?:\n[^\n]*)?", text):
        fig_id = re.match(r"FIG-0\d", m.group(0)).group(0)
        chunks.append({
            "page": page_no,
            "element_id": fig_id,
            "type": "figure",
            "text": m.group(0).replace("\n", " ").strip(),
        })
    return chunks

def text_chunks(page, page_no):
    raw = page.get_text("text")
    paragraphs = [p.strip() for p in re.split(r"\n\s*\n", raw) if len(p.strip()) > 40]
    if not paragraphs:
        paragraphs = [raw.strip()] if len(raw.strip()) > 40 else []
    return [{
        "page": page_no,
        "element_id": f"text_p{page_no}_{i}",
        "type": "paragraph",
        "text": p.replace("\n", " "),
    } for i, p in enumerate(paragraphs, start=1)]

def extract_all():
    page_images = render_pages(config.PDF_PATH, config.EXTRACTED_DIR)
    doc = fitz.open(config.PDF_PATH)
    items = []
    for i, page in enumerate(doc, start=1):
        raw = page.get_text("text")
        items += text_chunks(page, i)
        items += table_row_chunks(page, i)
        items += figure_chunks(raw, i)
        # Exclure le jeu de questions de test (page 7, tableau t2) : ce n'est pas du contenu documentaire
    items = [
        it for it in items
        if not (it["page"] == 7 and it["element_id"].startswith("table_p7_t2_"))
        and "Source attendue" not in it["text"]
        and "Jeu de questions pour le RAG" not in it["text"]
    ]
    for it in items:
        it.update({
            "doc_id": config.DOC_ID,
            "doc_version": config.DOC_VERSION,
            "equipment_type": config.EQUIPMENT_TYPE,
            "allowed_groups": config.DEFAULT_GROUPS,
            "image_path": page_images[it["page"]],
        })
    return items

if __name__ == "__main__":
    items = extract_all()
    print(f"{len(items)} éléments extraits")
    for it in items[:8]:
        print(it["element_id"], "|", it["type"], "|", it["text"][:70])
