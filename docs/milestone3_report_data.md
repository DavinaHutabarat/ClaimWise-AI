# Data Komprehensif Laporan Tugas 3 (Milestone 3)
## Pembangunan Basis Pengetahuan Korpus & Vector Semantic Search — ClaimWise AI

Dokumen ini memuat rangkuman seluruh data numerik, spesifikasi teknis, parameter arsitektur, hasil kalibrasi, tabel evaluasi, dan daftar artefak visual yang dihasilkan pada Milestone 3. Data ini disusun untuk mempermudah penyusunan dokumen laporan PDF (`Grup{ID}-Tugas03.pdf`).

---

### 1. Identitas Tugas & Konteks Domain

- **Mata Kuliah:** 10S3001 Kecerdasan Buatan (+P) / Artificial Intelligence (+P)
- **Institusi:** Institut Teknologi Del — Fakultas Informatika dan Teknik Elektro
- **Program Studi:** Sarjana Sistem Informasi
- **Tahun Ajaran / Semester:** Gasal 2026/2027 (W07 – 14 Oktober 2026)
- **Topik Proyek:** ClaimWise AI — Enterprise AI Copilot untuk Klaim Asuransi Kesehatan
- **Perusahaan Domain:** Inhealth (Perusahaan Asuransi Kesehatan Fiktif)
- **Tag Rilis Git:** `v0.3-milestone3`
- **Branch Kerja:** `milestone-3-vector-search`

---

### 2. Ringkasan Statistik Korpus Enterprise

Korpus dibangun dari **14 dokumen korporat resmi sintetis** (format Markdown dan PDF resmi dengan running header/footer):

| No | Kode Dokumen | Nama Berkas Sumber | Judul Dokumen | Format Asli | Kata Mentah | Kata Bersih | Header/Footer Dihapus |
|---|---|---|---|:---:|:---:|:---:|:---:|
| 01 | INH-SOP-001 | `01_sop_intake_dokumen_klaim.md` | Intake dan Pemeriksaan Kelengkapan Dokumen Klaim | MD | 835 | 820 | 1 |
| 02 | INH-SOP-002 | `02_sop_validasi_polis_masa_tunggu_plafon.md` | Validasi Status Polis, Masa Tunggu, dan Plafon Manfaat | MD | 934 | 919 | 1 |
| 03 | INH-POL-003 | `03_kebijakan_penilaian_risiko_klaim.md` | Penilaian Risiko dan Sistem Triase Klaim Kesehatan | MD | 816 | 801 | 1 |
| 04 | INH-SOP-004 | `04_sop_fast_track_klaim_risiko_rendah.md` | Pemrosesan Klaim Jalur Cepat (Fast Track Processing) | MD | 693 | 679 | 1 |
| 05 | INH-SOP-005 | `05_sop_standard_review_dan_medical_review.md` | Penilaian Klaim Jalur Tinjauan Standar dan Tinjauan Medis | MD | 760 | 746 | 1 |
| 06 | INH-GDL-006 | `06_pedoman_investigasi_fraud.md` | Tata Kelola dan Teknik Penyelidikan Fraud Klaim Asuransi Kesehatan | MD | 666 | 652 | 1 |
| 07 | INH-POL-007 | `07_kebijakan_pencegahan_klaim_ganda_dan_tagihan_fiktif.md` | Pencegahan Klaim Ganda (Double Claiming) dan Penagihan Fiktif (Phantom Billing) | MD | 696 | 681 | 1 |
| 08 | INH-POL-008 | `08_matriks_wewenang_persetujuan.md` | Matriks Wewenang Persetujuan dan Limit Otorisasi Klaim Finansial | MD | 614 | 600 | 1 |
| 09 | INH-POL-009 | `09_kebijakan_konflik_kepentingan_dan_separation_of_duties.md` | Pemisahan Fungsi (Separation of Duties) dan Pencegahan Benturan Kepentingan | MD | 710 | 695 | 1 |
| 10 | INH-POL-010 | `10_kebijakan_sla_dan_penyelesaian_klaim.pdf` | Standar Tingkat Layanan (SLA) dan Batas Waktu Penyelesaian Klaim | PDF (2 hal) | 697 | 652 | 9 |
| 11 | INH-POL-011 | `11_kebijakan_beban_kerja_dan_shift_verifikator.pdf` | Manajemen Beban Kerja Harian dan Penjadwalan Shift Tim Verifikator Klaim | PDF (2 hal) | 731 | 686 | 9 |
| 12 | INH-GDL-012 | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah.pdf` | Petunjuk Penilaian Klaim Rawat Jalan, Rawat Inap, dan Tindakan Pembedahan | PDF (2 hal) | 815 | 770 | 9 |
| 13 | INH-POL-013 | `13_kebijakan_kerja_sama_rumah_sakit_rekanan.pdf` | Standar Operasional Kerja Sama Jaringan Rumah Sakit Rekanan | PDF (2 hal) | 742 | 697 | 9 |
| 14 | INH-FAQ-014 | `14_faq_nasabah_pengajuan_dan_penolakan_klaim.pdf` | Tanya Jawab Umum (FAQ) Seputar Pengajuan, Pemrosesan, dan Penolakan Klaim Kesehatan | PDF (3 hal) | 920 | 857 | 13 |
| **Total** | | | **14 Dokumen Korpus Terkurasi** | | **10.629** | **10.255** | **58** |

- **Rata-Rata Panjang Dokumen:** 732,5 kata bersih per dokumen.
- **Lokasi Berkas Mentah:** `data/corpus/raw/`
- **Lokasi Berkas Teks Bersih:** `data/corpus/processed/`
- **Berkas Manifest Korpus:** `data/corpus/processed/corpus_manifest.json`

---

### 3. Statistik Komparasi 3 Konfigurasi Chunking

Skema pemotongan teks dilakukan secara **word-aware rekursif** mengikuti hierarki: Bagian/Bab/Pasal $\rightarrow$ Paragraf $\rightarrow$ Kalimat $\rightarrow$ Kata:

| Parameter Metrik | Konfigurasi A (Granular) | Konfigurasi B (Moderat) | Konfigurasi C (Luas) |
|---|:---:|:---:|:---:|
| **Target Ukuran Chunk** | 100 kata | 200 kata | 300 kata |
| **Target Overlap** | 15 kata | 30 kata | 50 kata |
| **Total Chunks Terbentuk** | 128 chunks | 63 chunks | 45 chunks |
| **Rata-Rata Panjang Chunk** | 88,55 kata | 179,38 kata | 256,84 kata |
| **Panjang Minimum Chunk** | 28 kata | 75 kata | 77 kata |
| **Panjang Maksimum Chunk** | 119 kata | 200 kata | 306 kata |
| **% Berakhir di Batas Kalimat Sah** | **92,97%** | **95,24%** | **93,33%** |
| **Rata-Rata Overlap Riil Aktual** | 4,39 kata | 10,20 kata | 25,39 kata |

- **Berkas Hasil Komparasi:** `benchmarks/results/chunk_stats.csv`
- **Visualisasi Histogram:** `benchmarks/results/chunk_length_hist.png` (300 DPI)

---

### 4. Parameter Arsitektur Pipeline Embedding & Vector Store

- **Mesin Basis Data Vektor:** ChromaDB persisten (`chromadb.PersistentClient`)
- **Direktori Penyimpanan Persisten:** `chroma_db/`
- **Metrik Ruang Vektor:** Cosine Distance via HNSW (`{"hnsw:space": "cosine"}`)
- **Perhitungan Similarity:** $\text{Similarity} = 1 - \text{Cosine Distance} \in [0.0, 1.0]$
- **Normalisasi Vektor:** Normalisasi $L_2$ otomatis pada saat inferensi (`normalize_embeddings=True`)
- **Batch Size:** 32 teks per batch inferensi
- **Model Embedding yang Diuji:**
  1. `minilm` (`sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2`): Dimensi 384, dense symmetric similarity.
  2. `e5` (`intfloat/multilingual-e5-small`): Dimensi 384, asymmetric retrieval dengan prefix `query: ` dan `passage: `.
- **Koleksi yang Dibangun (6 Koleksi Persisten):**
  - `claimwise_minilm_A` (128 chunks, waktu: 2,18 dtk)
  - `claimwise_minilm_B` (63 chunks, waktu: 1,05 dtk)
  - `claimwise_minilm_C` (45 chunks, waktu: 0,77 dtk)
  - `claimwise_e5_A` (128 chunks, waktu: 3,52 dtk)
  - `claimwise_e5_B` (63 chunks, waktu: 3,62 dtk)
  - `claimwise_e5_C` (45 chunks, waktu: 3,92 dtk)

---

### 5. Hasil Tolok Ukur Temu Balik Semantik (Summary Metrics)

Dievaluasi terhadap **20 kueri bisnis** (15 in-domain: langsung, sinonim, ambigu; 5 out-of-domain):

| Nama Koleksi | Model | Cfg | Hit@1 | Hit@3 | Hit@5 | MRR | Rata-Rata Sim In-Domain | Rata-Rata Sim OOD | Similarity Gap |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `claimwise_minilm_A` | minilm | A | 0,5333 | 0,8667 | 1,0000 | 0,7189 | 0,6528 | 0,3011 | 0,3517 |
| `claimwise_minilm_B` | minilm | B | 0,6667 | 0,8000 | 0,8667 | 0,7356 | 0,5934 | 0,2866 | 0,3068 |
| `claimwise_minilm_C` | minilm | C | 0,4667 | 0,6000 | 0,9333 | 0,6067 | 0,5411 | 0,2706 | 0,2705 |
| **`claimwise_e5_A`** 🏆 | **e5** | **A** | **0,9333** | **0,9333** | **1,0000** | **0,9467** | **0,8770** | **0,8055** | **0,0715** |
| `claimwise_e5_B` | e5 | B | 0,8000 | 0,8667 | 1,0000 | 0,8667 | 0,8696 | 0,8085 | 0,0611 |
| `claimwise_e5_C` | e5 | C | 0,8000 | 0,9333 | 0,9333 | 0,8444 | 0,8619 | 0,8101 | 0,0518 |

- **Berkas Metrik Lengkap:** `benchmarks/results/summary_metrics.csv`
- **Berkas Log Detail per Kueri:** `benchmarks/results/per_query_results.csv`

---

### 6. Hasil Kalibrasi Threshold Penolakan Out-of-Domain

Threshold dikalibrasi pada split `calibration` (11 kueri) dan divalidasi pada split `test` (9 kueri) tanpa kebocoran data:

| Nama Koleksi | Model | Cfg | Threshold Optimal ($\theta^*$) | Calibration F1 | Test Precision | Test Recall | Test F1 | All Precision | All Recall | All F1 |
|---|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|:---:|
| `claimwise_minilm_A` | minilm | A | 0,3543 | 1,0000 | 1,0000 | 0,5000 | 0,6667 | 1,0000 | 0,8000 | 0,8889 |
| `claimwise_minilm_B` | minilm | B | 0,3533 | 1,0000 | 1,0000 | 0,5000 | 0,6667 | 1,0000 | 0,8000 | 0,8889 |
| `claimwise_minilm_C` | minilm | C | 0,4233 | 0,8571 | 0,5000 | 0,5000 | 0,5000 | 0,6667 | 0,8000 | 0,7273 |
| **`claimwise_e5_A`** 🏆 | **e5** | **A** | **0,8395** | **1,0000** | **0,6667** | **1,0000** | **0,8000** | **0,8333** | **1,0000** | **0,9091** |
| `claimwise_e5_B` | e5 | B | 0,8363 | 1,0000 | 0,6667 | 1,0000 | 0,8000 | 0,8333 | 1,0000 | 0,9091 |
| `claimwise_e5_C` | e5 | C | 0,8320 | 1,0000 | 0,6667 | 1,0000 | 0,8000 | 0,8333 | 1,0000 | 0,9091 |

- **Berkas Hasil Kalibrasi:** `benchmarks/results/threshold_calibration.csv`

---

### 7. Parameter Default Terpilih untuk RAG

- **Model Default:** `e5` (`intfloat/multilingual-e5-small`)
- **Konfigurasi Chunk Default:** `Konfigurasi A` (100 kata, 15 kata overlap)
- **Nama Koleksi Default:** `claimwise_e5_A`
- **Threshold Penolakan Default:** `0.8395`

---

### 8. Kasus Kegagalan Temu Balik (Error Analysis)

| ID Kueri | Teks Kueri | Target Dokumen | Dokumen Teratas Ditarik | Skor Sim | Analisis Penyebab |
|:---:|---|---|---|:---:|---|
| `Q06` | "Bagaimana tata cara pengajuan ganti rugi biaya rumah sakit secara mandiri?" | `01_sop_intake`, `14_faq_nasabah` | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah` | 0,8927 | Kesenjangan leksikal: kata kunci "biaya rumah sakit" memiliki densitas kata tinggi pada panduan klaim ranap/rajal. |
| `Q01` | "Bagaimana prosedur intake berkas formulir dan resume medis pada status Submitted?" | `01_sop_intake` | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah` (pada MiniLM) | 0,6345 | Representasi semantik umum antara bab koordinasi biaya di panduan bedah dengan SOP intake. |
| `Q03` | "Kriteria apa saja yang membuat klaim masuk ke jalur FastTrack risiko rendah?" | `04_sop_fast_track` | `03_kebijakan_penilaian_risiko_klaim` (pada MiniLM) | 0,7229 | Pasal 4 Kebijakan Risiko secara eksplisit menguraikan batas skor 0–24 untuk jalur FastTrack, sehingga similarity tinggi. |

---

### 9. Daftar Berkas Gambar Visualisasi (300 DPI)

1. `benchmarks/results/chunk_length_hist.png`: Distribusi panjang kata potongan per konfigurasi A, B, dan C.
2. `benchmarks/results/retrieval_performance_bars.png`: Diagram batang perbandingan Hit@3 (%) dan MRR (%) pada 6 koleksi.
3. `benchmarks/results/similarity_distribution_and_threshold.png`: Boxplot distribusi skor kemiripan in-domain vs OOD beserta garis threshold.
4. `benchmarks/results/hit3_heatmap.png`: Heatmap akurasi Hit@3 matriks Model $\times$ Konfigurasi Chunk.

---

### 10. Status Test Suite

- **Total Pengujian Berjalan:** **71 unit tests**
  - Milestone 1 (Search): 23 passed
  - Milestone 2 (GA Solver): 22 passed
  - Milestone 3 (Cleaning): 7 passed
  - Milestone 3 (Chunking): 8 passed
  - Milestone 3 (Vector Store & Persistence): 7 passed
  - Milestone 3 (Benchmark Metrics): 4 passed
- **Status Akhir:** **71 passed in 16.78s (100% lulus)**
