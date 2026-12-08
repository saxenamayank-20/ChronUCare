# lab values for "My Trends": read from the text of uploaded reports (OCR), or typed in by the patient.
# only common IBD tests. "usual range" is a typical adult range - every lab prints its own, so the app only
# ever says "above / below the usual range, ask your doctor", never what it means.
import re

from backend.db import get_conn, rows

# key -> name, unit, usual (low, high), aliases found in reports, sane (min, max) to drop OCR garbage
TESTS = {
    "hb": ("Haemoglobin", "g/dL", (12, 17), [r"ha?emoglobin", r"\bhb\b", r"\bhgb\b"], (3, 25)),
    "crp": ("CRP", "mg/L", (0, 5), [r"c\s*-?\s*reactive\s+protein", r"\bcrp\b"], (0, 500)),
    "calprotectin": ("Faecal calprotectin", "µg/g", (0, 50), [r"calprotectin"], (0, 6000)),
    "esr": ("ESR", "mm/hr", (0, 20), [r"\besr\b", r"erythrocyte\s+sedimentation"], (0, 200)),
    "wbc": (
        "WBC",
        "×10³/µL",
        (4, 11),
        [r"\bwbc\b", r"\btlc\b", r"total\s+leu[ck]ocyte\s+count", r"white\s+blood\s+cell"],
        (0.5, 100),
    ),
    "platelets": ("Platelets", "×10³/µL", (150, 450), [r"platelets?(\s+count)?", r"\bplt\b"], (10, 2000)),
    "albumin": ("Albumin", "g/dL", (3.5, 5.0), [r"\balbumin\b"], (1, 7)),
    "ferritin": ("Ferritin", "ng/mL", (30, 300), [r"ferritin"], (1, 5000)),
    "vitd": (
        "Vitamin D",
        "ng/mL",
        (30, 100),
        [r"vitamin\s*d\d?", r"\bvit\.?\s*d\d?\b", r"25\s*-?\s*\(?oh\)?\s*d?"],
        (1, 200),
    ),
    "b12": (
        "Vitamin B12",
        "pg/mL",
        (200, 900),
        [r"(vitamin|vit\.?)\s*b\s*-?\s*12", r"cobalamin", r"\bb12\b"],
        (50, 5000),
    ),
}
# a number like 13 or 13.2, but never starting in the middle of another number
NUM = re.compile(r"(?<![\d.])(\d{1,6}(?:\.\d+)?)")


# labs print the same test in different units - bring everything to the unit in TESTS.
# the cut-offs are just "too big/small to be in our unit", so it's a guess, but a safe one
def _normalise(test: str, v: float) -> float:
    if test == "hb" and v > 30:  # g/L -> g/dL
        v /= 10
    if test in ("wbc", "platelets") and v > 1000:  # per µL -> ×10³/µL
        v /= 1000
    if test == "platelets" and v < 10:  # "2.5 lakhs" -> 250
        v *= 100
    if test == "albumin" and v > 10:  # g/L -> g/dL
        v /= 10
    return round(v, 2)


def extract(text: str) -> dict:
    """{test: value} - the first number after the test's name on the same line, or (OCR often splits table
    cells onto separate lines) the number that starts the next line"""
    found = {}
    lines = (text or "").splitlines()
    for i, line in enumerate(lines):
        low = line.lower()
        for key, (_, _, _, aliases, (lo, hi)) in TESTS.items():
            if key in found:  # first hit wins, a report can mention a test twice
                continue
            ends = [m.end() for a in aliases for m in re.finditer(a, low)]
            if not ends:
                continue
            # look after the last bit of the name that matched, so the 25 in "vitamin d (25-oh) 32" isn't the value
            m = NUM.search(low, max(ends))
            if not m and i + 1 < len(lines):
                m = re.match(r"\s*(\d{1,6}(?:\.\d+)?)", lines[i + 1])
            if not m:
                continue
            v = _normalise(key, float(m.group(1)))
            if lo <= v <= hi:  # outside the sane range it's probably a misread or a date, so skip it
                found[key] = v
    return found


def save_from_document(patient_id: int, document_id: int, text: str, date: str) -> int:
    values = extract(text)
    # wipe the old OCR values for this file first, so re-reading after an edit doesn't pile up duplicates.
    # values the patient typed by hand are left alone
    conn = get_conn()
    conn.execute(
        "DELETE FROM lab_values WHERE patient_id = ? AND document_id = ? AND source = 'ocr'", (patient_id, document_id)
    )
    for test, v in values.items():
        conn.execute(
            "INSERT INTO lab_values (patient_id, document_id, test, value, date, source) VALUES (?, ?, ?, ?, ?, 'ocr')",
            (patient_id, document_id, test, v, date),
        )
    conn.commit()
    conn.close()
    return len(values)  # how many tests were found


# patient typing a value in. same sanity range as OCR, so a typo like 130 for hb gets caught
def add_manual(patient_id: int, test: str, value: float, date: str):
    if test not in TESTS:
        raise ValueError("Unknown test.")
    lo, hi = TESTS[test][4]
    if not lo <= value <= hi:
        raise ValueError(f"That value looks wrong for {TESTS[test][0]} ({TESTS[test][1]}).")
    conn = get_conn()
    conn.execute(
        "INSERT INTO lab_values (patient_id, document_id, test, value, date, source) "
        "VALUES (?, NULL, ?, ?, ?, 'manual')",
        (patient_id, test, value, date),
    )
    conn.commit()
    conn.close()


# patient_id in the WHERE so nobody can delete someone else's value by guessing ids
def delete(patient_id: int, value_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM lab_values WHERE id = ? AND patient_id = ?", (value_id, patient_id))
    conn.commit()
    conn.close()


# when a document is deleted (or is no longer a report), its values go too
def delete_for_document(patient_id: int, document_id: int):
    conn = get_conn()
    conn.execute("DELETE FROM lab_values WHERE patient_id = ? AND document_id = ?", (patient_id, document_id))
    conn.commit()
    conn.close()


def values(patient_id: int, since: str | None = None, shared_docs_only: bool = False) -> list[dict]:
    # LEFT JOIN because typed-in values have no document
    sql = (
        "SELECT l.id, l.test, l.value, l.date, l.source, l.document_id FROM lab_values l "
        "LEFT JOIN documents d ON d.id = l.document_id WHERE l.patient_id = ?"
    )
    args: list[object] = [patient_id]
    if since:
        sql, args = sql + " AND l.date >= ?", args + [since]
    if shared_docs_only:  # doctor view: values from documents the patient marked shared, or typed in by them
        sql += " AND (l.document_id IS NULL OR d.shared = 1)"
    return rows(sql + " ORDER BY l.date, l.id", tuple(args))


# names, units and usual ranges for the frontend charts
def meta() -> dict:
    return {k: {"name": v[0], "unit": v[1], "low": v[2][0], "high": v[2][1]} for k, v in TESTS.items()}
