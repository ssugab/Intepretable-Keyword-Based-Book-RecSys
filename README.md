# 📚 Interpretable Two-Stage Book Recommendation System (BM25 + EBM)

![Python](https://img.shields.io/badge/Python-3.8%2B-blue)
![Jupyter](https://img.shields.io/badge/Jupyter-Notebook-orange)
![Machine Learning](https://img.shields.io/badge/Machine%20Learning-Explainable%20AI-success)

## 📌 Overview
This project implements a **Two-Stage Search and Recommendation System** for books. Traditional search systems rely purely on text matching (e.g., BM25), which is blind to the actual quality of the retrieved items. On the other hand, modern recommendation systems (like Deep Learning / Collaborative Filtering) are highly accurate but act as "black-boxes", making it impossible to audit *why* a specific book was recommended.

This project bridges that gap by combining:
1. **BM25 (Information Retrieval):** Acts as a high-speed text retriever to fetch the top 100 most relevant candidates from a large corpus.
2. **EBM - Explainable Boosting Machine (Reranker):** A state-of-the-art "Glass-Box" Machine Learning model (GA2M) that reranks the candidates based on absolute quality (popularity, genre, publishing year, and their 2D interactions).

## ✨ Key Features
- **Two-Stage Architecture:** Fast $O(1)$ retrieval followed by intelligent reranking.
- **Hybrid Scoring:** A tunable $\alpha$ (Alpha) parameter to balance between **Text Relevance (BM25)** and **Book Quality (EBM)**.
- **Explainable AI (XAI):** Every single recommendation can be audited. The model provides a clear, quantitative breakdown (Local Explanation) of exactly which features pushed a book up or down the rankings.
- **Robust to Cold-Start:** Demonstrated resilience even when primary features (like popularity) are ablated or completely missing.

## 📊 Dataset & Preprocessing
The model is trained on the **UCSD Goodreads Dataset**. To ensure model reliability and simulate real-world conditions, the raw data underwent rigorous preprocessing:

1. **5-Core Filtering (Data Padat):** 
   The raw interaction data is extremely sparse. We applied K-Core filtering ($k=5$) to retain only users who have rated at least 5 books, and books that have received at least 5 ratings. 
   - **Result:** Shrunk the dataset to a dense **~13.4 Million interactions** and **~61,000 unique books**. This is the primary dataset used to train the EBM.

2. **Cold-Start Subset Extraction (Buku Baru):**
   To test the system's robustness against the "Cold-Start" problem (books with no popularity metrics), we created a custom Python script (`examples/create_buku_baru_subset.py`). This script extracts books with $<5$ ratings directly from the raw, unfiltered dataset.
   - **Result:** Successfully isolated books that act as perfect test subjects for ablation scenarios, proving EBM's capability to score items based purely on metadata when interaction history is absent.

*(Note: Due to size constraints, the `.json` and `.csv` datasets are not included in this repository. You can download the raw datasets from [UCSD Book Graph](https://sites.google.com/eng.ucsd.edu/ucsdbookgraph/home) and run the provided scripts to reproduce the subsets).*

## 🚀 How to Run
1. Clone this repository:
   ```bash
   git clone https://github.com/ssugab/Interpretable-Keyword-Based-Book-RecSys.git
   ```
2. Install the required dependencies:
   ```bash
   pip install -r requirements.txt
   ```
3. Open the Jupyter Notebook to explore the interactive demo:
   ```bash
   jupyter notebook demo_bm25_ebm_BERSIH.ipynb
   ```
4. Run all cells to launch the **Interactive Search & Audit UI**, which allows you to test queries, compare BM25 vs EBM, and audit the model's reasoning in real-time.

## 📈 Results & Evaluation
- **Precision@10 Improvement:** EBM significantly improves the quality of top-10 results for exploratory queries (Genre & Description) by filtering out irrelevant or low-quality books that "hacked" the BM25 lexical matching.
- **Feature Interactions (int5):** The inclusion of 2D cross-features (e.g., `Popularity x Genre`) widened the discriminative power of the model, breaking tie scores effectively compared to standard additive models (`int0`).

## 🛠️ Tech Stack
- **Data Manipulation:** `pandas`, `numpy`
- **Information Retrieval:** `rank_bm25`
- **Machine Learning (XAI):** `interpret` (InterpretML by Microsoft)
- **UI & Visualization:** `ipywidgets`, `matplotlib`

## 👨‍💻 Author
**[Bagus Satrio]**  
*Data Science / Machine Learning Enthusiast*  
[LinkedIn Profile] | [Portfolio Website]
