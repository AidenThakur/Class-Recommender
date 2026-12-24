"""Scrape the Cal Poly Humboldt catalog: one CSV of course descriptions per bachelor's major.

    python src/scrape_catalog.py --sample   # quick check: 1 course page, 2 majors
    python src/scrape_catalog.py            # full run, several hours, safe to stop and resume

Downloaded pages are cached, so a rerun only requests what is missing.
"""
import argparse
import csv
import hashlib
import re
import time
from pathlib import Path
from urllib.parse import urlencode, urljoin

import requests
from bs4 import BeautifulSoup

ROOT = Path(__file__).resolve().parents[1]
BASE = "https://catalog.humboldt.edu/"
CRAWL_DELAY = 120  # seconds, from the site's robots.txt
CACHE_DIR = ROOT / "data" / "cache"

CODE = re.compile(r"\b([A-Z]{2,5})\s+(\d{1,3}[A-Z]{0,2})\b")
BACHELORS = re.compile(r"\bB\.(A|S|F\.A)\.$")
DESCRIPTION = re.compile(
    r"Units:\s*(?P<units>\d[\d.\-]*)\s*(?P<text>.*?)\s*"
    r"(?=Division:|Requisites:|Repeats:|Permission to enroll:|Grading mode:|$)"
)

_last_request = 0.0


def fetch(url):
    """Return the page's HTML from the cache, or download it after the crawl delay."""
    global _last_request
    cached = CACHE_DIR / (hashlib.sha1(url.encode()).hexdigest() + ".html")
    if cached.exists():
        return cached.read_text(encoding="utf-8")
    wait = CRAWL_DELAY - (time.time() - _last_request)
    if wait > 0:
        time.sleep(wait)
    print(f"GET {url}")
    _last_request = time.time()
    response = requests.get(url, timeout=60,
                            headers={"User-Agent": "class-recommender (student project)"})
    response.raise_for_status()
    CACHE_DIR.mkdir(parents=True, exist_ok=True)
    cached.write_text(response.text, encoding="utf-8")
    return response.text


def parse_majors(html):
    """[(name, url)] for every bachelor's program linked from the programs page."""
    majors = {}
    for link in BeautifulSoup(html, "html.parser").select('a[href*="preview_program.php"]'):
        name = " ".join(link.get_text(" ").split())
        if BACHELORS.search(name):
            majors[name] = urljoin(BASE, link["href"])
    return list(majors.items())


def parse_courses(html):
    """{course code: row} from one page of the expanded course list."""
    courses = {}
    for heading in BeautifulSoup(html, "html.parser").find_all("h3"):
        title = " ".join(heading.get_text(" ").split())
        code = CODE.match(title)
        if not code:
            continue
        block = " ".join(heading.parent.get_text(" ").split())
        found = DESCRIPTION.search(block.split(title, 1)[-1])
        if found:
            courses[" ".join(code.groups())] = {
                "title": title, "units": found["units"], "description": found["text"]}
    return courses


def parse_program_codes(html):
    """Course codes listed as part of a program."""
    codes = []
    for link in BeautifulSoup(html, "html.parser").select("li.acalog-course a"):
        found = CODE.search(" ".join(link.get_text(" ").split()))
        if found:
            codes.append(" ".join(found.groups()))
    return list(dict.fromkeys(codes))


def course_list_url(catoid, navoid, page):
    query = {"catoid": catoid, "navoid": navoid, "filter[item_type]": 3,
             "filter[only_active]": 1, "filter[3]": 1, "filter[cpage]": page,
             "expand": 1, "print": ""}
    return f"{BASE}content.php?{urlencode(query)}"


def scrape_courses(catoid, navoid, max_pages=None):
    courses, page = {}, 1
    while max_pages is None or page <= max_pages:
        found = parse_courses(fetch(course_list_url(catoid, navoid, page)))
        if not set(found) - set(courses):  # past the last page
            break
        courses.update(found)
        print(f"course page {page}: {len(courses)} courses so far")
        page += 1
    return courses


def slug(name):
    name = name.lower().replace("&", "and").replace("/", "_").replace(" ", "_")
    return re.sub(r"[:(),]", "", name)[:100]


def write_majors(out_dir, rows_by_major):
    out_dir.mkdir(parents=True, exist_ok=True)
    for old in out_dir.glob("*_descriptions.csv"):
        old.unlink()
    for name, rows in rows_by_major.items():
        with open(out_dir / f"{slug(name)}_descriptions.csv", "w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(f, fieldnames=["title", "units", "description"])
            writer.writeheader()
            writer.writerows(rows)


def main():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    # Defaults are the 2026-2027 catalog. The IDs are in the catalog's page addresses.
    parser.add_argument("--catoid", default=15, type=int, help="catalog year ID")
    parser.add_argument("--programs-page", default=2575, type=int, help="navoid of the programs list")
    parser.add_argument("--courses-page", default=2562, type=int, help="navoid of Course Descriptions")
    parser.add_argument("--sample", action="store_true", help="1 course page and 2 majors")
    parser.add_argument("--out", type=Path, help="output folder")
    args = parser.parse_args()
    out_dir = args.out or (ROOT / "outputs" / "sample" if args.sample
                           else ROOT / "data" / "course_descriptions")

    programs_url = f"{BASE}content.php?catoid={args.catoid}&navoid={args.programs_page}"
    majors = parse_majors(fetch(programs_url))
    if not majors:
        raise SystemExit("No majors found. Check --catoid and --programs-page.")
    print(f"{len(majors)} bachelor's majors")

    courses = scrape_courses(args.catoid, args.courses_page, max_pages=1 if args.sample else None)
    if not courses:
        raise SystemExit("No courses parsed. The page layout may have changed.")

    rows_by_major, empty = {}, []
    for name, url in majors[:2] if args.sample else majors:
        codes = parse_program_codes(fetch(url))
        rows = [courses[c] for c in codes if c in courses]
        print(f"{name}: {len(codes)} courses listed, {len(rows)} matched")
        if rows:
            rows_by_major[name] = rows
        else:
            empty.append(name)

    if args.sample:
        for row in list(courses.values())[:3]:
            print(row)
    elif len(rows_by_major) < len(majors) * 0.9:
        raise SystemExit(f"{len(empty)} majors matched no courses; existing data left untouched.")
    write_majors(out_dir, rows_by_major)
    print(f"Wrote {len(rows_by_major)} files to {out_dir}. No courses matched for: {empty or 'none'}")


if __name__ == "__main__":
    main()
