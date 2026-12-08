# reports & prescriptions: files are kept on disk (backend/data/uploads/<patient>/), never served directly -
# only through the logged-in API. text is read with OCR (RapidOCR, runs offline) so it can be read and searched.
import io
import uuid
from pathlib import Path

from backend.db import get_conn, one, rows
from backend.services import labs

UPLOAD_DIR = Path(__file__).resolve().parent.parent / "data" / "uploads"
MAX_BYTES = 10 * 1024 * 1024
MAX_PDF_PAGES = 5
KINDS = {"report": "Lab / test report", "scan": "Scan / imaging", "prescription": "Prescription", "other": "Other"}

# what the file really is, from its first bytes (not the name the browser sent)
MAGIC = [
    (b"%PDF", "application/pdf", ".pdf"),
    (b"\x89PNG", "image/png", ".png"),
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"RIFF", "image/webp", ".webp"),
]

_ocr = None


class BadFile(Exception):
    pass


def sniff(data: bytes):
    for magic, mime, ext in MAGIC:
        if data.startswith(magic) and (magic != b"RIFF" or data[8:12] == b"WEBP"):
            return mime, ext
    raise BadFile("Please upload a photo (JPG, PNG, WEBP) or a PDF.")


def _engine():
    global _ocr
    if _ocr is None:
        from rapidocr_onnxruntime import RapidOCR

        _ocr = RapidOCR()
    return _ocr


def _ocr_image(img) -> str:
    import numpy as np

    res, _ = _engine()(np.array(img.convert("RGB")))
    return "\n".join(r[1] for r in (res or []) if r[2] >= 0.5)


def read_text(data: bytes, mime: str) -> tuple[str, str]:
    """returns (text, status). status: 'ok', 'empty' or 'failed'"""
    try:
        if mime == "application/pdf":
            import pdfplumber

            with pdfplumber.open(io.BytesIO(data)) as pdf:
                pages = pdf.pages[:MAX_PDF_PAGES]
                text = "\n".join((p.extract_text() or "") for p in pages).strip()
                if len(text) < 40:  # a scanned PDF has no text layer - OCR the page images
                    # render each page ~1600px wide: big enough to read, small enough that word gaps survive
                    text = "\n\n".join(
                        _ocr_image(p.to_image(resolution=min(200, 1600 * 72 / p.width)).original) for p in pages
                    ).strip()
        else:
            from PIL import Image, ImageOps

            img = ImageOps.exif_transpose(Image.open(io.BytesIO(data)))  # phone photos come rotated
            img.thumbnail((2200, 2200))
            text = _ocr_image(img).strip()
        return text, ("ok" if text else "empty")
    except Exception:
        return "", "failed"


def save(
    patient_id: int, data: bytes, filename: str | None, kind: str, title: str, doc_date: str, shared: bool
) -> dict:
    if len(data) > MAX_BYTES:
        raise BadFile("That file is bigger than 10 MB. Please upload a smaller photo or PDF.")
    if not data:
        raise BadFile("That file is empty.")
    mime, ext = sniff(data)
    kind = kind if kind in KINDS else "other"
    text, status = read_text(data, mime)

    folder = UPLOAD_DIR / str(patient_id)
    folder.mkdir(parents=True, exist_ok=True)
    stored = f"{uuid.uuid4().hex}{ext}"
    (folder / stored).write_bytes(data)

    conn = get_conn()
    cur = conn.execute(
        "INSERT INTO documents (patient_id, kind, title, doc_date, filename, stored_name, mime, size, ocr_text, "
        "ocr_status, shared) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
        (
            patient_id,
            kind,
            title.strip() or KINDS[kind],
            doc_date,
            Path(filename or "file").name[:120],
            stored,
            mime,
            len(data),
            text,
            status,
            1 if shared else 0,
        ),
    )
    conn.commit()
    doc_id = cur.lastrowid
    conn.close()
    if kind in ("report", "other") and text:
        labs.save_from_document(patient_id, doc_id, text, doc_date)  # lab values for My Trends
    saved = get(patient_id, int(doc_id or 0))
    assert saved is not None  # just inserted
    return saved


FIELDS = "id, kind, title, doc_date, filename, mime, size, ocr_text, ocr_status, shared, created_at"


def list_for(
    patient_id: int, kind: str | None = None, shared_only: bool = False, since: str | None = None
) -> list[dict]:
    sql = f"SELECT {FIELDS} FROM documents WHERE patient_id = ?"
    args: list[object] = [patient_id]
    if since:
        sql, args = sql + " AND doc_date >= ?", args + [since]
    if kind:
        sql, args = sql + " AND kind = ?", args + [kind]
    if shared_only:
        sql += " AND shared = 1"
    return rows(sql + " ORDER BY doc_date DESC, id DESC", tuple(args))


def get(patient_id: int, doc_id: int) -> dict | None:
    return one(f"SELECT {FIELDS} FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))


def file_bytes(patient_id: int, doc_id: int):
    d = one("SELECT stored_name, mime, filename FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))
    if not d:
        return None
    path = UPLOAD_DIR / str(patient_id) / d["stored_name"]
    return (path.read_bytes(), d["mime"], d["filename"]) if path.exists() else None


def update(patient_id: int, doc_id: int, changes: dict) -> dict | None:
    allowed = {
        k: v for k, v in changes.items() if k in ("title", "kind", "doc_date", "ocr_text", "shared") and v is not None
    }
    if "kind" in allowed and allowed["kind"] not in KINDS:
        allowed.pop("kind")
    if "shared" in allowed:
        allowed["shared"] = 1 if allowed["shared"] else 0
    if allowed:
        conn = get_conn()
        conn.execute(
            f"UPDATE documents SET {', '.join(k + ' = ?' for k in allowed)} WHERE id = ? AND patient_id = ?",
            (*allowed.values(), doc_id, patient_id),
        )
        conn.commit()
        conn.close()
    d = get(patient_id, doc_id)
    if d and ("ocr_text" in allowed or "kind" in allowed or "doc_date" in allowed):
        if d["kind"] in ("report", "other"):  # text fixed by the patient -> read the values again
            labs.save_from_document(patient_id, doc_id, d["ocr_text"] or "", d["doc_date"])
        else:
            labs.delete_for_document(patient_id, doc_id)
    return d


def delete(patient_id: int, doc_id: int) -> bool:
    d = one("SELECT stored_name FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))
    if not d:
        return False
    (UPLOAD_DIR / str(patient_id) / d["stored_name"]).unlink(missing_ok=True)
    labs.delete_for_document(patient_id, doc_id)
    conn = get_conn()
    conn.execute("DELETE FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))
    conn.commit()
    conn.close()
    return True
