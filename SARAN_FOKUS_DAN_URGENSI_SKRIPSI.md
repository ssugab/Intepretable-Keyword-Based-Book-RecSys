# Saran Fokus dan Urgensi Skripsi: BM25 + EBM untuk Rekomendasi Buku

## 📋 Ringkasan Pipeline yang Benar (Sesuai Draft Bab 3)

### **Pipeline yang Benar:**

```
1. BM25 INDEXING (Offline)
   └─ Index teks buku (title + description)
   └─ Simpan index untuk retrieval cepat

2. EBM TRAINING (Offline)
   └─ Fitur: popularity, avg_rating_norm, pub_year_norm, genre_*
   └─ TIDAK menggunakan bm25_score
   └─ Target: rating (1-5)
   └─ Output: Model EBM yang bisa menilai kualitas buku

3. INFERENSI (Online - saat user query masuk)
   ├─ BM25 Retrieval: Ambil Top-K kandidat berdasarkan keyword matching
   ├─ EBM Re-ranking: Urutkan ulang berdasarkan kualitas buku (metadata)
   └─ Explanation: Gabungkan keyword match (BM25) + kualitas buku (EBM)
```

---

## 🎯 FOKUS PENELITIAN

### **Fokus Utama:**

1. **Hybrid Recommendation System**
   - Menggabungkan keyword-based retrieval (BM25) dengan interpretable ranking (EBM)
   - BM25 untuk relevansi keyword, EBM untuk kualitas buku

2. **Explainable AI (XAI)**
   - Penjelasan lokal: Mengapa buku ini direkomendasikan untuk query ini?
   - Penjelasan global: Faktor apa yang paling penting dalam sistem ini?
   - Format: Human-readable explanations untuk end-user

3. **Two-Stage Architecture**
   - Stage 1: BM25 retrieval (keyword matching)
   - Stage 2: EBM re-ranking (quality assessment)
   - Clear separation of concerns

### **Fokus Sekunder (Opsional):**

- Perbandingan dengan sistem lain (collaborative filtering, content-based)
- Analisis trade-off antara keyword relevance vs. quality
- User study untuk evaluasi penjelasan

---

## ⚡ URGENSI PENELITIAN

### **1. Urgensi Praktis:**

**Masalah yang Diatasi:**
- **Information Overload:** Pengguna kesulitan menemukan buku yang relevan dari koleksi besar
- **Lack of Transparency:** Sistem rekomendasi tradisional tidak menjelaskan mengapa buku direkomendasikan
- **Keyword vs. Quality Trade-off:** Perlu balance antara relevansi keyword dan kualitas buku

**Solusi yang Diberikan:**
- ✅ Retrieval cepat dengan BM25 (keyword matching)
- ✅ Ranking akurat dengan EBM (quality assessment)
- ✅ Penjelasan jelas untuk setiap rekomendasi

### **2. Urgensi Akademis:**

**Gap Penelitian:**
- Banyak penelitian fokus pada accuracy, kurang pada explainability
- Hybrid BM25 + EBM untuk rekomendasi buku masih jarang
- Penjelasan untuk end-user (bukan hanya untuk researcher) masih terbatas

**Kontribusi:**
- ✅ Arsitektur hybrid yang jelas (BM25 retrieval + EBM ranking)
- ✅ Penjelasan yang mudah dipahami end-user
- ✅ Evaluasi lengkap (accuracy + explainability)

### **3. Urgensi Teknis:**

**Keunggulan Teknis:**
- ✅ BM25: Fast, scalable, tidak perlu training
- ✅ EBM: Interpretable, akurat, bisa menjelaskan kontribusi fitur
- ✅ Kombinasi: Best of both worlds (speed + accuracy + explainability)

---

## 📊 OPSI FOKUS PENELITIAN

### **OPSI 1: Fokus pada Explainability (RECOMMENDED)**

**Fokus:**
- Bagaimana EBM menjelaskan rekomendasi kepada end-user?
- Format penjelasan yang paling mudah dipahami?
- Evaluasi kualitas penjelasan (user study)

**Metrik:**
- Explanation coverage
- Explanation consistency
- Explanation fidelity
- User satisfaction dengan penjelasan

**Kelebihan:**
- ✅ Sesuai dengan tren XAI
- ✅ Kontribusi jelas untuk praktik
- ✅ Bisa user study untuk validasi

**Kekurangan:**
- ⚠️ Perlu user study (lebih kompleks)
- ⚠️ Perlu validasi kualitatif

---

### **OPSI 2: Fokus pada Hybrid Architecture**

**Fokus:**
- Bagaimana BM25 dan EBM bekerja bersama?
- Trade-off antara keyword relevance vs. quality
- Optimal weighting/combination strategy

**Metrik:**
- Precision@K, Recall@K, NDCG@K
- Perbandingan dengan baseline (BM25 only, EBM only)
- Ablation study (dengan/tanpa BM25, dengan/tanpa EBM)

**Kelebihan:**
- ✅ Fokus teknis yang jelas
- ✅ Metrik objektif (tidak perlu user study)
- ✅ Mudah diimplementasikan

**Kekurangan:**
- ⚠️ Kurang fokus pada explainability
- ⚠️ Kontribusi mungkin kurang unik

---

### **OPSI 3: Fokus pada Dataset & Domain**

**Fokus:**
- Bagaimana sistem bekerja pada dataset UCSD?
- Perbandingan dengan dataset lain (Goodbooks-10k)
- Analisis genre dan metadata impact

**Metrik:**
- Perbandingan performa antar dataset
- Feature importance analysis
- Genre-specific performance

**Kelebihan:**
- ✅ Analisis mendalam dataset
- ✅ Insight untuk domain buku
- ✅ Mudah dijelaskan

**Kekurangan:**
- ⚠️ Kurang fokus pada metodologi
- ⚠️ Kontribusi mungkin kurang general

---

## 🎯 REKOMENDASI FOKUS UTAMA

### **Fokus Utama: Explainability + Hybrid Architecture**

**Kombinasi Opsi 1 + Opsi 2:**

1. **Arsitektur Hybrid (Teknis):**
   - Jelaskan bagaimana BM25 dan EBM bekerja bersama
   - Evaluasi performa (Precision@K, Recall@K, NDCG@K)
   - Ablation study untuk menunjukkan kontribusi masing-masing komponen

2. **Explainability (Kontribusi Utama):**
   - Format penjelasan yang mudah dipahami end-user
   - Local explanation: Mengapa buku ini direkomendasikan?
   - Global explanation: Faktor apa yang paling penting?
   - Evaluasi kualitas penjelasan (coverage, consistency, fidelity)

**Alasan:**
- ✅ Kombinasi yang kuat: teknis + kontribusi praktis
- ✅ Sesuai dengan tren XAI
- ✅ Bisa diimplementasikan tanpa user study (jika waktu terbatas)
- ✅ Bisa ditambahkan user study nanti (jika waktu cukup)

---

## 📝 STRUKTUR SKRIPSI YANG DISARANKAN

### **Bab 1: Pendahuluan**
- Latar belakang: Information overload, lack of transparency
- Rumusan masalah: Perlu sistem yang akurat DAN bisa dijelaskan
- Tujuan: Membangun hybrid BM25 + EBM dengan penjelasan lengkap
- Manfaat: Untuk pengguna (transparency), untuk praktik (akurasi)

### **Bab 2: Tinjauan Pustaka**
- Information retrieval (BM25)
- Explainable AI (EBM, XAI)
- Hybrid recommendation systems
- Book recommendation systems

### **Bab 3: Metodologi** (SUDAH ADA DRAFT)
- Arsitektur sistem (2 tahap)
- Dataset dan preprocessing
- BM25 indexing dan retrieval
- EBM training (TANPA bm25_score)
- EBM inference dan explanation
- Evaluasi (accuracy + explainability)

### **Bab 4: Implementasi**
- Tech stack
- Alur implementasi
- Optimasi (caching, batch processing)

### **Bab 5: Hasil dan Pembahasan**
- Evaluasi performa (RMSE, MAE, Precision@K, Recall@K, NDCG@K)
- Evaluasi explainability (coverage, consistency, fidelity)
- Analisis feature importance
- Contoh penjelasan untuk beberapa query
- Pembahasan trade-off dan limitasi

### **Bab 6: Kesimpulan**
- Ringkasan hasil
- Kontribusi penelitian
- Saran untuk penelitian lanjutan

---

## ⚠️ CATATAN PENTING

### **1. Sesuaikan dengan Draft Bab 3:**

Draft Bab 3 sudah jelas:
- **Line 104:** "Pada fase pelatihan EBM, skor BM25 tidak disertakan sebagai fitur"
- **Line 13:** Fitur training: "popularity, avg_rating_norm, pub_year_norm, semua genre_*"
- **Line 88:** EBM untuk re-ranking kandidat dari BM25

**Action:** Pastikan notebook mengikuti ini!

### **2. Perbaikan yang Perlu Dilakukan:**

1. ✅ Hapus Cell 4 (Compute BM25 Score untuk Training)
2. ✅ Update Cell 5 (EBM Training) untuk TIDAK menggunakan bm25_score
3. ✅ Update Cell 7 (Re-ranking) untuk menggunakan bm25_score hanya saat inferensi
4. ✅ Update explanation untuk menjelaskan bahwa BM25 dan EBM bekerja terpisah

### **3. Fokus Penulisan:**

- **Teknis:** Jelaskan arsitektur hybrid dengan jelas
- **Kontribusi:** Fokus pada explainability untuk end-user
- **Evaluasi:** Accuracy metrics + explainability metrics

---

## 🚀 NEXT STEPS

1. **Fix Notebook:**
   - Hapus proxy BM25 score computation
   - Update EBM training (tanpa bm25_score)
   - Update re-ranking untuk menggunakan bm25_score live

2. **Update Draft Bab 3:**
   - Pastikan konsisten dengan implementasi
   - Tambahkan penjelasan tentang separation BM25 dan EBM

3. **Fokus Penulisan:**
   - Jelaskan arsitektur hybrid dengan jelas
   - Fokus pada explainability sebagai kontribusi utama
   - Evaluasi lengkap (accuracy + explainability)

4. **Evaluasi:**
   - Metrik accuracy (RMSE, MAE, Precision@K, Recall@K, NDCG@K)
   - Metrik explainability (coverage, consistency, fidelity)
   - Contoh penjelasan untuk beberapa query

---

## 📚 REFERENSI UNTUK PENULISAN

1. **Explainable AI:**
   - Zhang & Chen (2020): "Explainable Recommendation: A Survey"
   - Lundberg & Lee (2017): "A Unified Approach to Interpreting Model Predictions" (SHAP)

2. **Hybrid Recommendation:**
   - Burke (2002): "Hybrid Recommender Systems: Survey and Experiments"

3. **BM25:**
   - Robertson & Zaragoza (2009): "The Probabilistic Relevance Framework: BM25 and Beyond"

4. **EBM:**
   - Nori et al. (2019): "InterpretML: A Unified Framework for Machine Learning Interpretability"

---

**Kesimpulan:** Fokus pada **Explainability + Hybrid Architecture** dengan evaluasi lengkap (accuracy + explainability). Ini memberikan kontribusi yang jelas untuk praktik (transparency) dan akademis (metodologi hybrid yang interpretable).

