"""Precompute everything the dashboard needs and write docs/data.js.

The browser never sees the full TF-IDF matrix. It gets each question's dot product with
each major, and the question-to-question dot products, which is enough to reproduce the
cosine similarity used in recommend.py.

    python src/build_dashboard.py
"""
import json

import numpy as np
import pandas as pd
from sklearn.manifold import TSNE
from sklearn.metrics.pairwise import cosine_similarity

from common import DATA_DIR, ROOT, build_profiles, load_majors, major_name
from questions import QUESTIONS


def main():
    names, texts = load_majors()
    vectorizer, profiles = build_profiles(texts)
    words = vectorizer.get_feature_names_out()
    questions = vectorizer.transform([w for _, w in QUESTIONS])

    similarity = cosine_similarity(profiles)
    distance = np.clip(1 - similarity, 0, None)
    np.fill_diagonal(distance, 0)
    xy = TSNE(metric="precomputed", init="random", perplexity=15,
              random_state=0).fit_transform(distance)
    xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))
    # Nudge apart dots that would sit on top of each other.
    for _ in range(60):
        gap = xy[:, None, :] - xy[None, :, :]
        length = np.linalg.norm(gap, axis=2)
        np.fill_diagonal(length, 1)
        push = np.clip(0.022 - length, 0, None) / np.maximum(length, 1e-6)
        np.fill_diagonal(push, 0)
        xy += 0.25 * (gap * push[:, :, None]).sum(1)
    xy = (xy - xy.min(0)) / (xy.max(0) - xy.min(0))

    paths = sorted(DATA_DIR.glob("*.csv"))
    assert [major_name(p) for p in paths] == names

    majors = []
    for i, name in enumerate(names):
        row = profiles[i].toarray()[0]
        nearest = [int(j) for j in np.argsort(-similarity[i]) if j != i][:5]
        titles = pd.read_csv(paths[i])["title"].dropna().drop_duplicates().tolist()
        majors.append({
            "name": name,
            "x": round(float(xy[i, 0]), 4),
            "y": round(float(xy[i, 1]), 4),
            "words": [words[j] for j in np.argsort(-row)[:10]],
            "near": [[j, round(float(similarity[i, j]), 3)] for j in nearest],
            "courses": titles,
        })

    data = {
        "questions": [q for q, _ in QUESTIONS],
        "dots": np.round((questions @ profiles.T).toarray(), 6).tolist(),
        "gram": np.round((questions @ questions.T).toarray(), 6).tolist(),
        "majors": majors,
    }
    out = ROOT / "docs" / "data.js"
    out.parent.mkdir(exist_ok=True)
    out.write_text("window.DATA = " + json.dumps(data, separators=(",", ":")) + ";\n",
                   encoding="utf-8")
    print(f"Wrote {out} ({out.stat().st_size // 1024} KB, {len(names)} majors)")


if __name__ == "__main__":
    main()
