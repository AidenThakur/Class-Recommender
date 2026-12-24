# Class Recommender

Old project that I worked on to learn about recommender systems. It scrapes key words/details from Cal Poly Humboldt major classes asks you a series of questions where it will then recommend a major, worked with claude to help clean the project up and make it look presentable from its original design


Which Cal Poly Humboldt major fits your interests? A scraper collects the course descriptions for every bachelor's major from the university catalog, and a short questionnaire ranks the majors against your answers.

This started as a class project that was not pushed at the time. The first commit holds the original code and data, sorted into folders. I updated it in December 2026, with help from an AI coding assistant.

## Dashboard

Open `docs/index.html` in a browser. No server or install is needed.

- Fifteen sliders that rerank the majors as you move them, with a degree-type filter
- A map of all majors, placed by course similarity (t-SNE)
- For any major: what drives its score, common course words, similar majors and its courses

It is plain HTML, CSS and JavaScript. After the course data changes, rebuild its data with `python src/build_dashboard.py`.

To put it online, in Settings > Pages deploy from the `main` branch, folder `/docs`.

The dashboard was added in December 2026 with help from an AI coding assistant; it was not part of the class project.

## The scraper

```bash
python src/scrape_catalog.py --sample   # quick check: 1 course page, 2 majors
python src/scrape_catalog.py            # full run
```

It works in three steps:

1. Read the programs page and keep the bachelor's majors.
2. Read the catalog's course list, 100 courses per page, with full descriptions.
3. Read each major's page for its course codes, match them to step 2, and write one CSV per major.

The site's `robots.txt` asks for 120 seconds between requests, so a full run takes several hours. Pages are cached in `data/cache/`, and a stopped run picks up where it left off.

For another catalog year, pass `--catoid`, `--programs-page` and `--courses-page`, using the numbers in that catalog's page addresses.

The saved data in `data/` came from the class version of the scraper. The current scraper replaced it in December 2026 and has been tested on stand-in pages only, not yet run against the live site.

## What changed after the class version

| | Class version | Now |
|---|---|---|
| Text representation | Raw word counts | TF-IDF |
| Similarity between majors | Sørensen-Dice | Cosine |
| Clustering linkage | Ward | Average |
| Scraping | Browser clicks through each major's courses | Plain page requests, cached and rate limited |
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
docs/   dashboard
src/    dashboard builder, scrapers, profile building, clustering, questionnaire, exploration
```
