"""
Script untuk Membuat Subset Dataset UCSD - VERSI TANPA SAMPLING
================================================================

PENTING: Script ini TIDAK melakukan sampling, langsung dari filtering awal ke K-Core.

INPUT (RAW Files dari data/UCSD/):
- goodreads_books.json        (~3.8GB, ~2.3M buku)
- goodreads_interactions.csv  (~4.0GB, ~229M interaksi)
- goodreads_book_genres.json  (~191MB)

OUTPUT (Subset ke data/subset/):
- goodreads_books_subset_kcore.json
- goodreads_interactions_subset_kcore.csv
- goodreads_book_genres_subset_kcore.json
- subset_statistics_kcore.json (laporan lengkap)
BEFORE FILTERING
FLOW:
1. Filter books: language_code="eng" (TIDAK ada sampling)
2. Filter interactions: rating valid (1-5) + book_id in filtered books
3. Apply K-Core iterative filtering (k_user=5, k_book=5)
4. Update books & genres agar konsisten dengan K-Core result
5. Generate laporan statistik lengkap

USAGE:
    # Jalankan dari folder PROJECT ROOT (Demo SBERT + EBM/)
    cd "Demo SBERT + EBM"
    python examples/create_ucsd_subset_kcore_no_sampling.py
"""

import os
import gzip
import json
import argparse
import pandas as pd
import numpy as np
from typing import Optional, Set, Dict, List, Tuple
from collections import Counter
from pathlib import Path
import time

# Get script directory untuk resolve path relative
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(SCRIPT_DIR)


def resolve_path(relative_path: str, base_dir: str = PROJECT_ROOT) -> str:
    """Resolve path relative ke absolute path."""
    if os.path.isabs(relative_path):
        return relative_path
    return os.path.normpath(os.path.join(base_dir, relative_path))


# =============================================================================
# K-CORE FILTERING (ITERATIVE)
# =============================================================================

def iterative_k_core_filter(
    interactions_df: pd.DataFrame,
    user_col: str = 'user_id',
    book_col: str = 'book_id',
    min_user_ratings: int = 5,
    min_book_ratings: int = 5,
    max_iterations: int = 100,
    verbose: bool = True
) -> Tuple[pd.DataFrame, Dict]:
    """
    Iterative k-core filtering untuk memastikan SEMUA user dan book
    memenuhi threshold minimum setelah filtering.
    """
    df = interactions_df.copy()
    stats = {
        'initial_interactions': len(df),
        'initial_users': df[user_col].nunique(),
        'initial_books': df[book_col].nunique(),
        'iterations': [],
        'converged': False,
        'final_interactions': 0,
        'final_users': 0,
        'final_books': 0,
    }
    
    if verbose:
        print(f"\n🔄 Starting K-Core Filtering (k_user={min_user_ratings}, k_book={min_book_ratings})")
        print(f"   Initial: {len(df):,} interactions, {df[user_col].nunique():,} users, {df[book_col].nunique():,} books")
    
    # Simpan distribusi SEBELUM k-core (untuk EDA & justifikasi pemilihan k-core)
    user_counts_0 = df[user_col].value_counts()
    book_counts_0 = df[book_col].value_counts()
    # Histogram: untuk setiap nilai count, berapa banyak user/book yang punya count itu
    stats['before_user_rating_dist'] = {int(k): int(v) for k, v in user_counts_0.value_counts().sort_index().to_dict().items()}
    stats['before_book_rating_dist'] = {int(k): int(v) for k, v in book_counts_0.value_counts().sort_index().to_dict().items()}
    
    iteration = 0
    prev_size = len(df)
    
    while iteration < max_iterations:
        iteration += 1
        
        # Hitung jumlah interaksi per user dan per book
        user_counts = df[user_col].value_counts()
        book_counts = df[book_col].value_counts()
        
        # Identifikasi user dan book yang memenuhi threshold
        valid_users = set(user_counts[user_counts >= min_user_ratings].index)
        valid_books = set(book_counts[book_counts >= min_book_ratings].index)
        
        # Filter dataframe
        df = df[
            (df[user_col].isin(valid_users)) &
            (df[book_col].isin(valid_books))
        ]
        
        current_size = len(df)
        removed = prev_size - current_size
        
        iter_stat = {
            'iteration': iteration,
            'removed': removed,
            'remaining': current_size,
            'users': df[user_col].nunique() if current_size > 0 else 0,
            'books': df[book_col].nunique() if current_size > 0 else 0,
        }
        stats['iterations'].append(iter_stat)
        
        if verbose and removed > 0:
            print(f"   Iter {iteration}: removed {removed:,}, remaining: {current_size:,} ({iter_stat['users']:,} users, {iter_stat['books']:,} books)")
        
        # Cek konvergensi: jika tidak ada yang dihapus, berhenti
        if current_size == prev_size:
            stats['converged'] = True
            if verbose:
                print(f"   ✅ Converged at iteration {iteration}")
            break
        
        prev_size = current_size
        
        # Cek jika dataset kosong
        if current_size == 0:
            if verbose:
                print(f"   ⚠️ WARNING: Dataset empty after filtering!")
            break
    
    if iteration >= max_iterations and not stats['converged']:
        if verbose:
            print(f"   ⚠️ WARNING: Max iterations ({max_iterations}) reached without convergence")
    
    # Final statistics
    stats['final_interactions'] = len(df)
    stats['final_users'] = df[user_col].nunique() if len(df) > 0 else 0
    stats['final_books'] = df[book_col].nunique() if len(df) > 0 else 0
    stats['total_iterations'] = iteration
    
    # Verify k-core property
    if len(df) > 0:
        user_counts_final = df[user_col].value_counts()
        book_counts_final = df[book_col].value_counts()
        
        stats['min_user_ratings_final'] = user_counts_final.min()
        stats['min_book_ratings_final'] = book_counts_final.min()
        stats['k_core_satisfied'] = (
            stats['min_user_ratings_final'] >= min_user_ratings and
            stats['min_book_ratings_final'] >= min_book_ratings
        )
    else:
        stats['k_core_satisfied'] = False
    
    if verbose:
        print(f"\n   📊 K-Core Results:")
        print(f"      Interactions: {stats['initial_interactions']:,} → {stats['final_interactions']:,} ({stats['final_interactions']/stats['initial_interactions']*100:.1f}%)")
        print(f"      Users: {stats['initial_users']:,} → {stats['final_users']:,}")
        print(f"      Books: {stats['initial_books']:,} → {stats['final_books']:,}")
        if stats.get('k_core_satisfied'):
            print(f"      ✅ K-core property satisfied (min_user={stats.get('min_user_ratings_final')}, min_book={stats.get('min_book_ratings_final')})")
        else:
            print(f"      ❌ K-core property NOT satisfied")
    
    return df, stats


def calculate_sparsity_metrics(
    interactions_df: pd.DataFrame,
    user_col: str = 'user_id',
    book_col: str = 'book_id'
) -> Dict:
    """Hitung metrik sparsity untuk dokumentasi proposal."""
    n_interactions = len(interactions_df)
    n_users = interactions_df[user_col].nunique()
    n_books = interactions_df[book_col].nunique()
    
    # Sparsity dan Density
    possible_interactions = n_users * n_books
    density = n_interactions / possible_interactions if possible_interactions > 0 else 0
    sparsity = 1 - density
    
    # Per-user dan per-book stats
    user_counts = interactions_df[user_col].value_counts()
    book_counts = interactions_df[book_col].value_counts()
    
    return {
        'n_interactions': n_interactions,
        'n_users': n_users,
        'n_books': n_books,
        'possible_interactions': possible_interactions,
        'density': density,
        'density_pct': density * 100,
        'sparsity': sparsity,
        'sparsity_pct': sparsity * 100,
        'avg_ratings_per_user': float(user_counts.mean()),
        'avg_ratings_per_book': float(book_counts.mean()),
        'min_ratings_per_user': int(user_counts.min()),
        'min_ratings_per_book': int(book_counts.min()),
        'max_ratings_per_user': int(user_counts.max()),
        'max_ratings_per_book': int(book_counts.max()),
        'median_ratings_per_user': float(user_counts.median()),
        'median_ratings_per_book': float(book_counts.median()),
        'std_ratings_per_user': float(user_counts.std()),
        'std_ratings_per_book': float(book_counts.std()),
    }


# =============================================================================
# BOOKS SUBSET (TANPA SAMPLING - HANYA FILTER)
# =============================================================================

def create_books_subset_no_sampling(
    input_file: str = "data/UCSD/goodreads_books.json",
    output_file: Optional[str] = None,
    language_filter: Optional[str] = "eng",
    verbose: bool = True
) -> Tuple[str, Set[str], Dict]:
    """
    Buat subset buku HANYA dengan filtering (TIDAK ada sampling).
    
    Filter:
    - language_code = "eng" (bahasa Inggris)
    
    Returns:
    --------
    Tuple[str, Set[str], Dict] : Path output file, set book_ids, dan statistik
    """
    input_file = resolve_path(input_file)
    if output_file is None:
        input_dir = os.path.dirname(input_file)
        output_file = os.path.join(input_dir, "goodreads_books_subset_filtered.json")
    output_file = resolve_path(output_file)
    
    if verbose:
        print(f"\n📖 Creating Books Subset (NO SAMPLING - Filter Only)")
        print(f"   Input: {os.path.basename(input_file)}")
        print(f"   Language filter: {language_filter or 'all'}")
    
    stats = {
        'input_books': 0,
        'filtered_books': 0,
        'filtered_by_language': 0,
    }
    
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
    
    # Baca dan filter buku
    filtered_books = []
    input_func = gzip.open if input_is_gzip else open
    input_mode = 'rt' if input_is_gzip else 'r'
    
    if verbose:
        print(f"   Reading and filtering books...")
    
    start_time = time.time()
    with input_func(input_file, input_mode, encoding='utf-8') as infile:
        for line_num, line in enumerate(infile, 1):
            try:
                book = json.loads(line.strip())
                stats['input_books'] += 1
                
                # Filter bahasa
                if language_filter:
                    if book.get('language_code') != language_filter:
                        continue
                    stats['filtered_by_language'] += 1
                
                filtered_books.append(book)
                
                if verbose and line_num % 100000 == 0:
                    print(f"      Processed {line_num:,} lines, found {len(filtered_books):,} filtered...")
                    
            except json.JSONDecodeError:
                continue
    
    elapsed = time.time() - start_time
    stats['filtered_books'] = len(filtered_books)
    
    if verbose:
        print(f"   ✅ Found {stats['filtered_books']:,} filtered books in {elapsed:.1f}s")
        print(f"      Input: {stats['input_books']:,} books")
        print(f"      Filtered (language='{language_filter}'): {stats['filtered_books']:,} books")
    
    # Extract book_ids
    book_ids = set()
    for book in filtered_books:
        book_id = book.get('book_id')
        if book_id:
            book_ids.add(str(book_id))
    
    # Simpan ke file
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    output_func = gzip.open if output_is_gzip else open
    output_mode = 'wt' if output_is_gzip else 'w'
    
    with output_func(output_file, output_mode, encoding='utf-8') as outfile:
        for book in filtered_books:
            outfile.write(json.dumps(book) + '\n')
    
    if verbose:
        print(f"   ✅ Saved to: {os.path.basename(output_file)}")
        print(f"   Book IDs extracted: {len(book_ids):,}")
    
    return output_file, book_ids, stats


# =============================================================================
# INTERACTIONS SUBSET WITH K-CORE FILTERING
# =============================================================================

def create_interactions_subset_kcore(
    input_file: str = "data/UCSD/goodreads_interactions.csv",
    output_file: Optional[str] = None,
    book_ids: Optional[Set[str]] = None,
    k_user: int = 5,
    k_book: int = 5,
    max_interactions: Optional[int] = None,
    random_seed: int = 42,
    verbose: bool = True
) -> Tuple[str, pd.DataFrame, Dict]:
    """
    Buat subset interactions dengan K-Core filtering.
    
    Flow:
    1. Filter by book_ids (dari subset buku)
    2. Filter rating valid (1-5)
    3. Apply K-Core iterative filtering
    4. (Optional) Limit max_interactions dengan random sampling
    
    Returns:
    --------
    Tuple[str, pd.DataFrame, Dict] : Path, DataFrame, dan statistik
    """
    input_file = resolve_path(input_file)
    if output_file is None:
        input_dir = os.path.dirname(input_file)
        output_file = os.path.join(input_dir, "goodreads_interactions_subset_kcore.csv")
    output_file = resolve_path(output_file)
    
    if verbose:
        print(f"\n⭐ Creating Interactions Subset (K-Core)")
        print(f"   Input: {os.path.basename(input_file)}")
        print(f"   K-Core: k_user={k_user}, k_book={k_book}")
        if book_ids:
            print(f"   Filter by: {len(book_ids):,} book_ids")
        if max_interactions:
            print(f"   Max interactions: {max_interactions:,}")
    
    np.random.seed(random_seed)
    
    if not os.path.exists(input_file):
        raise FileNotFoundError(f"File tidak ditemukan: {input_file}")
    
    stats = {
        'input_interactions': 0,
        'after_book_filter': 0,
        'after_rating_filter': 0,
        'invalid_ratings': 0,
    }
    
    # Read interactions in chunks untuk memory efficiency
    if verbose:
        print(f"   Reading interactions...")
    
    start_time = time.time()
    chunks = []
    chunk_size = 100000
    
    for chunk in pd.read_csv(input_file, chunksize=chunk_size):
        stats['input_interactions'] += len(chunk)
        
        # Filter by book_ids
        if book_ids:
            chunk = chunk[chunk['book_id'].astype(str).isin(book_ids)]
            stats['after_book_filter'] += len(chunk)
        
        # Filter rating valid (1-5)
        if 'rating' in chunk.columns:
            invalid_mask = (chunk['rating'] < 1) | (chunk['rating'] > 5)
            stats['invalid_ratings'] += invalid_mask.sum()
            chunk = chunk[(chunk['rating'] >= 1) & (chunk['rating'] <= 5)]
            stats['after_rating_filter'] += len(chunk)
        
        if len(chunk) > 0:
            chunks.append(chunk)
    
    if not chunks:
        raise ValueError("No interactions found after filtering!")
    
    df = pd.concat(chunks, ignore_index=True)
    elapsed = time.time() - start_time
    
    if verbose:
        print(f"   ✅ Loaded {len(df):,} interactions in {elapsed:.1f}s")
        print(f"      Input: {stats['input_interactions']:,} interactions")
        print(f"      After book filter: {stats['after_book_filter']:,} interactions")
        print(f"      After rating filter: {stats['after_rating_filter']:,} interactions")
        print(f"      Invalid ratings removed: {stats['invalid_ratings']:,}")
        print(f"   Users: {df['user_id'].nunique():,}, Books: {df['book_id'].nunique():,}")
    
    # Apply K-Core filtering
    df_kcore, kcore_stats = iterative_k_core_filter(
        df,
        user_col='user_id',
        book_col='book_id',
        min_user_ratings=k_user,
        min_book_ratings=k_book,
        verbose=verbose
    )
    
    # Optional: limit max_interactions dengan random sampling
    if max_interactions and len(df_kcore) > max_interactions:
        if verbose:
            print(f"\n   Limiting to {max_interactions:,} interactions (random sample)...")
        df_kcore = df_kcore.sample(n=max_interactions, random_state=random_seed)
    
    # Calculate sparsity metrics
    sparsity_stats = calculate_sparsity_metrics(df_kcore)
    
    # Combine stats
    all_stats = {
        'filtering': stats,
        'kcore': kcore_stats,
        'sparsity': sparsity_stats,
    }
    
    # Save to file
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    df_kcore.to_csv(output_file, index=False)
    
    if verbose:
        print(f"\n   ✅ Saved to: {os.path.basename(output_file)}")
        print(f"   Final: {len(df_kcore):,} interactions")
        print(f"   Sparsity: {sparsity_stats['sparsity_pct']:.4f}%")
        print(f"   Density: {sparsity_stats['density_pct']:.6f}%")
    
    return output_file, df_kcore, all_stats


# =============================================================================
# GENRES SUBSET (MATCHING BOOK_IDS)
# =============================================================================

def create_genres_subset_matching(
    input_file: str = "data/UCSD/goodreads_book_genres_initial.json",
    output_file: Optional[str] = None,
    book_ids: Set[str] = None,
    verbose: bool = True
) -> Tuple[str, int, Dict]:
    """
    Buat subset genre yang HANYA matching dengan book_ids dari interactions.
    
    Penting: Gunakan book_ids dari hasil k-core filtering interactions,
    BUKAN dari books subset awal. Ini memastikan konsistensi.
    """
    input_file = resolve_path(input_file)
    if output_file is None:
        input_dir = os.path.dirname(input_file)
        output_file = os.path.join(input_dir, "goodreads_book_genres_subset_kcore.json")
    output_file = resolve_path(output_file)
    
    if verbose:
        print(f"\n🏷️  Creating Genres Subset (Matching K-Core Books)")
        print(f"   Input: {os.path.basename(input_file)}")
        print(f"   Filter by: {len(book_ids):,} book_ids")
    
    if not book_ids:
        raise ValueError("book_ids required for matching!")
    
    stats = {
        'input_genres': 0,
        'matched_genres': 0,
    }
    
    # Auto-detect format
    input_is_gzip = input_file.endswith('.gz')
    output_is_gzip = output_file.endswith('.gz')
    
    input_func = gzip.open if input_is_gzip else open
    output_func = gzip.open if output_is_gzip else open
    input_mode = 'rt' if input_is_gzip else 'r'
    output_mode = 'wt' if output_is_gzip else 'w'
    
    written = 0
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    with input_func(input_file, input_mode, encoding='utf-8') as infile, \
         output_func(output_file, output_mode, encoding='utf-8') as outfile:
        for line in infile:
            try:
                record = json.loads(line.strip())
                stats['input_genres'] += 1
            except json.JSONDecodeError:
                continue
            
            book_id = str(record.get('book_id', ''))
            if book_id in book_ids:
                outfile.write(json.dumps(record) + '\n')
                written += 1
                stats['matched_genres'] += 1
    
    if verbose:
        print(f"   ✅ Saved {written:,} genre records to: {os.path.basename(output_file)}")
        print(f"      Input: {stats['input_genres']:,} genre records")
        print(f"      Matched: {stats['matched_genres']:,} genre records")
    
    return output_file, written, stats


# =============================================================================
# UPDATE BOOKS SUBSET (SETELAH K-CORE FILTERING)
# =============================================================================

def update_books_subset_after_kcore(
    books_file: str,
    kcore_book_ids: Set[str],
    output_file: Optional[str] = None,
    verbose: bool = True
) -> str:
    """
    Update books subset agar HANYA berisi buku yang ada di hasil k-core filtering.
    
    Alasan: Setelah k-core filtering pada interactions, beberapa buku mungkin
    tereliminasi. Books subset perlu di-update agar konsisten.
    """
    books_file = resolve_path(books_file)
    if output_file is None:
        output_file = books_file.replace('.json', '_kcore.json')
    output_file = resolve_path(output_file)
    
    if verbose:
        print(f"\n📖 Updating Books Subset (After K-Core)")
        print(f"   Input: {os.path.basename(books_file)}")
        print(f"   Target: {len(kcore_book_ids):,} books from K-Core")
    
    input_is_gzip = books_file.endswith('.gz')
    output_is_gzip = output_file.endswith('.gz')
    
    input_func = gzip.open if input_is_gzip else open
    output_func = gzip.open if output_is_gzip else open
    input_mode = 'rt' if input_is_gzip else 'r'
    output_mode = 'wt' if output_is_gzip else 'w'
    
    written = 0
    output_dir = os.path.dirname(output_file)
    if output_dir and not os.path.exists(output_dir):
        os.makedirs(output_dir, exist_ok=True)
    
    with input_func(books_file, input_mode, encoding='utf-8') as infile, \
         output_func(output_file, output_mode, encoding='utf-8') as outfile:
        for line in infile:
            try:
                book = json.loads(line.strip())
            except json.JSONDecodeError:
                continue
            
            book_id = str(book.get('book_id', ''))
            if book_id in kcore_book_ids:
                outfile.write(json.dumps(book) + '\n')
                written += 1
    
    if verbose:
        print(f"   ✅ Saved {written:,} books to: {os.path.basename(output_file)}")
    
    return output_file


# =============================================================================
# FULL PIPELINE
# =============================================================================

def create_kcore_subset_pipeline_no_sampling(
    books_file: str = "data/UCSD/goodreads_books.json",
    interactions_file: str = "data/UCSD/goodreads_interactions.csv",
    genres_file: str = "data/UCSD/goodreads_book_genres_initial.json",
    output_dir: str = "data/subset/",
    k_user: int = 5,
    k_book: int = 5,
    language_filter: str = "eng",
    max_interactions: Optional[int] = None,
    random_seed: int = 42,
    validate: bool = True
) -> Dict:
    """
    Pipeline lengkap untuk membuat subset dengan K-Core filtering TANPA SAMPLING.
    
    FLOW:
    1. Books: Filter language="eng" (TIDAK ada sampling)
    2. Interactions: Filter by book_ids + rating valid (1-5) → K-Core filtering
    3. Books Update: Update books agar match dengan K-Core hasil
    4. Genres: Filter by K-Core book_ids
    5. Validate: Hitung dan simpan statistik lengkap
    """
    print("=" * 70)
    print("🚀 CREATING UCSD SUBSET WITH K-CORE FILTERING (NO SAMPLING)")
    print("=" * 70)
    
    # Resolve paths
    books_file = resolve_path(books_file)
    interactions_file = resolve_path(interactions_file)
    genres_file = resolve_path(genres_file)
    
    print(f"\n📂 INPUT FILES (RAW DATASET):")
    print(f"   Books:        {books_file}")
    print(f"   Interactions: {interactions_file}")
    print(f"   Genres:       {genres_file}")
    
    print(f"\n📂 OUTPUT DIRECTORY:")
    print(f"   {resolve_path(output_dir)}")
    
    print(f"\n📋 Configuration:")
    print(f"   K-Core: k_user={k_user}, k_book={k_book}")
    print(f"   Language filter: {language_filter}")
    print(f"   Sampling: NONE (direct filtering)")
    print("=" * 70)
    
    output_dir = resolve_path(output_dir)
    os.makedirs(output_dir, exist_ok=True)
    
    results = {}
    all_stats = {}
    
    # Step 1: Create books subset (filter only, no sampling)
    print("\n" + "="*70)
    print("STEP 1: Creating Books Subset (Filter Only - NO SAMPLING)")
    print("="*70)
    
    books_subset_file, initial_book_ids, books_stats = create_books_subset_no_sampling(
        input_file=books_file,
        output_file=os.path.join(output_dir, "goodreads_books_subset_filtered.json"),
        language_filter=language_filter
    )
    results['initial_books'] = len(initial_book_ids)
    all_stats['books_filtering'] = books_stats
    
    # Step 2: Create interactions subset with K-Core filtering
    print("\n" + "="*70)
    print("STEP 2: Creating Interactions Subset (K-Core Filtering)")
    print("="*70)
    
    interactions_file_out, df_interactions, interaction_stats = create_interactions_subset_kcore(
        input_file=interactions_file,
        output_file=os.path.join(output_dir, "goodreads_interactions_subset_kcore.csv"),
        book_ids=initial_book_ids,
        k_user=k_user,
        k_book=k_book,
        max_interactions=max_interactions,
        random_seed=random_seed
    )
    results['interactions'] = interactions_file_out
    results['interaction_stats'] = interaction_stats
    all_stats['interactions'] = interaction_stats
    
    # Extract book_ids dari hasil k-core (mungkin berkurang)
    kcore_book_ids = set(df_interactions['book_id'].astype(str).unique())
    results['kcore_books'] = len(kcore_book_ids)
    
    # Step 3: Update books subset agar match dengan K-Core hasil
    print("\n" + "="*70)
    print("STEP 3: Updating Books Subset (Match K-Core)")
    print("="*70)
    
    books_kcore_file = update_books_subset_after_kcore(
        books_file=books_subset_file,
        kcore_book_ids=kcore_book_ids,
        output_file=os.path.join(output_dir, "goodreads_books_subset_kcore.json")
    )
    results['books'] = books_kcore_file
    
    # Step 4: Create genres subset (matching K-Core book_ids)
    print("\n" + "="*70)
    print("STEP 4: Creating Genres Subset (Match K-Core)")
    print("="*70)
    
    genres_file_out, genres_count, genres_stats = create_genres_subset_matching(
        input_file=genres_file,
        output_file=os.path.join(output_dir, "goodreads_book_genres_subset_kcore.json"),
        book_ids=kcore_book_ids
    )
    results['genres'] = genres_file_out
    results['genres_count'] = genres_count
    all_stats['genres'] = genres_stats
    
    # Step 5: Validate and save statistics
    if validate:
        print("\n" + "="*70)
        print("STEP 5: Validation & Statistics")
        print("="*70)
        
        sparsity = interaction_stats['sparsity']
        
        final_stats = {
            'config': {
                'k_user': k_user,
                'k_book': k_book,
                'language_filter': language_filter,
                'sampling_method': 'NONE (direct filtering)',
                'random_seed': random_seed,
            },
            'before_filtering': {
                'books': books_stats['input_books'],
                'interactions': interaction_stats['filtering']['input_interactions'],
                'genres': genres_stats['input_genres'],
            },
            'after_filtering': {
                'books': books_stats['filtered_books'],
                'interactions_after_book_filter': interaction_stats['filtering']['after_book_filter'],
                'interactions_after_rating_filter': interaction_stats['filtering']['after_rating_filter'],
                'invalid_ratings_removed': interaction_stats['filtering']['invalid_ratings'],
            },
            'after_kcore': {
                'books': results['kcore_books'],
                'users': sparsity['n_users'],
                'interactions': sparsity['n_interactions'],
                'genres': results['genres_count'],
            },
            'sparsity_metrics': sparsity,
            'kcore_stats': interaction_stats['kcore'],
            'detailed_stats': all_stats,
        }
        
        stats_file = os.path.join(output_dir, "subset_statistics_kcore.json")
        with open(stats_file, 'w', encoding='utf-8') as f:
            json.dump(final_stats, f, indent=2, default=str)
        
        results['stats'] = stats_file
        
        print(f"\n📊 Final Statistics:")
        print(f"\n   BEFORE FILTERING:")
        print(f"      Books: {books_stats['input_books']:,}")
        print(f"      Interactions: {interaction_stats['filtering']['input_interactions']:,}")
        print(f"      Genres: {genres_stats['input_genres']:,}")
        
        print(f"\n   AFTER FILTERING (Language + Rating):")
        print(f"      Books: {books_stats['filtered_books']:,} (language='{language_filter}')")
        print(f"      Interactions: {interaction_stats['filtering']['after_rating_filter']:,} (valid rating 1-5)")
        print(f"      Invalid ratings removed: {interaction_stats['filtering']['invalid_ratings']:,}")
        
        print(f"\n   AFTER K-CORE FILTERING:")
        print(f"      Books: {results['kcore_books']:,} (from {books_stats['filtered_books']:,})")
        print(f"      Users: {sparsity['n_users']:,}")
        print(f"      Interactions: {sparsity['n_interactions']:,}")
        print(f"      Genres: {results['genres_count']:,}")
        print(f"      Sparsity: {sparsity['sparsity_pct']:.4f}%")
        print(f"      Density: {sparsity['density_pct']:.6f}%")
        print(f"      Avg ratings/user: {sparsity['avg_ratings_per_user']:.1f}")
        print(f"      Avg ratings/book: {sparsity['avg_ratings_per_book']:.1f}")
        print(f"      Min ratings/user: {sparsity['min_ratings_per_user']}")
        print(f"      Min ratings/book: {sparsity['min_ratings_per_book']}")
        
        print(f"\n   ✅ Statistics saved to: {os.path.basename(stats_file)}")
    
    print("\n" + "=" * 70)
    print("✅ K-CORE SUBSET CREATED SUCCESSFULLY!")
    print("=" * 70)
    print(f"\n📁 Output Files:")
    print(f"   - Books: {results['books']}")
    print(f"   - Interactions: {results['interactions']}")
    print(f"   - Genres: {results['genres']}")
    if validate:
        print(f"   - Statistics: {results['stats']}")
    
    return results


# =============================================================================
# MAIN
# =============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="Create UCSD subset with K-Core filtering (NO SAMPLING - direct filtering only)."
    )
    # Default paths menggunakan absolute path yang user berikan
    default_ucsd_dir = r"C:\Users\BAGUS\OneDrive\Documents\Matkul\Semester 7\Sistem Rekomendasi Buku untuk Minat Baca\Sbert + UBCF (ganti EBM)\Demo SBERT + EBM\data\UCSD"
    
    parser.add_argument("--books-file", 
                       default=os.path.join(default_ucsd_dir, "goodreads_books.json"),
                       help="Path to RAW books file (2.3M books)")
    parser.add_argument("--interactions-file", 
                       default=os.path.join(default_ucsd_dir, "goodreads_interactions.csv"),
                       help="Path to RAW interactions file (229M interactions)")
    parser.add_argument("--genres-file", 
                       default=os.path.join(default_ucsd_dir, "goodreads_book_genres_initial.json"),
                       help="Path to RAW genres file")
    parser.add_argument("--output-dir", default="data/subset/",
                       help="Output directory for subset files")
    parser.add_argument("--k-user", type=int, default=5,
                       help="K-core threshold for users (default: 5)")
    parser.add_argument("--k-book", type=int, default=5,
                       help="K-core threshold for books (default: 5)")
    parser.add_argument("--max-interactions", type=int, default=None,
                       help="Max interactions after k-core (None = no limit)")
    parser.add_argument("--language-filter", default="eng")
    parser.add_argument("--random-seed", type=int, default=42)
    parser.add_argument("--no-validate", action="store_true")
    
    args = parser.parse_args()
    
    create_kcore_subset_pipeline_no_sampling(
        books_file=args.books_file,
        interactions_file=args.interactions_file,
        genres_file=args.genres_file,
        output_dir=args.output_dir,
        k_user=args.k_user,
        k_book=args.k_book,
        language_filter=args.language_filter,
        max_interactions=args.max_interactions,
        random_seed=args.random_seed,
        validate=not args.no_validate
    )


if __name__ == "__main__":
    main()

