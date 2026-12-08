# run once after putting PDFs / txt files in backend/data/kb
#   python scripts/build_index.py
import pickle
import sys
from pathlib import Path

import pdfplumber
from sklearn.feature_extraction.text import TfidfVectorizer

ROOT = Path(__file__).resolve().parent.parent
KB = ROOT / "backend" / "data" / "kb"
OUT = ROOT / "backend" / "data" / "index" / "tfidf.pkl"

# files we never index: pirated copies, and the old app's own notes (not published sources)
SKIP = ["z-library", "z-lib", "1lib", "chronucleai_"]

CHUNK_WORDS = 300
OVERLAP = 50


def chunk(words, source, page):
    step = CHUNK_WORDS - OVERLAP
    for i in range(0, max(len(words), 1), step):
        piece = words[i : i + CHUNK_WORDS]
        if len(piece) >= 30:  # skip tiny leftovers
            yield {"text": " ".join(piece), "source": source, "page": page}


def page_text(pg) -> str:
    """two-column pages read straight across mix the columns' lines together, which makes
    unreadable sentences. find the gap between the columns (the x position fewest words cross,
    searched in the middle of the page); if there is one, read the left column, then the right."""
    words = pg.extract_words()
    if len(words) > 80:
        best_x, best_cross = None, len(words)
        for k in range(35, 66):  # 35%..65% of the page width
            x = pg.width * k / 100
            cross = sum(w["x0"] < x < w["x1"] for w in words)
            if cross < best_cross:
                best_x, best_cross = x, cross
        left = sum(w["x1"] <= best_x for w in words)
        right = sum(w["x0"] >= best_x for w in words)
        if best_cross <= 0.02 * len(words) and min(left, right) > 0.25 * len(words):
            halves = [pg.crop((0, 0, best_x, pg.height)), pg.crop((best_x, 0, pg.width, pg.height))]
            return "\n".join(h.extract_text() or "" for h in halves)
    return pg.extract_text() or ""


def read_kb():
    chunks: list[dict] = []
    for f in sorted(KB.iterdir()):
        before = len(chunks)
        if any(k in f.name.lower() for k in SKIP):
            print(f"{f.name}: skipped")
            continue
        if f.suffix.lower() == ".pdf":
            with pdfplumber.open(f) as pdf:
                for n, pg in enumerate(pdf.pages, start=1):
                    words = page_text(pg).split()
                    chunks += list(chunk(words, f.name, n))
        elif f.suffix.lower() in (".txt", ".md"):
            words = f.read_text(encoding="utf-8", errors="ignore").split()
            chunks += list(chunk(words, f.name, None))
        else:
            continue
        got = len(chunks) - before
        print(f"{f.name}: {got} chunks" + ("   <-- no text found, scanned PDF? replace it" if got == 0 else ""))
    return chunks


def main():
    KB.mkdir(parents=True, exist_ok=True)
    chunks = read_kb()
    if not chunks:
        print("No usable files in backend/data/kb. Add PDFs or .txt files and run again.")
        sys.exit(1)
    # max_df drops words that appear almost everywhere (like "patients"), so they don't drown real matches
    vec = TfidfVectorizer(
        stop_words="english", sublinear_tf=True, max_df=0.5, token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b"
    )
    matrix = vec.fit_transform([c["text"] for c in chunks])
    OUT.parent.mkdir(parents=True, exist_ok=True)
    with open(OUT, "wb") as f:
        pickle.dump({"vectorizer": vec, "matrix": matrix, "chunks": chunks}, f)
    print(f"Saved index with {len(chunks)} chunks to {OUT.relative_to(ROOT)}")


if __name__ == "__main__":
    main()
