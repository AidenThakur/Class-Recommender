"""Shared loading and vectorising: one TF-IDF profile per major."""
from pathlib import Path

import pandas as pd
from sklearn.feature_extraction.text import ENGLISH_STOP_WORDS, TfidfVectorizer

ROOT = Path(__file__).resolve().parents[1]
DATA_DIR = ROOT / "data" / "course_descriptions"
OUTPUT_DIR = ROOT / "outputs"

# Catalog filler that says nothing about a subject
EXTRA_STOP_WORDS = {"course", "courses", "major", "program", "students", "student", "also"}
ACRONYMS = {"Rn": "RN", "Bsn": "BSN", "Itep": "ITEP"}


def major_name(path):
    name = path.stem.replace("_descriptions", "").replace("___", "_-_").replace("_", " ")
    degree = name.split()[-1].upper()
    words = [ACRONYMS.get(w.title(), w.title()) for w in name.split()[:-1]]
    return " ".join(words + [degree])


def load_majors():
    """Return (names, texts), with all course titles and descriptions joined per major."""
    names, texts = [], []
    for path in sorted(DATA_DIR.glob("*.csv")):
        df = pd.read_csv(path)
        parts = df["title"].fillna("") + " " + df["description"].fillna("")
        names.append(major_name(path))
        texts.append(" ".join(parts))
    if not names:
        raise SystemExit(f"No course files found in {DATA_DIR}")
    return names, texts


def build_profiles(texts):
    """Fit TF-IDF on the majors. Returns the vectorizer and a (majors x words) matrix."""
    vectorizer = TfidfVectorizer(
        stop_words=list(ENGLISH_STOP_WORDS | EXTRA_STOP_WORDS),
        token_pattern=r"(?u)\b[a-zA-Z][a-zA-Z]+\b",  # words only, no course numbers
        sublinear_tf=True,
        min_df=2,
    )
    return vectorizer, vectorizer.fit_transform(texts)
