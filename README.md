# Class Recommender

Which Cal Poly Humboldt major fits your interests? Answer 15 questions and get a ranked list and chart, scored against the course descriptions of 111 majors.

This started as a class project that was not pushed at the time. The first commit holds the original code and data, sorted into folders. I updated it in December 2026, with help from an AI coding assistant.

## What changed after the class version

| | Class version | Now |
|---|---|---|
| Text representation | Raw word counts | TF-IDF |
| Similarity between majors | Sørensen-Dice | Cosine |
| Clustering linkage | Ward | Average |
| Interaction | Pick A or B down a cluster tree | That, plus a rated questionnaire with fit scores and a chart |

## Run it

```bash
pip install -r requirements.txt
python src/recommend.py          # questionnaire, saves outputs/fit_scores.png
python src/cluster_majors.py     # similarity matrix, clusters, dendrogram
python src/explore.py            # A/B exploration (run cluster_majors.py first)
```

## How scoring works

1. All course titles and descriptions for a major are joined into one document and turned into a TF-IDF vector.
2. Each question carries a few catalog words. Your ratings weight those words into a vector of your interests (1 adds nothing, 5 adds full weight).
3. Each major is ranked by the cosine similarity between your vector and its vector.

## Limits

- A fit score measures word overlap with course descriptions. It is not a probability that you would do well in a major.
- The question keywords were chosen by hand and have not been tested against real students.
- Course data is a snapshot of the university catalog and may be out of date.

## Layout

```
data/   course descriptions (one CSV per major) and program learning outcomes
src/    scrapers, profile building, clustering, questionnaire, exploration
```
