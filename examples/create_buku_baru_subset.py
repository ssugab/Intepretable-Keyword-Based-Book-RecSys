"""
Script untuk Membuat Subset BUKU BARU (Rating Sedikit) - SEBELUM K-CORE
========================================================================

PENTING: Buku baru = buku dengan ratings_count < threshold, dihitung dari
         interaksi SEBELUM k-core filtering diterapkan.

INPUT (RAW dari data/UCSD/):
- goodreads_books.json        (raw books)
- goodreads_interactions.csv  (raw interactions, SEBELUM k-core)

OUTPUT (ke data/subset/):
- goodreads_books_buku_baru.json  (metadata buku dengan rating sedikit)
- buku_baru_statistics.json       (laporan)

FLOW:
1. Hitung ratings_count per book dari interactions RAW (tanpa filter k-core)
2. Filter: books dengan ratings_count < max_ratings (default 5, mirror 5-core: 0–4 ratings)
3. Stream raw books, ekstrak metadata (filter language_code='eng', termasuk ratings_count=0)
4. Simpan dengan ratings_count di-overwrite oleh hitungan aktual

USAGE:
    # Dari folder project root
    python examples/create_buku_baru_subset.py

    # Dengan custom path
    python examples/create_buku_baru_subset.py --interactions-file data/UCSD/goodreads_interactions.csv
"""

import os
import json
import argparse
import pandas as pd
from pathlib import Path
from collections import Counter
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)


def resolve_path(relative_path: str, base_dir: str = PROJECT_ROOT) -> str:
    if os.path.isabs(relative_path):
        return relative_path
    return os.path.normpath(os.path.join(base_dir, relative_path))


def create_buku_baru_subset(
    books_file: str = "data/UCSD/goodreads_books.json",
    interactions_file: str = "data/UCSD/goodreads_interactions.csv",
    output_dir: str = "data/subset/",
    max_ratings: int = 5,
    language_filter: str = "eng",
    chunk_size: int = 500_000,
    verbose: bool = True,
    max_books=None,
) -> dict:
    """
    Ekstrak buku dengan ratings_count < max_ratings dari data RAW (SEBELUM k-core).
    PENTING: Gunakan data/UCSD (raw), BUKAN dari subset k-core.

    Parameter
    ---------
    max_books : int atau None
        Jika diisi bilangan bulat, batasi maksimal jumlah buku baru yang disimpan
        ke file output (berguna untuk mengontrol ukuran file subset). Jika None,
        simpan semua buku yang memenuhi kriteria.
    """
    books_file = resolve_path(books_file)
    interactions_file = resolve_path(interactions_file)
    output_dir = resolve_path(output_dir)
    os.makedirs(output_dir, exist_ok=True)

    if verbose:
        print("=" * 70)
        print("📚 CREATING BUKU BARU SUBSET (Rating Sedikit - DARI DATA RAW)")
        print("=" * 70)
        print(f"\n   Max ratings threshold: < {max_ratings}")
        print(f"   Books file (RAW): {books_file}")
        print(f"   Interactions file (RAW): {interactions_file}")

    if not os.path.exists(books_file):
        raise FileNotFoundError(
            f"Books file not found: {books_file}\n"
            "Pastikan data/UCSD/goodreads_books.json tersedia (data raw)."
        )

    # Step 1: Count ratings per book dari interactions RAW (SEBELUM k-core)
    # Tidak filter by book_ids dulu - hitung SEMUA buku di interactions
    if not os.path.exists(interactions_file):
        raise FileNotFoundError(
            f"Interactions file not found: {interactions_file}\n"
            "Untuk buku baru SEBELUM k-core, diperlukan file interaksi raw."
        )

    if verbose:
        print(f"\n   Step 1: Counting ratings per book from RAW interactions...")
    book_rating_counts = Counter()
    total_read = 0

    for chunk in pd.read_csv(interactions_file, chunksize=chunk_size):
        total_read += len(chunk)
        chunk['book_id'] = chunk['book_id'].astype(str)
        if 'rating' in chunk.columns:
            chunk = chunk[(chunk['rating'] >= 1) & (chunk['rating'] <= 5)]
        for bid, cnt in chunk['book_id'].value_counts().items():
            book_rating_counts[bid] += int(cnt)
        if verbose and total_read % 5_000_000 == 0 and total_read > 0:
            print(f"      Processed {total_read:,} interactions...")

    # Step 2: Filter buku dengan ratings_count < max_ratings (termasuk 0: buku tanpa interaksi)
    buku_baru_ids = {bid for bid, cnt in book_rating_counts.items() if cnt < max_ratings}
    if verbose:
        print(f"\n   Step 2: Found {len(buku_baru_ids):,} books with 1 <= ratings_count < {max_ratings}")

    # Step 3: Stream raw books (language_code='eng'), termasuk ratings_count=0
    if verbose:
        print(f"\n   Step 3: Extracting metadata from RAW books (language={language_filter})...")
    output_file = os.path.join(output_dir, "goodreads_books_buku_baru.json")
    written = 0
    input_is_gzip = books_file.endswith('.gz')
    input_func = __import__('gzip').open if input_is_gzip else open
    input_mode = 'rt' if input_is_gzip else 'r'

    with input_func(books_file, input_mode, encoding='utf-8') as fin, \
         open(output_file, 'w', encoding='utf-8') as outfile:
        for line in fin:
            try:
                book = json.loads(line.strip())
                bid = str(book.get('book_id', ''))
                if not bid:
                    continue
                if language_filter and book.get('language_code') != language_filter:
                    continue
                # Include: ratings_count 1..max_ratings-1 ATAU 0 (tidak ada di interactions)
                actual_count = book_rating_counts.get(bid, 0)
                if actual_count >= max_ratings:
                    continue
                book['ratings_count_actual'] = actual_count
                book['ratings_count'] = actual_count  # Overwrite! Agar downstream pakai nilai benar
                outfile.write(json.dumps(book) + '\n')
                written += 1
                # Batasi maksimal jumlah buku yang disimpan (jika diminta)
                if max_books is not None and written >= max_books:
                    if verbose:
                        print(f"\n   ⚠️ max_books tercapai ({max_books}). Menghentikan penulisan lebih awal.")
                    break
            except json.JSONDecodeError:
                continue

    # Stats
    stats = {
        'max_ratings_threshold': max_ratings,
        'max_books': max_books,
        'total_books_in_interactions': len(book_rating_counts),
        'buku_baru_count': len(buku_baru_ids),
        'buku_baru_saved': written,
        'total_interactions_read': total_read,
        'rating_distribution': dict(book_rating_counts.most_common(20))
    }
    stats_file = os.path.join(output_dir, "buku_baru_statistics.json")
    with open(stats_file, 'w', encoding='utf-8') as f:
        json.dump(stats, f, indent=2)

    if verbose:
        print(f"\n   ✅ Saved {written:,} books to: {os.path.basename(output_file)}")
        print(f"   ✅ Statistics: {os.path.basename(stats_file)}")
        print("=" * 70)

    return {'output_file': output_file, 'stats': stats, 'buku_baru_ids': buku_baru_ids}


def main():
    parser = argparse.ArgumentParser(description="Create buku baru subset (before k-core)")
    default_ucsd = resolve_path("data/UCSD/goodreads_interactions.csv")
    parser.add_argument("--books-file", default=resolve_path("data/UCSD/goodreads_books.json"),
                        help="RAW books dari data/UCSD (bukan subset k-core)")
    parser.add_argument("--interactions-file", default=default_ucsd)
    parser.add_argument("--output-dir", default="data/subset/")
    parser.add_argument("--max-ratings", type=int, default=5,
                        help="Books with ratings_count < this (default: 5, mirror 5-core: 0-4 ratings)")
    parser.add_argument("--language-filter", default="eng")
    parser.add_argument(
        "--max-books",
        type=int,
        default=None,
        help="Opsional: batasi maksimal jumlah buku baru yang disimpan (untuk mengontrol ukuran file).",
    )
    args = parser.parse_args()

    create_buku_baru_subset(
        books_file=args.books_file,
        interactions_file=args.interactions_file,
        output_dir=args.output_dir,
        max_ratings=args.max_ratings,
        language_filter=args.language_filter,
        max_books=args.max_books,
    )


if __name__ == "__main__":
    main()
