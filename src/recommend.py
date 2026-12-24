"""Ask about interests, score the answers against every major, and chart the best fits.

    python src/recommend.py                      # answer the questions
    python src/recommend.py --answers 5,5,1,...  # skip the prompts
"""
import argparse

import matplotlib.pyplot as plt
import numpy as np
import seaborn as sns
from sklearn.metrics.pairwise import cosine_similarity

from common import OUTPUT_DIR, build_profiles, load_majors
from questions import QUESTIONS


def ask():
    print("Rate how much you would enjoy each one, from 1 (not at all) to 5 (a lot).\n")
    ratings = []
    for number, (question, _) in enumerate(QUESTIONS, 1):
        while True:
            reply = input(f"{number:2}/{len(QUESTIONS)}  {question}: ").strip()
            if reply in {"1", "2", "3", "4", "5"}:
                ratings.append(int(reply))
                break
            print("Please type a number from 1 to 5.")
    return ratings


def score(ratings, vectorizer, profiles):
    """Cosine similarity between the user's interest vector and each major.

    A rating of 1 adds nothing; 5 adds the question's words at full weight.
    """
    if len(ratings) != len(QUESTIONS) or any(r < 1 or r > 5 for r in ratings):
        raise ValueError(f"Need {len(QUESTIONS)} ratings from 1 to 5")
    question_vectors = vectorizer.transform([words for _, words in QUESTIONS])
    weights = (np.array(ratings) - 1) / 4
    user_vector = weights @ question_vectors.toarray()
    return cosine_similarity(user_vector.reshape(1, -1), profiles)[0]


def plot(names, scores, top):
    order = np.argsort(-scores)[:top]
    plt.figure(figsize=(12, 0.5 * top + 1.5))
    sns.barplot(x=scores[order], y=[names[i] for i in order], color="#2f6f4e")
    plt.title(f"Your top {top} majors")
    plt.xlabel("Profile fit (cosine similarity, 0 to 1)")
    plt.ylabel("")
    plt.tight_layout()
    OUTPUT_DIR.mkdir(exist_ok=True)
    path = OUTPUT_DIR / "fit_scores.png"
    plt.savefig(path, dpi=150)
    plt.close()
    return path


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--answers", help=f"{len(QUESTIONS)} comma-separated ratings, 1 to 5")
    parser.add_argument("--top", type=int, default=10)
    args = parser.parse_args()

    names, texts = load_majors()
    vectorizer, profiles = build_profiles(texts)
    ratings = [int(v) for v in args.answers.split(",")] if args.answers else ask()
    scores = score(ratings, vectorizer, profiles)

    if scores.max() == 0:
        print("\nEvery answer was 1, so there is nothing to match on.")
        return
    print("\nBest fits:")
    for i in np.argsort(-scores)[: args.top]:
        print(f"  {scores[i]:.3f}  {names[i]}")
    print(f"\nChart saved to {plot(names, scores, args.top)}")


if __name__ == "__main__":
    main()
