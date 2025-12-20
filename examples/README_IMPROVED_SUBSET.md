# 📊 Panduan Mengatasi Keterbatasan Subset Dataset UCSD

## 🎯 Ringkasan Perbaikan

Script `create_ucsd_subset_improved.py` mengatasi 3 keterbatasan utama dari versi original:

### 1. ✅ **Mengatasi Bias Distribusi Popularitas**
- **Masalah**: Sequential sampling (ambil N pertama) bisa bias terhadap urutan file
- **Solusi**: Random sampling dengan seed untuk reproducibility
- **Implementasi**: `create_books_subset_improved()` dengan parameter `use_random_sampling=True`

### 2. ✅ **Mengurangi Sparsity Data**
- **Masalah**: Tidak ada filter minimum rating → banyak buku/user dengan sedikit data
- **Solusi**: 
  - Filter `min_ratings_count` per buku (default: 10)
  - Filter `min_ratings_per_user` (default: 5)
  - Filter `min_ratings_per_book` (default: 5)
- **Implementasi**: Two-pass filtering di `create_interactions_subset_improved()`

### 3. ✅ **Validasi Statistik & Dokumentasi**
- **Masalah**: Tidak ada dokumentasi karakteristik subset
- **Solusi**: Fungsi `validate_subset_statistics()` yang menghasilkan report lengkap
- **Output**: JSON file dengan statistik untuk Bab 4

---

## 🚀 Cara Menggunakan

### Opsi 1: Menggunakan Script Langsung

```bash
cd examples
python create_ucsd_subset_improved.py --mode improved \
    --max-books 10000 \
    --max-ratings 200000 \
    --min-ratings-count 10 \
    --min-ratings-per-user 5 \
    --min-ratings-per-book 5 \
    --random-seed 42
```

### Opsi 2: Menggunakan sebagai Module Python

```python
from examples.create_ucsd_subset_improved import create_improved_matching_subset

result = create_improved_matching_subset(
    books_file="../data/UCSD/goodreads_books.json",
    interactions_file="../data/UCSD/goodreads_interactions.csv",
    output_dir="../data/UCSD/",
    max_books=10000,
    max_ratings=200000,
    min_ratings_count=10,
    min_ratings_per_user=5,
    min_ratings_per_book=5,
    random_seed=42,
    validate=True
)
```

### Opsi 3: Validasi Subset yang Sudah Ada

```bash
python create_ucsd_subset_improved.py --mode validate \
    --books-file ../data/UCSD/goodreads_books_subset.json \
    --interactions-file ../data/UCSD/goodreads_interactions_subset.csv
```

---

## 📋 Parameter Penting

| Parameter | Default | Penjelasan |
|-----------|---------|------------|
| `max_books` | 10000 | Jumlah maksimal buku dalam subset |
| `max_ratings` | 200000 | Jumlah maksimal interaksi |
| `min_ratings_count` | 10 | Minimum `ratings_count` per buku (filter di books) |
| `min_ratings_per_user` | 5 | Minimum jumlah rating per user (filter di interactions) |
| `min_ratings_per_book` | 5 | Minimum jumlah rating per buku (filter di interactions) |
| `language_filter` | "eng" | Filter bahasa (None = semua bahasa) |
| `random_seed` | 42 | Seed untuk reproducibility |
| `validate` | True | Menghasilkan statistik validasi |

---

## 📊 Output Statistik Validasi

Setelah subset dibuat, file `subset_statistics_improved.json` berisi:

```json
{
  "n_books": 10000,
  "n_interactions": 185432,
  "n_users": 15234,
  "avg_ratings_per_book": 18.5,
  "avg_ratings_per_user": 12.2,
  "avg_rating": 4.15,
  "rating_distribution": {
    "1": 5432,
    "2": 8234,
    "3": 23456,
    "4": 65432,
    "5": 92878
  },
  "books_with_lt_5_ratings": 234,
  "books_with_lt_10_ratings": 1234,
  "pct_books_lt_5_ratings": 2.3,
  "pct_books_lt_10_ratings": 12.3,
  "publication_year_range": [1800, 2023],
  "top_genres": {
    "fiction": 3456,
    "fantasy": 2345,
    ...
  }
}
```

**Gunakan statistik ini untuk:**
- Dokumentasi di Bab 3 (karakteristik subset)
- Analisis di Bab 4 (distribusi data, sparsity)
- Pembahasan di Bab 5 (keterbatasan subset)

---

## 🔧 Perbandingan dengan Versi Original

| Aspek | Versi Original | Versi Improved |
|-------|----------------|----------------|
| **Sampling** | Sequential (N pertama) | Random sampling |
| **Filter Buku** | Language filter saja | Language + min_ratings_count |
| **Filter Interactions** | Book_ids saja | Book_ids + min per user/book |
| **Validasi** | Manual check | Automated statistics |
| **Reproducibility** | Tidak (urutan file) | Ya (random seed) |
| **Bias Popularitas** | Potensial tinggi | Dikurangi dengan random sampling |
| **Sparsity** | Tidak dikontrol | Dikontrol dengan min filters |

---

## 📝 Cara Menulis di Metodologi (Bab 3.2.1)

### Versi yang Ditingkatkan:

```markdown
### 3.2.1 Pembuatan Subset Representatif

**Kriteria Pembuatan Subset:**

1. **Subset Buku**
   - Filter bahasa: `language_code = "eng"`
   - Filter kualitas: `ratings_count ≥ 10` (untuk mengurangi buku dengan sedikit data)
   - Sampling: Random sampling dengan seed 42 (untuk mengurangi bias urutan file)
   - Ukuran: 10.000 buku

2. **Subset Interaksi**
   - Filter relasional: Hanya untuk buku dalam subset (`book_id ∈ book_ids_subset`)
   - Filter kualitas user: User dengan ≥5 rating (untuk mengurangi sparsity)
   - Filter kualitas buku: Buku dengan ≥5 rating (untuk konsistensi)
   - Ukuran: Hingga 200.000 interaksi

3. **Validasi Statistik**
   - Dokumentasi distribusi rating, genre, tahun publikasi
   - Analisis sparsity (buku dengan <5, <10 rating)
   - Hasil validasi dilaporkan di Bab 4

**Perbaikan Metodologis:**

Subset ini dibuat dengan perbaikan dari versi sequential sampling:
- Random sampling mengurangi bias distribusi popularitas
- Filter minimum rating mengurangi sparsity data
- Validasi statistik memungkinkan dokumentasi karakteristik subset yang jelas

**Keterbatasan yang Tersisa:**

Meskipun subset dibuat dengan kriteria yang lebih ketat, subset ini tetap tidak dapat dianggap sepenuhnya representatif terhadap dataset full. Distribusi popularitas masih dapat berbeda dari dataset full meskipun bias sudah dikurangi dengan random sampling. Hal ini dicatat sebagai bagian dari scope penelitian dan dibahas dalam pembahasan hasil (Bab 4).
```

---

## 💡 Tips untuk Skripsi

1. **Gunakan Statistik Validasi di Bab 4**
   - Tampilkan distribusi rating, genre, tahun publikasi
   - Jelaskan karakteristik subset (rata-rata rating per buku/user)
   - Diskusikan implikasi sparsity yang tersisa

2. **Akui Perbaikan yang Dilakukan**
   - Jelas bahwa subset dibuat dengan pertimbangan metodologis
   - Tidak hanya "ngecilin data biar cepat"

3. **Diskusikan Keterbatasan dengan Jujur**
   - Meskipun sudah diperbaiki, subset tetap memiliki keterbatasan
   - Jelaskan implikasi untuk interpretasi hasil

4. **Siapkan untuk Pertanyaan Sidang**
   - Kenapa random sampling lebih baik dari sequential?
   - Kenapa perlu filter min_ratings?
   - Bagaimana cara memvalidasi bahwa subset representatif?

---

## 🐛 Troubleshooting

### Error: Memory Error saat membaca semua buku
**Solusi**: Kurangi `max_books` atau gunakan chunked processing (akan ditambahkan di versi berikutnya)

### Warning: Banyak buku dengan <5 rating setelah filter
**Solusi**: Tingkatkan `min_ratings_count` atau `min_ratings_per_book`

### Subset terlalu kecil setelah semua filter
**Solusi**: Kurangi threshold filter atau tingkatkan `max_books` dan `max_ratings`

---

## 📚 Referensi untuk Metodologi

- **MovieLens Dataset**: Harper & Konstan (2016) - subset dengan filtering user/item
- **Goodbooks-10K**: Subset terstruktur dari Goodreads full dataset
- **Best Practices**: Minimum 5-10 ratings per user/item untuk collaborative filtering

