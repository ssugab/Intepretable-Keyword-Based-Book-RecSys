"""
Script untuk Membuat Subset Dataset UCSD - VERSI IMPROVED
===========================================================

Perbaikan dari versi original untuk mengatasi keterbatasan metodologis:

1. ✅ Random Sampling (bukan sequential) - mengatasi bias distribusi popularitas
2. ✅ Min Rating Filter per buku & per user - mengurangi sparsity
3. ✅ Validasi Statistik - dokumentasi karakteristik subset
4. ✅ Filter berdasarkan popularitas (opsional) - kontrol distribusi

Dataset UCSD Goodreads sangat besar (~2.3M buku, ~229M interactions).
Script ini membantu membuat subset representatif untuk eksperimen.
"""

import os
import gzip
import json
import argparse
import pandas as pd
import numpy as np
from typing import Optional, Set, Dict, List
from collections import Counter
from pathlib import Path

# Get script directory untuk resolve path relative
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)

def resolve_path(relative_path: str, base_dir: str = PROJECT_ROOT) -> str:
    """Resolve path relative ke absolute path."""
    if os.path.isabs(relative_path):
        return relative_path
    return os.path.normpath(os.path.join(base_dir, relative_path))


def create_books_subset_improved(
    input_file: str = "../data/UCSD/goodreads_books.json",
    output_file: str = "../data/UCSD/goodreads_books_subset_improved.json",
    max_books: int = 10000,
    language_filter: Optional[str] = "eng",
    min_ratings_count: int = 10,
    random_seed: int = 42,
    use_random_sampling: bool = True
):
    """
    Buat subset buku dengan perbaikan metodologis.
    
    PERBAIKAN:
    - Random sampling (bukan sequential) untuk mengurangi bias
    - Filter min_ratings_count untuk mengurangi sparsity
    - Random seed untuk reproducibility
    
    Parameters:
    -----------
    input_file : str
        Path ke file books JSON UCSD
    output_file : str
        Path untuk output subset
    max_books : int
        Maksimal jumlah buku dalam subset
    language_filter : str, optional
        Filter bahasa (misal: "eng" untuk English)
    min_ratings_count : int
        Minimum ratings_count untuk buku (default: 10)
    random_seed : int
        Seed untuk random sampling (default: 42)
    use_random_sampling : bool
        True = random sampling, False = sequential (untuk backward compatibility)
    """
    input_file = resolve_path(input_file)
    output_file = resolve_path(output_file)
    
    print(f"📖 Membuat subset books (IMPROVED) dari {input_file}...")
    print(f"   Target: {max_books} buku")
    if language_filter:
        print(f"   Filter bahasa: {language_filter}")
    print(f"   Min ratings_count: {min_ratings_count}")
    print(f"   Sampling method: {'Random' if use_random_sampling else 'Sequential'}")
    
    # Set random seed untuk reproducibility
    np.random.seed(random_seed)
    
    # Buat folder output jika belum ada
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    # Auto-detect format
    input_is_gzip = input_file.endswith('.gz')
    output_is_gzip = output_file.endswith('.gz')
    
    # Cek file input
    found_file = None
    if os.path.exists(input_file):
        found_file = input_file
    else:
        alt_file = input_file + '.gz' if not input_is_gzip else input_file.replace('.gz', '')
        if os.path.exists(alt_file):
            found_file = alt_file
            input_is_gzip = alt_file.endswith('.gz')
        else:
            raise FileNotFoundError(f"File tidak ditemukan: {input_file}")
    
    input_file = found_file
    
    # Pastikan output format konsisten
    if output_is_gzip != input_is_gzip:
        if input_is_gzip and not output_is_gzip:
            output_file = output_file + '.gz'
            output_is_gzip = True
        elif not input_is_gzip and output_is_gzip:
            output_file = output_file.replace('.gz', '')
            output_is_gzip = False
    
    # Baca semua buku yang memenuhi kriteria (dalam memory jika feasible)
    eligible_books = []
    input_func = gzip.open if input_is_gzip else open
    input_mode = 'rt' if input_is_gzip else 'r'
    
    print(f"   Membaca dan memfilter buku...")
    with input_func(input_file, input_mode, encoding='utf-8') as infile:
        for line_num, line in enumerate(infile, 1):
            try:
                book = json.loads(line.strip())
                
                # Filter bahasa
                if language_filter:
                    if book.get('language_code') != language_filter:
                        continue
                
                # Filter min ratings_count
                ratings_count = book.get('ratings_count', 0)
                try:
                    ratings_count = int(ratings_count) if isinstance(ratings_count, str) else int(ratings_count)
                except (ValueError, TypeError):
                    ratings_count = 0
                
                if ratings_count < min_ratings_count:
                    continue
                
                eligible_books.append(book)
                
                if line_num % 100000 == 0:
                    print(f"      Diproses {line_num:,} baris, ditemukan {len(eligible_books):,} buku eligible...")
                    
            except json.JSONDecodeError:
                continue
    
    print(f"   ✅ Total buku eligible: {len(eligible_books):,}")
    
    # Sampling
    if use_random_sampling:
        if len(eligible_books) > max_books:
            selected_books = np.random.choice(len(eligible_books), size=max_books, replace=False).tolist()
            selected_books = [eligible_books[i] for i in selected_books]
            print(f"   ✅ Random sampling: dipilih {len(selected_books):,} dari {len(eligible_books):,} buku")
        else:
            selected_books = eligible_books
            print(f"   ✅ Semua buku eligible dimasukkan ({len(selected_books):,} buku)")
    else:
        # Sequential sampling (backward compatibility)
        selected_books = eligible_books[:max_books]
        print(f"   ✅ Sequential sampling: dipilih {len(selected_books):,} buku pertama")
    
    # Simpan ke file
    output_func = gzip.open if output_is_gzip else open
    output_mode = 'wt' if output_is_gzip else 'w'
    
    books_written = 0
    with output_func(output_file, output_mode, encoding='utf-8') as outfile:
        for book in selected_books:
            outfile.write(json.dumps(book) + '\n')
            books_written += 1
    
    print(f"✅ Subset berhasil dibuat: {output_file}")
    print(f"   Total buku: {books_written:,}")
    
    return output_file


def create_interactions_subset_improved(
    input_file: str = "../data/UCSD/goodreads_interactions.csv",
    output_file: str = "../data/UCSD/goodreads_interactions_subset_improved.csv",
    book_ids: Optional[Set[str]] = None,
    min_ratings_per_user: int = 5,
    min_ratings_per_book: int = 5,
    max_ratings: Optional[int] = None,
    random_seed: int = 42
):
    """
    Buat subset interactions dengan perbaikan metodologis.
    
    PERBAIKAN:
    - Filter min_ratings_per_user dan min_ratings_per_book
    - Two-pass: pertama hitung stats, kedua filter & tulis
    - Lebih robust terhadap sparsity
    
    Parameters:
    -----------
    input_file : str
        Path ke file interactions CSV UCSD
    output_file : str
        Path untuk output subset
    book_ids : set, optional
        Set of book_id yang ingin di-include
    min_ratings_per_user : int
        Minimum jumlah rating per user (default: 5)
    min_ratings_per_book : int
        Minimum jumlah rating per book (default: 5)
    max_ratings : int, optional
        Maksimal jumlah rating (None = tidak ada limit)
    random_seed : int
        Seed untuk reproducibility
    """
    input_file = resolve_path(input_file)
    output_file = resolve_path(output_file)
    
    print(f"⭐ Membuat subset interactions (IMPROVED) dari {input_file}...")
    if book_ids:
        print(f"   Filter buku: {len(book_ids):,} buku")
    print(f"   Min ratings per user: {min_ratings_per_user}")
    print(f"   Min ratings per book: {min_ratings_per_book}")
    if max_ratings:
        print(f"   Max ratings: {max_ratings:,}")
    
    np.random.seed(random_seed)
    
    # Buat folder output jika belum ada
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    # Cek file input
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"File tidak ditemukan: {input_file}")
    
    # PASS 1: Hitung statistik per user dan per book
    print(f"\n   [PASS 1] Menghitung statistik per user dan per book...")
    user_counts = Counter()
    book_counts = Counter()
    total_rows = 0
    
    chunk_size = 50000
    for chunk in pd.read_csv(input_file, chunksize=chunk_size, 
                            dtype={'user_id': int, 'book_id': int, 'rating': int}):
        # Filter by book_ids jika ada
        if book_ids:
            chunk = chunk[chunk['book_id'].astype(str).isin(book_ids)]
        
        if len(chunk) > 0:
            user_counts.update(chunk['user_id'].tolist())
            book_counts.update(chunk['book_id'].tolist())
        
        total_rows += len(chunk)
        
        if total_rows % 500000 == 0:
            print(f"      Diproses {total_rows:,} rows...")
    
    print(f"   ✅ Total rows: {total_rows:,}")
    print(f"   ✅ Unique users: {len(user_counts):,}")
    print(f"   ✅ Unique books: {len(book_counts):,}")
    
    # Filter users dan books yang memenuhi threshold
    valid_users = {uid for uid, count in user_counts.items() if count >= min_ratings_per_user}
    valid_books = {bid for bid, count in book_counts.items() if count >= min_ratings_per_book}
    
    print(f"\n   Setelah filter:")
    print(f"      Users dengan ≥{min_ratings_per_user} ratings: {len(valid_users):,} ({len(valid_users)/len(user_counts)*100:.1f}%)")
    print(f"      Books dengan ≥{min_ratings_per_book} ratings: {len(valid_books):,} ({len(valid_books)/len(book_counts)*100:.1f}%)")
    
    # PASS 2: Tulis interactions yang valid
    print(f"\n   [PASS 2] Menulis interactions yang valid...")
    ratings_written = 0
    header_written = False
    
    with open(output_file, 'w', encoding='utf-8', newline='') as outfile:
        for chunk in pd.read_csv(input_file, chunksize=chunk_size,
                                dtype={'user_id': int, 'book_id': int, 'rating': int}):
            # Filter by book_ids jika ada
            if book_ids:
                chunk = chunk[chunk['book_id'].astype(str).isin(book_ids)]
            
            # Filter by valid users dan books
            chunk = chunk[
                (chunk['user_id'].isin(valid_users)) &
                (chunk['book_id'].isin(valid_books))
            ]
            
            # Filter rating yang valid (1-5)
            chunk = chunk[(chunk['rating'] >= 1) & (chunk['rating'] <= 5)]
            
            if len(chunk) == 0:
                continue
            
            # Limit jika max_ratings ditentukan
            if max_ratings and ratings_written >= max_ratings:
                break
            
            remaining = max_ratings - ratings_written if max_ratings else len(chunk)
            if len(chunk) > remaining:
                chunk = chunk.head(remaining)
            
            chunk.to_csv(outfile, index=False, header=not header_written, mode='a')
            header_written = True
            ratings_written += len(chunk)
            
            if ratings_written % 100000 == 0:
                print(f"      Ditulis: {ratings_written:,} ratings...")
    
    print(f"\n✅ Subset interactions berhasil dibuat: {output_file}")
    print(f"   Total ratings: {ratings_written:,}")
    
    return output_file


def validate_subset_statistics(
    books_file: str,
    interactions_file: str,
    genres_file: Optional[str] = None
) -> Dict:
    """
    Validasi dan hitung statistik subset untuk dokumentasi.
    
    Returns dictionary dengan statistik:
    - n_books, n_interactions, n_users
    - avg_ratings_per_book, avg_ratings_per_user
    - rating_distribution
    - genre_distribution (jika genres_file provided)
    - publication_year_range
    - etc.
    """
    print("\n" + "="*70)
    print("📊 VALIDASI STATISTIK SUBSET")
    print("="*70)
    
    stats = {}
    
    # Load books
    print("\n📚 Loading books...")
    books_df = pd.read_json(books_file, lines=True)
    stats['n_books'] = len(books_df)
    stats['avg_ratings_count'] = books_df['ratings_count'].mean() if 'ratings_count' in books_df.columns else None
    stats['min_ratings_count'] = books_df['ratings_count'].min() if 'ratings_count' in books_df.columns else None
    stats['max_ratings_count'] = books_df['ratings_count'].max() if 'ratings_count' in books_df.columns else None
    
    if 'publication_year' in books_df.columns:
        stats['publication_year_range'] = (
            int(books_df['publication_year'].min()) if pd.notna(books_df['publication_year'].min()) else None,
            int(books_df['publication_year'].max()) if pd.notna(books_df['publication_year'].max()) else None
        )
    
    print(f"   Total buku: {stats['n_books']:,}")
    if stats['avg_ratings_count']:
        print(f"   Avg ratings_count: {stats['avg_ratings_count']:.1f}")
    
    # Load interactions
    print("\n⭐ Loading interactions...")
    interactions_df = pd.read_csv(interactions_file)
    stats['n_interactions'] = len(interactions_df)
    stats['n_users'] = interactions_df['user_id'].nunique()
    stats['n_books_with_ratings'] = interactions_df['book_id'].nunique()
    
    stats['avg_ratings_per_book'] = stats['n_interactions'] / stats['n_books_with_ratings'] if stats['n_books_with_ratings'] > 0 else 0
    stats['avg_ratings_per_user'] = stats['n_interactions'] / stats['n_users'] if stats['n_users'] > 0 else 0
    
    # Rating distribution
    if 'rating' in interactions_df.columns:
        rating_dist = interactions_df['rating'].value_counts().sort_index().to_dict()
        stats['rating_distribution'] = rating_dist
        stats['avg_rating'] = interactions_df['rating'].mean()
    
    print(f"   Total interactions: {stats['n_interactions']:,}")
    print(f"   Unique users: {stats['n_users']:,}")
    print(f"   Unique books: {stats['n_books_with_ratings']:,}")
    print(f"   Avg ratings per book: {stats['avg_ratings_per_book']:.1f}")
    print(f"   Avg ratings per user: {stats['avg_ratings_per_user']:.1f}")
    if stats.get('avg_rating'):
        print(f"   Avg rating: {stats['avg_rating']:.2f}")
    
    # Books dengan < N ratings
    if 'book_id' in interactions_df.columns:
        book_rating_counts = interactions_df['book_id'].value_counts()
        stats['books_with_lt_5_ratings'] = (book_rating_counts < 5).sum()
        stats['books_with_lt_10_ratings'] = (book_rating_counts < 10).sum()
        stats['pct_books_lt_5_ratings'] = stats['books_with_lt_5_ratings'] / len(book_rating_counts) * 100
        stats['pct_books_lt_10_ratings'] = stats['books_with_lt_10_ratings'] / len(book_rating_counts) * 100
        
        print(f"\n   📊 Distribusi rating per buku:")
        print(f"      Books dengan <5 ratings: {stats['books_with_lt_5_ratings']:,} ({stats['pct_books_lt_5_ratings']:.1f}%)")
        print(f"      Books dengan <10 ratings: {stats['books_with_lt_10_ratings']:,} ({stats['pct_books_lt_10_ratings']:.1f}%)")
    
    # Genre distribution (optional)
    if genres_file and os.path.exists(genres_file):
        print("\n🏷️  Loading genres...")
        try:
            genres_df = pd.read_json(genres_file, lines=True)
            # Extract genre names from dict format
            all_genres = []
            for genres_val in genres_df['genres']:
                if isinstance(genres_val, dict):
                    all_genres.extend(genres_val.keys())
            
            genre_counts = Counter(all_genres)
            top_genres = genre_counts.most_common(20)
            stats['top_genres'] = dict(top_genres)
            
            print(f"   Top 10 genres:")
            for genre, count in top_genres[:10]:
                print(f"      {genre}: {count:,}")
        except Exception as e:
            print(f"   ⚠️  Error loading genres: {e}")
    
    print("\n" + "="*70)
    print("✅ Validasi selesai")
    print("="*70 + "\n")
    
    return stats


def create_improved_matching_subset(
    books_file: str = "../data/UCSD/goodreads_books.json",
    interactions_file: str = "../data/UCSD/goodreads_interactions.csv",
    reviews_file: str = "../data/UCSD/goodreads_reviews_spoiler.json",
    genres_file: str = "../data/UCSD/goodreads_book_genres_initial.json",
    authors_file: str = "../data/UCSD/goodreads_book_authors.json",
    output_dir: str = "../data/UCSD/",
    max_books: int = 10000,
    max_ratings: int = 200000,
    language_filter: str = "eng",
    min_ratings_count: int = 10,
    min_ratings_per_user: int = 5,
    min_ratings_per_book: int = 5,
    random_seed: int = 42,
    validate: bool = True
):
    """
    Pipeline lengkap untuk membuat subset dengan semua perbaikan.
    """
    print("=" * 70)
    print("🚀 MEMBUAT SUBSET UCSD DENGAN PERBAIKAN METODOLOGIS")
    print("=" * 70)
    print("\n📋 Perbaikan yang diterapkan:")
    print("   1. ✅ Random sampling (bukan sequential)")
    print("   2. ✅ Filter min_ratings_count per buku")
    print("   3. ✅ Filter min_ratings_per_user dan per_book")
    print("   4. ✅ Validasi statistik subset")
    print("=" * 70 + "\n")
    
    output_dir = resolve_path(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    # Step 1: Create improved books subset
    books_subset_file = os.path.join(output_dir, "goodreads_books_subset_improved.json")
    print("\n" + "="*70)
    print("STEP 1: Membuat subset books (IMPROVED)")
    print("="*70)
    create_books_subset_improved(
        input_file=books_file,
        output_file=books_subset_file,
        max_books=max_books,
        language_filter=language_filter,
        min_ratings_count=min_ratings_count,
        random_seed=random_seed,
        use_random_sampling=True
    )
    
    # Step 2: Load book_ids
    print("\n" + "="*70)
    print("STEP 2: Mengambil book_ids dari subset books")
    print("="*70)
    book_ids = load_book_ids_from_subset(books_subset_file)
    print(f"   ✅ Loaded {len(book_ids):,} book_ids")
    
    # Step 3: Create improved interactions subset
    interactions_subset_file = os.path.join(output_dir, "goodreads_interactions_subset_improved.csv")
    print("\n" + "="*70)
    print("STEP 3: Membuat subset interactions (IMPROVED)")
    print("="*70)
    create_interactions_subset_improved(
        input_file=interactions_file,
        output_file=interactions_subset_file,
        book_ids=book_ids,
        min_ratings_per_user=min_ratings_per_user,
        min_ratings_per_book=min_ratings_per_book,
        max_ratings=max_ratings,
        random_seed=random_seed
    )
    
    # Step 4: Create genres & reviews subset
    print("\n" + "="*70)
    print("STEP 4: Membuat subset genres & reviews")
    print("="*70)
    
    genres_subset_file = os.path.join(output_dir, "goodreads_book_genres_subset_improved.json")
    create_book_genres_subset(
        input_file=genres_file,
        output_file=genres_subset_file,
        max_rows=50000,
        book_ids=book_ids
    )
    
    reviews_subset_file = os.path.join(output_dir, "goodreads_reviews_subset_improved.json")
    create_reviews_subset(
        input_file=reviews_file,
        output_file=reviews_subset_file,
        max_reviews=50000,
        book_ids=book_ids
    )
    
    # Step 5: Validate statistics
    if validate:
        print("\n" + "="*70)
        print("STEP 5: Validasi statistik subset")
        print("="*70)
        stats = validate_subset_statistics(
            books_file=books_subset_file,
            interactions_file=interactions_subset_file,
            genres_file=genres_subset_file
        )
        
        # Save statistics to JSON file
        stats_file = os.path.join(output_dir, "subset_statistics_improved.json")
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(stats, f, indent=2, default=str)
        print(f"\n   ✅ Statistik disimpan ke: {stats_file}")
    
    print("\n" + "=" * 70)
    print("✅ SUBSET DENGAN PERBAIKAN BERHASIL DIBUAT!")
    print("=" * 70)
    print(f"\n📁 File output:")
    print(f"   - Books: {books_subset_file}")
    print(f"   - Interactions: {interactions_subset_file}")
    print(f"   - Genres: {genres_subset_file}")
    print(f"   - Reviews: {reviews_subset_file}")
    if validate:
        print(f"   - Statistics: {stats_file}")
    
    return {
        'books': books_subset_file,
        'interactions': interactions_subset_file,
        'genres': genres_subset_file,
        'reviews': reviews_subset_file,
        'stats': stats_file if validate else None
    }


def main():
    parser = argparse.ArgumentParser(
        description="Utility untuk membuat subset dataset UCSD dengan perbaikan metodologis."
    )
    parser.add_argument("--mode", choices=["improved", "validate"], default="improved")
    parser.add_argument("--books-file", default="../data/UCSD/goodreads_books.json")
    parser.add_argument("--interactions-file", default="../data/UCSD/goodreads_interactions.csv")
    parser.add_argument("--reviews-file", default="../data/UCSD/goodreads_reviews_spoiler.json")
    parser.add_argument("--genres-file", default="../data/UCSD/goodreads_book_genres_initial.json")
    parser.add_argument("--authors-file", default="../data/UCSD/goodreads_book_authors.json")
    parser.add_argument("--output-dir", default="../data/UCSD/")
    parser.add_argument("--max-books", type=int, default=10000)
    parser.add_argument("--max-ratings", type=int, default=200000)
    parser.add_argument("--min-ratings-count", type=int, default=10)
    parser.add_argument("--min-ratings-per-user", type=int, default=5)
    parser.add_argument("--min-ratings-per-book", type=int, default=5)
    parser.add_argument("--language-filter", default="eng")
    parser.add_argument("--random-seed", type=int, default=42)
    parser.add_argument("--no-validate", action="store_true")
    
    args = parser.parse_args()
    
    if args.mode == "improved":
        create_improved_matching_subset(
            books_file=args.books_file,
            interactions_file=args.interactions_file,
            reviews_file=args.reviews_file,
            genres_file=args.genres_file,
            authors_file=args.authors_file,
            output_dir=args.output_dir,
            max_books=args.max_books,
            max_ratings=args.max_ratings,
            language_filter=args.language_filter,
            min_ratings_count=args.min_ratings_count,
            min_ratings_per_user=args.min_ratings_per_user,
            min_ratings_per_book=args.min_ratings_per_book,
            random_seed=args.random_seed,
            validate=not args.no_validate
        )
    elif args.mode == "validate":
        validate_subset_statistics(
            books_file=args.books_file,
            interactions_file=args.interactions_file,
            genres_file=args.genres_file
        )


if __name__ == "__main__":
    main()

