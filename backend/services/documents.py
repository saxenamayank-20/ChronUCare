# reports & prescriptions: files go to the store in storage.py (local folder, the database, or a private R2 bucket)
# and are never served directly - only through the logged-in API.
# text is read with OCR (RapidOCR, runs offline) so it can be read and searched.
import io
import uuid
from pathlib import Path

from backend.db import get_conn, one, rows
from backend.services import labs, storage

MAX_BYTES = 10 * 1024 * 1024  # 10 MB
MAX_PDF_PAGES = 5  # only the first few pages get read, OCR is slow
KINDS = {"report": "Lab / test report", "scan": "Scan / imaging", "prescription": "Prescription", "other": "Other"}

# what the file really is, from its first bytes (not the name the browser sent)
MAGIC = [
    (b"%PDF", "application/pdf", ".pdf"),
    (b"\x89PNG", "image/png", ".png"),
    (b"\xff\xd8\xff", "image/jpeg", ".jpg"),
    (b"RIFF", "image/webp", ".webp"),
]

_ocr = None  # the OCR model is heavy, so it's only loaded the first time it's needed


class BadFile(Exception):
    pass


def sniff(data: bytes):
    for magic, mime, ext in MAGIC:
        # RIFF is also used by wav/avi, so for webp check the "WEBP" tag a few bytes in too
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
    # each result is (box, text, confidence) - drop the shaky guesses below 0.5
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
            img.thumbnail((2200, 2200))  # big phone photos just make OCR slower, not better
            text = _ocr_image(img).strip()
        return text, ("ok" if text else "empty")
    except Exception:  # a broken file shouldn't stop the upload, it just gets saved without text
        return "", "failed"


def save(
    patient_id: int, data: bytes, filename: str | None, kind: str, title: str, doc_date: str, shared: bool
) -> dict:
    # check size and real file type before doing anything heavy with it
    if len(data) > MAX_BYTES:
        raise BadFile("That file is bigger than 10 MB. Please upload a smaller photo or PDF.")
    if not data:
        raise BadFile("That file is empty.")
    mime, ext = sniff(data)
    kind = kind if kind in KINDS else "other"
    text, status = read_text(data, mime)

    stored = f"{uuid.uuid4().hex}{ext}"  # random name: nothing about the patient or the file in it
    storage.get_store().put(storage.key_for(patient_id, stored), data, mime)

    # the name the browser sent is kept only for showing/downloading, trimmed to just the file name
    try:
        with get_conn() as conn:
            doc_id = conn.insert(
                "INSERT INTO documents (patient_id, kind, title, doc_date, filename, stored_name, mime, size, "
                "ocr_text, ocr_status, shared) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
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
    except Exception:
        storage.get_store().delete(storage.key_for(patient_id, stored))  # no row -> don't leave the file behind
        raise
    if kind in ("report", "other") and text:
        labs.save_from_document(patient_id, doc_id, text, doc_date)  # lab values for My Trends
    saved = get(patient_id, doc_id)
    assert saved is not None  # just inserted
    return saved


# no stored_name here - the API never needs to tell anyone where the file sits
FIELDS = "id, kind, title, doc_date, filename, mime, size, ocr_text, ocr_status, shared, created_at"


def list_for(
    patient_id: int, kind: str | None = None, shared_only: bool = False, since: str | None = None
) -> list[dict]:
    # shared_only + since is what a doctor gets to see, depending on what the patient agreed to at booking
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


# (bytes, mime, original name) for downloading, or None if it's not this patient's or the file is gone
def file_bytes(patient_id: int, doc_id: int):
    d = one("SELECT stored_name, mime, filename FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))
    if not d:
        return None
    data = storage.get_store().get(storage.key_for(patient_id, d["stored_name"]))
    return (data, d["mime"], d["filename"]) if data is not None else None


def update(patient_id: int, doc_id: int, changes: dict) -> dict | None:
    # only these fields can be changed, and None means "leave as is"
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
            # column names come from the fixed list above, never from the request, so the f-string is safe
            f"UPDATE documents SET {', '.join(k + ' = ?' for k in allowed)} WHERE id = ? AND patient_id = ?",
            (*allowed.values(), doc_id, patient_id),
        )
        conn.commit()
        conn.close()
    d = get(patient_id, doc_id)
    # anything that changes the lab values -> redo them (or drop them if it's not a report any more)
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
    # file first, then its lab values, then the row
    storage.get_store().delete(storage.key_for(patient_id, d["stored_name"]))
    labs.delete_for_document(patient_id, doc_id)
    conn = get_conn()
    conn.execute("DELETE FROM documents WHERE id = ? AND patient_id = ?", (doc_id, patient_id))
    conn.commit()
    conn.close()
    return True
