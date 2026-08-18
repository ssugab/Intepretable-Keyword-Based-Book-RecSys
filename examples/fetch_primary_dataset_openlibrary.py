"""
Fetch Dataset Primer dari Open Library API
==========================================

Script untuk mengambil 20-30 buku sebagai dataset primer (di luar UCSD Goodreads)
untuk validasi eksternal pada test set.

Usage:
    python fetch_primary_dataset_openlibrary.py
    python fetch_primary_dataset_openlibrary.py --isbn 9780140328721 9780439023480
    python fetch_primary_dataset_openlibrary.py --search "fantasy" --limit 10
    python fetch_primary_dataset_openlibrary.py --fresh --limit 30
    python fetch_primary_dataset_openlibrary.py --fresh --min-year 2024 --max-ratings 10

Mode --fresh: Buku rilis terbaru dengan sedikit/tanpa rating (cold-start), via Open Library Search API.
  - first_publish_year:[min_year TO *]
  - ratings_count:[* TO max_ratings]
  - language:eng (buku berbahasa Inggris; kode: eng, spa, fre, jpn, dll.)
  - sort=new (terbaru dulu)

Output: --fresh -> data/primary_dataset_openlibrary_fresh.csv (default)
        non-fresh -> data/primary_dataset_openlibrary.csv (default)
"""

import argparse
import re
import sys
import requests
import pandas as pd
from pathlib import Path

# Windows: stdout cp1252 bisa error pada karakter non-ASCII
def _safe_print(msg: str) -> None:
    try:
        print(msg)
    except UnicodeEncodeError:
        print(msg.encode("ascii", errors="replace").decode())


# Default: 25 buku beragam genre (ISBN unik)
# Kenapa default? Reproducibility (Anelli et al. 2021 - Elliot). Setiap run hasil sama.
# Opsi lain: --isbn (manual), --search (variasi; kurang reproducible)
DEFAULT_ISBN_LIST = [
    "9780140328721",   # Fantastic Mr. Fox - Roald Dahl
    "9780439023480",   # The Hunger Games
    "9780316769488",   # The Catcher in the Rye
    "9780141439518",   # Pride and Prejudice
    "9780547928227",   # The Hobbit
    "9780140283334",   # Lord of the Flies
    "9780061120084",   # To Kill a Mockingbird
    "9780141182636",   # 1984
    "9780141439600",   # Jane Eyre
    "9780143105428",   # The Great Gatsby
    "9780140449266",   # Crime and Punishment
    "9780140449143",   # Anna Karenina
    "9780385472579",   # Things Fall Apart
    "9780143034902",   # The Kite Runner
    "9780141187396",   # One Hundred Years of Solitude
    "9780451524935",   # The Time Machine
    "9780486284735",   # The Adventures of Tom Sawyer
    "9780141441146",   # Dracula
    "9780141439563",   # Wuthering Heights
    "9780140449211",   # The Idiot
    "9780140441000",   # The Stranger
    "9780141187761",   # Brave New World
    "9780140390522",   # Moby Dick
]


def fetch_book_by_isbn(isbn: str) -> dict | None:
    """Fetch metadata buku dari Open Library via ISBN."""
    url = f"https://openlibrary.org/isbn/{isbn}.json"
    try:
        r = requests.get(url, timeout=10)
        if r.status_code != 200:
            return None
        data = r.json()

        # Authors
        authors = data.get("authors", [])
        author_names = []
        for a in authors[:3]:  # Max 3 authors
            if isinstance(a, dict) and "key" in a:
                try:
                    auth_r = requests.get(f"https://openlibrary.org{a['key']}.json", timeout=5)
                    if auth_r.status_code == 200:
                        author_names.append(auth_r.json().get("name", ""))
                except Exception:
                    pass
            elif isinstance(a, str):
                author_names.append(a)
        authors_str = ", ".join(author_names) if author_names else ""

        # Description
        description = data.get("description", "")
        if isinstance(description, dict):
            description = description.get("value", description.get("description", ""))

        # Subjects (proxy genre)
        subjects = data.get("subjects", [])
        if subjects and isinstance(subjects[0], dict):
            subjects = [s.get("name", str(s)) for s in subjects[:5]]
        elif subjects:
            subjects = [str(s) for s in subjects[:5]]
        genre_str = ", ".join(subjects) if subjects else ""

        # Year
        publish_date = data.get("publish_date", "")
        if isinstance(publish_date, list):
            publish_date = publish_date[0] if publish_date else ""
        year = None
        if publish_date:
            match = re.search(r"\d{4}", str(publish_date))
            if match:
                year = int(match.group())

        # Ratings from works
        ratings_count = 0
        average_rating = None
        work_key = ""
        if data.get("works"):
            work_key = data["works"][0].get("key", "")
        if work_key:
            try:
                rat_r = requests.get(f"https://openlibrary.org{work_key}/ratings.json", timeout=5)
                if rat_r.status_code == 200:
                    rat_data = rat_r.json()
                    ratings_count = rat_data.get("summary", {}).get("count", 0)
                    average_rating = rat_data.get("summary", {}).get("average")
            except Exception:
                pass

        return {
            "isbn": isbn,
            "title": data.get("title", ""),
            "authors": authors_str,
            "description": str(description)[:500] if description else "",
            "genre_subjects": genre_str,
            "publication_year": year,
            "ratings_count": ratings_count,
            "average_rating": average_rating,
        }
    except Exception as e:
        print(f"Error fetching ISBN {isbn}: {e}")
        return None


def search_books(query: str, limit: int = 30) -> list[dict]:
    """Search books via Open Library Search API."""
    url = "https://openlibrary.org/search.json"
    r = requests.get(url, params={"q": query, "limit": limit})
    if r.status_code != 200:
        return []
    data = r.json()
    docs = data.get("docs", [])
    books = []
    seen = set()
    for d in docs:
        isbn_list = d.get("isbn", [])
        isbn = isbn_list[0] if isbn_list else None
        if not isbn or isbn in seen:
            continue
        seen.add(isbn)
        books.append({
            "isbn": isbn,
            "title": d.get("title", ""),
            "authors": ", ".join(d.get("author_name", [])),
            "description": d.get("first_sentence", [""])[0][:300] if d.get("first_sentence") else "",
            "genre_subjects": ", ".join(d.get("subject", [])[:5]),
            "publication_year": d.get("first_publish_year"),
            "ratings_count": d.get("ratings_count", 0),
            "average_rating": d.get("ratings_average"),
        })
    return books


def search_fresh_books(
    min_year: int = 2023,
    max_ratings: int = 50,
    limit: int = 30,
    subject: str | None = None,
    language: str = "eng",
) -> list[dict]:
    """
    Fetch buku fresh (rilis terbaru) dengan sedikit/tanpa rating (cold-start).

    Menggunakan Open Library Search API dengan Solr query:
    - first_publish_year:[min_year TO *]  → buku rilis sejak tahun X
    - ratings_count:[* TO max_ratings]   → rating sedikit atau nol
    - language:eng                       → buku berbahasa Inggris (kode ISO/MARC)
    - sort=new                            → urutkan terbaru dulu

    Language codes (Open Library): eng=English, spa=Spanish, fre=French, jpn=Japanese, dll.
    Reference: https://openlibrary.org/search/howto
    """
    url = "https://openlibrary.org/search.json"
    # Solr query: tahun terbaru, rating sedikit, bahasa Inggris
    q_parts = [
        f"first_publish_year:[{min_year} TO *]",
        f"ratings_count:[* TO {max_ratings}]",
        f"language:{language}",
    ]
    if subject:
        q_parts.append(f'subject:"{subject}"')
    q = " ".join(q_parts)

    # fields=* ensures isbn, ratings_count, subject returned (tanpa ini bisa kosong)
    params: dict = {
        "q": q,
        "limit": limit,
        "sort": "new",
        "fields": "key,title,author_name,first_sentence,subject,first_publish_year,ratings_count,ratings_average,isbn",
    }
    r = requests.get(url, params=params, timeout=15)
    if r.status_code != 200:
        print(f"  API error: {r.status_code}")
        return []

    data = r.json()
    docs = data.get("docs", [])
    books = []
    seen = set()
    for d in docs:
        isbn_list = d.get("isbn", [])
        # ISBN atau work key (ol_OL123W) sebagai ID fallback bila buku tanpa ISBN
        book_id = isbn_list[0] if isbn_list else None
        if not book_id:
            key = d.get("key", "")
            if key:
                book_id = key.replace("/works/", "ol_").replace("/", "_")
        if not book_id or book_id in seen:
            continue
        seen.add(book_id)
        books.append({
            "isbn": book_id,
            "title": d.get("title", ""),
            "authors": ", ".join(d.get("author_name", [])),
            "description": d.get("first_sentence", [""])[0][:300] if d.get("first_sentence") else "",
            "genre_subjects": ", ".join(d.get("subject", [])[:5]),
            "publication_year": d.get("first_publish_year"),
            "ratings_count": d.get("ratings_count", 0),
            "average_rating": d.get("ratings_average"),
        })
    return books


def main():
    parser = argparse.ArgumentParser(
        description="Fetch primary dataset from Open Library",
        epilog=(
            "Default: 25 buku fixed ISBN (reproducible).\n"
            "--fresh: buku rilis terbaru & sedikit rating (cold-start).\n"
            "--isbn: pilih manual. --search: variasi (kurang reproducible)."
        ),
    )
    parser.add_argument("--isbn", nargs="+", help="List of ISBNs to fetch (manual pilih buku)")
    parser.add_argument("--search", type=str, help="Search query (e.g., 'fantasy') - hasil bisa beda tiap run")
    parser.add_argument(
        "--fresh",
        action="store_true",
        help="Fetch buku fresh (rilis terbaru) dengan sedikit/tanpa rating (cold-start) via Search API",
    )
    parser.add_argument(
        "--min-year",
        type=int,
        default=2023,
        help="Tahun minimum untuk --fresh (default 2023)",
    )
    parser.add_argument(
        "--max-ratings",
        type=int,
        default=50,
        help="Maksimal ratings_count untuk --fresh, 0–50 = buku sedikit/nol rating (default 50)",
    )
    parser.add_argument(
        "--subject",
        type=str,
        default=None,
        help="Filter subjek/genre untuk --fresh (opsional)",
    )
    parser.add_argument(
        "--language",
        type=str,
        default="eng",
        help="Kode bahasa untuk --fresh: eng (English), spa, fre, jpn, dll. (default eng)",
    )
    parser.add_argument("--limit", type=int, default=25, help="Limit for search (default 25)")
    parser.add_argument("--output", type=str, default=None, help="Path output CSV (default beda untuk --fresh vs non-fresh)")
    args = parser.parse_args()

    # Default output: fresh -> _fresh.csv supaya tidak menimpa dataset default
    if args.output is None:
        args.output = "data/primary_dataset_openlibrary_fresh.csv" if args.fresh else "data/primary_dataset_openlibrary.csv"

    results = []

    if args.fresh:
        print(f"Fetching buku fresh (year>={args.min_year}, ratings<={args.max_ratings}, language={args.language}, limit={args.limit})...")
        results = search_fresh_books(
            min_year=args.min_year,
            max_ratings=args.max_ratings,
            limit=args.limit,
            subject=args.subject,
            language=args.language,
        )
        for b in results:
            rc = b.get("ratings_count", 0) or 0
            yr = b.get("publication_year", "?")
            _safe_print(f"  [OK] {b['title']} ({yr}, {rc} ratings)")
    elif args.isbn:
        print(f"Fetching {len(args.isbn)} books by ISBN...")
        for isbn in args.isbn:
            book = fetch_book_by_isbn(isbn)
            if book:
                results.append(book)
                _safe_print(f"  [OK] {book['title']}")
            else:
                print(f"  [X] ISBN {isbn} not found")
    elif args.search:
        print(f"Searching for '{args.search}' (limit={args.limit})...")
        results = search_books(args.search, args.limit)
        for b in results:
            _safe_print(f"  [OK] {b['title']} (ISBN: {b['isbn']})")
    else:
        print(f"Fetching {len(DEFAULT_ISBN_LIST)} default books...")
        seen_isbn = set()
        for isbn in DEFAULT_ISBN_LIST:
            if isbn in seen_isbn:
                continue
            seen_isbn.add(isbn)
            book = fetch_book_by_isbn(isbn)
            if book:
                results.append(book)
                _safe_print(f"  [OK] {book['title']}")
            else:
                print(f"  [X] ISBN {isbn} not found")

    if not results:
        print("\n[ERROR] No books fetched. Check ISBN or search query.")
        return

    df = pd.DataFrame(results)
    out_path = Path(args.output).resolve()
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False, encoding="utf-8")
    print(f"\n[OK] Saved {len(df)} books to {out_path}")
    print(f"   Columns: {list(df.columns)}")


if __name__ == "__main__":
    main()
