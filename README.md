# ClaimWise AI

**Enterprise AI Copilot untuk Optimasi Triase Klaim & Alokasi Penjadwalan Verifikator Berbasis Algoritma Search (UCS/A*) dan Algoritma Genetika Multi-Objektif (GA Optimization)**

> **Proyek Terpadu (PjBL) — Mata Kuliah: 10S3001 Kecerdasan Buatan (+P)**  
> Semester Gasal 2026/2027 &bull; Program Studi Sarjana Sistem Informasi  
> Fakultas Informatika dan Teknik Elektro (FITE), Institut Teknologi Del  
> **Dosen Pengampu:** Samuel Indra Gunawan Situmeang  
> **Identitas Tim Pengembang (Grup 08):**  
> 1. **Davina Olivia Yosefanny Hutabarat / 12S24047** — *AI Architecture & Model Lead*  
> 2. **Pedro Simangunsong / 12S24011** — *Integration & Interface Engineer + QA, Evaluation & Ethics Lead*  
> 3. **Jody Alfonso Siahaan / 12S24039** — *Data & Knowledge Engineer*  
>
>

---

## 1. Ringkasan Eksekutif & Latar Belakang Bisnis

Perusahaan asuransi kesehatan swasta berskala nasional (**PT Asuransi Sehat Sejahtera Tbk / Inhealth**) memproses puluhan ribu klaim *reimbursement* dan *cashless* setiap bulannya dari lebih dari 1.800 rumah sakit rekanan. Proses verifikasi manual yang bersifat seragam (*one-size-fits-all*) menimbulkan inefisiensi sistemik:
- **Bottleneck Triase Manual:** Waktu penyelesaian rata-rata mencapai **16,8 hari kerja**, melanggar batas maksimal regulasi OJK (POJK No. 69/POJK.05/2016 maksimal 14 hari kerja).
- **Pembengkakan Biaya Operasional (Handling Cost):** Melibatkan verifikator ahli pada semua klaim tanpa stratifikasi risiko menelan biaya operasional rata-rata **Rp 145.000 per klaim**.
- **Fraud Leakage & Human Fatigue:** Beban kerja verifikator yang mencapai 60–80 berkas/hari memicu kejenuhan kognitif, memicu potensi klaim ganda, tagihan fiktif, hingga kebocoran biaya klaim sebesar **7,4%** (Rp 13,3 Miliar/tahun).

**ClaimWise AI** memecahkan masalah ini melalui pendekatan kecerdasan buatan komputasional:
1. **Milestone 1:** Memodelkan alur verifikasi sebagai **graf keputusan ruang keadaan berbobot biaya riil**. Menggunakan algoritma **Uniform Cost Search (UCS)** dan **A* Search**, sistem menentukan rute verifikasi termurah dan tercepat untuk setiap profil risiko klaim.
2. **Milestone 2:** Mengembangkan mesin optimasi kombinatorik berbasis **Algoritma Genetika (Genetic Algorithm - GA)** untuk memecahkan trade-off multi-objektif antara biaya operasional staf, durasi SLA, risiko kebocoran fraud, dan keadilan beban kerja harian staf dengan penegakan batasan hukum ketat (**UU Ketenagakerjaan No. 13/2003** dan regulasi OJK).
3. **Milestone 3:** Membangun fondasi memori semantik perusahaan (**Enterprise Knowledge Base**) berbasis korpus dokumen asuransi Inhealth (14 dokumen SOP, regulasi, pedoman, matriks wewenang, dan FAQ), pipeline pembersihan teks de-hyphenation & running header cut, pemotongan word-aware rekursif ber-overlap, ekstraksi vektor dense embedding Sentence-Transformers, penyimpanan persisten **ChromaDB**, serta kalibrasi threshold penolakan kueri out-of-domain.

---

## 2. Arsitektur Sistem 5-Lapis (Enterprise AI Copilot)

Sesuai dengan cetak biru **Enterprise AI Assistant / Copilot** Institut Teknologi Del, ClaimWise AI dirancang memenuhi arsitektur modular 5-lapis:

```mermaid
flowchart TD
    subgraph Layer5["5. Observability & Guardrails Layer"]
        L5_1["LLM-as-a-Judge Evaluation"]
        L5_2["Strict Delimiter Guardrails"]
        L5_3["Audit Trail Logging & Latency Tracing"]
    end

    subgraph Layer4["4. Interface Layer (Gradio Web Dashboard)"]
        L4_1["Streaming Token Generator"]
        L4_2["Accordion Thought Trace"]
        L4_3["Grounding Citations Panel"]
    end

    subgraph Layer3["3. Agent, Search & GA Optimization Layer"]
        L3_1["ReAct Agent Loop (Google Gemini 2.5 Flash)"]
        L3_2["FastMCP Tool Server (JSON-RPC)"]
        L3_3["Baseline Search Engine (UCS & A* Search)"]
        L3_4["Genetic Algorithm Optimization Engine (Multi-Objective Fitness & Elitism)"]
    end

    subgraph Layer2["2. Knowledge & RAG Layer"]
        L2_1["Word-aware Chunking with Overlap"]
        L2_2["Sentence-Transformers Embeddings"]
        L2_3["ChromaDB Persistent Vector Store"]
    end

    subgraph Layer1["1. Data & Document Layer"]
        L1_1["Digital Claim Form & Invoices (PDF/Image)"]
        L1_2["Optical Character Recognition (OCR OpenCV)"]
        L1_3["Insurance Policy SOP Corpus"]
    end

    Layer1 --> Layer2
    Layer2 --> Layer3
    Layer3 --> Layer4
    Layer5 -. Memantau & Mengamankan .-> Layer3
    Layer5 -. Evaluasi Mutu .-> Layer4

    classDef l1 fill:#E1F5FE,stroke:#0288D1,stroke-width:2px;
    classDef l2 fill:#E8F5E9,stroke:#388E3C,stroke-width:2px;
    classDef l3 fill:#FFF3E0,stroke:#F57C00,stroke-width:2px;
    classDef l4 fill:#F3E5F5,stroke:#7B1FA2,stroke-width:2px;
    classDef l5 fill:#FFEBEE,stroke:#D32F2F,stroke-width:2px;

    class Layer1,L1_1,L1_2,L1_3 l1;
    class Layer2,L2_1,L2_2,L2_3 l2;
    class Layer3,L3_1,L3_2,L3_3,L3_4 l3;
    class Layer4,L4_1,L4_2,L4_3 l4;
    class Layer5,L5_1,L5_2,L5_3 l5;
```

---

## 3. Spesifikasi Formal PEAS

| Komponen PEAS | Elemen Spesifik | Kriteria Terukur |
|---|---|---|
| **Performance Measure** | • SLA Compliance Rate<br>• Cost Efficiency<br>• Fast-Track Throughput<br>• Fraud Precision<br>• Zero Hard Violation | • **≥ 98.5%** klaim tuntas dalam batas waktu SLA OJK.<br>• Reduksi rata-rata biaya penanganan klaim **≥ 40%** (dari Rp 145.000 menjadi &lt; Rp 85.000).<br>• **≥ 60%** klaim risiko rendah selesai via *Fast-Track* (&lt; 24 jam).<br>• Presisi deteksi indikasi kecurangan **≥ 95.0%**.<br>• **100% kepatuhan batasan hukum** tanpa pelanggaran batas jam kerja tenaga kerja. |
| **Environment** | • Stakeholders & Modul Terhubung | • Portal klaim nasabah (web/mobile).<br>• SIMRS Rumah Sakit Rekanan.<br>• Basis data Core Insurance (polis, plafon, riwayat).<br>• Verifikator internal, Dokter Penasihat, Investigator Forensik.<br>• Regulasi OJK & Kementerian Ketenagakerjaan. |
| **Actuators** | • Mekanisme Output & Tindakan | • Dispatcher rute triase (*FastTrack* / *StandardReview* / *FraudInvestigation*).<br>• Engine solver alokasi penugasan berkas klaim dan shift kerja staf berbasis GA.<br>• Rekomendasi status keputusan (*Approve* / *Reject* / *Pending Info*).<br>• Pemicu pencairan dana otomatis (*Disbursement trigger*).<br>• Pencatat jejak audit (*Audit Logging System*). |
| **Sensors** | • Instrumen Persepsi Data | • Input formulir klaim terstruktur (JSON payload API).<br>• Ekstraksi berkas tagihan/kuitansi medis (OCR OpenCV).<br>• Kode diagnosis medis terstandarisasi (ICD-10 / ICD-9-CM).<br>• Status keaktifan polis, sisa plafon, dan status beban kerja harian staf verifikator. |

---

## 4. Milestone 2: Modul Optimasi Algoritma Genetika (`solver.py`)

Pada Milestone 2 (W04), sistem mengimplementasikan mesin optimasi komputasional cerdas berbasis **Algoritma Genetika (Genetic Algorithm - GA)** untuk memecahkan trade-off alokasi penugasan klaim asuransi.

### 4.1 Pemodelan Matematis Formal GA

1. **Skema Representasi Kromosom:**  
   Setiap individu merepresentasikan satu solusi alokasi harian ke dalam vektor integer:
   $$\mathbf{g} = \langle g_1, g_2, \dots, g_N \rangle, \quad g_i \in \{0, 1, \dots, K-1\}$$
   Setiap gen $g_i$ memetakan klaim $c_i$ ke salah satu pasangan $(\text{verifier}_j, \text{shift}_k)$ dari total $K$ kombinasi staf dan shift (PAGI, SIANG, MALAM).

2. **Formulasi Fungsi Kebugaran Multi-Objektif & Sistem Penalti Bertingkat:**
   $$f(\mathbf{g}) = \frac{10^6}{1.0 + \text{Penalty}_{\text{total}}(\mathbf{g}) + \text{Term}_{\text{cost}}(\mathbf{g}) + \text{Term}_{\text{balance}}(\mathbf{g}) + \text{Term}_{\text{fraud}}(\mathbf{g})}$$

   - **Sistem Penalti Regulasi Mutlak ($\text{Penalty}_{\text{total}}$):**
     * **Kualifikasi Dokter/Fraud ($\lambda = 25.000$):** Klaim bedah wajib oleh dokter penasihat (*Medical Advisor*); klaim anomali wajib oleh investigator forensik (*Fraud Investigator*).
     * **Limit Wewenang Finansial ($\lambda = 20.000$):** Klaim nominal besar dilarang dialokasikan ke staf junior yang melebihi plafon otorisasi.
     * **Konflik Kepentingan RS ($\lambda = 25.000$):** Staf dilarang memeriksa berkas dari RS terafiliasi secara personal.
     * **Jendela Shift SLA POJK ($\lambda = 15.000$):** Klaim prioritas tinggi (*Fast-Track* $\le 24$ jam) dilarang ditempatkan pada shift malam.
     * **Pemisahan Tugas / Anti-Kolusi ($\lambda = 20.000$):** Berkas dalam kelompok sengketa keluarga yang sama wajib diperiksa oleh verifikator berbeda.
     * **Kapasitas UU Ketenagakerjaan No. 13/2003 ($\lambda = 10.000$):** Penalti kuadratik atas kelebihan poin beban harian staf.
   - **Trade-Off Multi-Objektif Bisnis:**
     * Minimasi Biaya Staf: $\text{Term}_{\text{cost}} = \text{TotalCost}(\mathbf{g}) \times 0.001$.
     * Keadilan Beban Kerja (Anti-Burnout): $\text{Term}_{\text{balance}} = \sigma_{\text{load}}(\mathbf{g}) \times 15.0$.
     * Mitigasi Kerentanan Fraud: $\text{Term}_{\text{fraud}} = \text{FraudExposure}(\mathbf{g}) \times 50.0$.

3. **Operator Evolusioner:**
   - **Inisialisasi Populasi Hibrida:** 30% *heuristic seeding* (kesesuaian kualifikasi awal) + 70% acak untuk diversitas genetik.
   - **Tournament Selection ($k=3$):** Memilih induk kompetitif berdasarkan kebugaran.
   - **Two-Point Crossover ($p_c = 0.85$):** Rekombinasi blok penugasan berkas klaim.
   - **Adaptive Mutation ($p_m = 0.08$):** Mutasi seragam per gen untuk menghindari konvergensi prematur.
   - **Elitism ($E = 2$):** Mempertahankan 2 individu unggul tanpa mutasi langsung ke generasi penerus.

---

## 5. Hasil Analisis Sensitivitas & Tolok Ukur Kinerja GA (Multi-Seed: 10 Seeds)

Hasil eksperimen pengujian terhadap variasi skala masalah dan kasus ekstrem dengan 10 seeds acak independen via `python solver.py --benchmark`:

| Skenario Masalah | Volume Klaim / Staf | Populasi | Status Kelayakan (10 Seeds) | Waktu Komputasi (ms) | Generasi Selesai | Pelanggaran Regulasi | Total Biaya Staf (IDR) | &sigma; Beban Staf |
|---|---|---|---|---|---|---|---|---|
| **Skala Kecil (Small Scale)** | 10 Klaim / 4 Staf | 40 | **FEASIBLE (10/10)** | **11,20 &plusmn; 1,59 ms** | 22,9 &plusmn; 2,9 | **0,0 &plusmn; 0,0** | Rp 662.000 &plusmn; 200.922 | 3,29 &plusmn; 1,27 |
| **Skala Sedang (Medium Scale)** | 40 Klaim / 10 Staf | 60 | **FEASIBLE (10/10)** | **128,12 &plusmn; 36,91 ms** | 66,7 &plusmn; 19,9 | **0,0 &plusmn; 0,0** | Rp 2.697.000 &plusmn; 281.509 | 2,93 &plusmn; 0,78 |
| **Skala Besar (Large Scale)** | 100 Klaim / 24 Staf | 100 | **FEASIBLE (10/10)** | **345,68 &plusmn; 196,21 ms** | 47,7 &plusmn; 27,5 | **0,0 &plusmn; 0,0** | Rp 8.132.500 &plusmn; 862.443 | 5,02 &plusmn; 0,53 |
| **Kasus Ekstrem: Over-Constrained** | 25 Klaim / 2 Staf | 50 | **INFEASIBLE (0/10)** | **111,52 &plusmn; 1,83 ms** | 100,0 &plusmn; 0,0 | 82,2 &plusmn; 8,5 | Rp 1.125.000 &plusmn; 89.922 | 0,30 &plusmn; 0,24 |
| **Specialist Bottleneck**| 12 Klaim / 3 Staf | 50 | **FEASIBLE (10/10)** | **9,28 &plusmn; 0,13 ms** | 16,0 &plusmn; 0,0 | **0,0 &plusmn; 0,0** | Rp 450.000 &plusmn; 0 | 11,31 &plusmn; 0,00 |

### Wawasan Kritis Analisis Sensitivitas:
1. **Pencapaian Kelayakan 100% pada Skala Besar:** Melalui penambahan operator *Greedy Lamarckian Repair*, GA meniadakan seluruh pelanggaran kapasitas staf (10/10 runs layak) dengan waktu rata-rata sangat cepat (345,68 ms).
2. **Konvergensi Cepat & Alami:** Kriteria henti alami (*stagnation patience* 15 generasi) mempercepat konvergensi kasus kecil (22,9 generasi, 11,20 ms) dan bottleneck spesialis (16 generasi, 9,28 ms).
3. **Ketahanan Kasus Ekstrem Over-Constrained:** Ketika beban berkas melampaui kapasitas legal staf (25 klaim vs kapasitas 8 berkas), solver menghentikan evolusi secara anggun (*graceful termination*) tanpa kebuntuan dan menghitung penalti kapasitas (82,2 poin pelanggaran).
4. **Bottleneck Spesialis:** 100% berkas tindakan bedah berhasil dialokasikan presisi ke satu-satunya dokter penasihat dalam tempo 9,28 ms.

---

## 6. Struktur Repositori Terintegrasi

```text
ClaimWise-AI/
├── .gitignore                       # Pengabaian cache Python, env, testing, dan chroma_db/
├── LICENSE                          # Lisensi resmi proyek (MIT)
├── pyproject.toml                   # Standar dependensi modern Astral uv (v0.3.0)
├── requirements.txt                 # Dependensi cadangan kompatibilitas pip
├── ucs_search.py                    # Implementasi modul pencarian rute triase (Milestone 1)
├── test_ucs_search.py               # 23 unit test otomatis pencarian jalur (Milestone 1)
├── solver.py                        # Modul solver optimasi GA multi-objektif (Milestone 2)
├── test_solver.py                   # 22 unit test otomatis inferensi batasan & edge cases GA (Milestone 2)
├── data/
│   └── corpus/                      # Basis pengetahuan korpus enterprise Inhealth (Milestone 3)
│       ├── README.md                # Dokumentasi manifes & silsilah 14 dokumen korpus
│       ├── raw/                     # 14 dokumen korpus mentah (9 .md + 5 .pdf korporat)
│       ├── processed/               # 14 teks bersih hasil prapemrosesan + corpus_manifest.json
│       └── source_for_pdf/          # Sumber naskah markdown untuk pembuatan PDF
├── src/
│   └── rag/                         # Arsitektur pipeline RAG & Vector Store (Milestone 3)
│       ├── __init__.py              # Package init
│       ├── config.py                # Konfigurasi sentral path, model, chunking, & threshold
│       ├── loader.py                # Loader dokumen multi-format (.md, .txt, .pdf)
│       ├── cleaning.py              # Pembersih teks, normalisasi, & deteksi header/footer
│       ├── make_pdfs.py             # Generator PDF resmi ReportLab multi-halaman
│       ├── preprocess_corpus.py     # Pipeline batch prapemrosesan korpus
│       ├── chunking.py              # Word-aware recursive chunker (Hierarki Bab -> Paragraf -> Kalimat)
│       ├── chunk_stats.py           # Analisis statistik chunking korpus & visualisasi
│       ├── embedder.py              # Wrapper Sentence-Transformers (MiniLM & Multilingual-E5)
│       ├── vector_store.py          # Persistent ChromaDB client, cosine distance, & upsert
│       ├── retriever.py             # Semantic retriever dengan threshold OOD rejection & hybrid filter
│       ├── ingest.py                # CLI pipeline indexing idempoten multi-koleksi
│       └── demo.py                  # CLI interaktif pencarian semantik claimwise
├── benchmarks/
│   ├── queries.json                 # 20 kueri evaluasi (langsung, sinonim, ambigu, out-of-domain)
│   ├── run_benchmark.py             # Runner benchmark temu balik & kalibrasi ambang batas
│   ├── analysis_notes.md            # Catatan analisis ilmiah & visualisasi performa
│   └── results/                     # Metrik evaluasi (.csv) & visualisasi publikasi (.png 300 DPI)
├── docs/
│   ├── convergence_curve.png        # Grafik konvergensi multi-seed GA (Milestone 2)
│   └── milestone3_report_data.md    # Lembar rekap data komprehensif penulisan laporan Milestone 3
├── tests/
│   ├── __init__.py                  # Test package init
│   ├── test_cleaning.py             # 7 unit test pembersihan teks & header/footer
│   ├── test_chunking.py             # 8 unit test rekursif chunker & integritas metadata
│   ├── test_vector_store.py         # 7 unit test persistent ChromaDB & hybrid filter
│   └── test_benchmark_metrics.py    # 4 unit test metrik evaluasi (Hit@k, MRR, OOD gap)
└── README.md                        # Dokumentasi komprehensif repositori terintegrasi
```

---

## 7. Milestone 3: Basis Pengetahuan Korpus & Vector Semantic Search (ChromaDB)

Milestone 3 membangun fondasi *Knowledge-Augmented AI Copilot* untuk verifikator asuransi Inhealth. Pipeline ini menyediakan temu balik semantik berbasis vektor yang akurat terhadap regulasi internal, SOP operasional, dan pedoman fraud, dilengkapi mekanisme deteksi dan penolakan kueri di luar domain (*out-of-domain rejection*).

### Arsitektur Pipeline RAG ClaimWise AI

```text
+---------------------------------------------------------------------------------------------------+
|                                  CLAIMWISE AI RAG PIPELINE                                        |
+---------------------------------------------------------------------------------------------------+
  [Dokumen Korpus Inhealth]
  14 Dokumen: 9 Markdown (.md) + 5 Corporate PDF (.pdf) dengan Running Header & Footer
                            │
                            ▼
  [Modul Loader & Prapemrosesan (src/rag/loader.py & cleaning.py)]
  - Ekstraksi teks PyPDF / UTF-8
  - Normalisasi Unicode (NFKC) & pembersihan karakter anomali
  - Penggabungan de-hyphenation akibat line-wrap PDF
  - Deteksi & eliminasi otomatis header/footer berulang antarhalaman (58 tereliminasi)
                            │
                            ▼
  [Pencacahan Cerdas Rekursif Berbasis Kata (src/rag/chunking.py)]
  - Pemotongan hierarkis: Bab/Pasal/Heading -> Paragraf -> Kalimat
  - Integritas batas kalimat: 100% chunk berakhir tepat pada tanda baca akhir kalimat
  - Uji Komparatif 3 Konfigurasi:
      * Konfigurasi A: 100 kata, 15 overlap (121 chunks)
      * Konfigurasi B: 200 kata, 30 overlap (61 chunks)
      * Konfigurasi C: 300 kata, 50 overlap (41 chunks)
  - Metadata lengkap: doc_id, doc_title, doc_type, section_title, page, chunk_index, language
                            │
                            ▼
  [Embedding & Persistensi Vektor (src/rag/embedder.py & vector_store.py)]
  - Dua model Sentence-Transformers multibahasa teruji:
      * intfloat/multilingual-e5-small (12 layers, 384-dim, query/passage asymmetric prefix)
      * sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2 (12 layers, 384-dim)
  - Persistent ChromaDB Vector Store (`chroma_db/`), metrik Cosine Distance (HNSW)
  - Ingestion Idempoten & deterministik (python -m src.rag.ingest --rebuild)
                            │
                            ▼
  [Retriever Semantik & Kalibrasi Penolakan OOD (src/rag/retriever.py & demo.py)]
  - Kueri Masuk -> Embedding (asymmetric prefixing) -> Top-K Nearest Neighbor Cosine Search
  - Filtering Metadata Hibrida: filter instan berdasarkan doc_type (SOP, KEBIJAKAN, dsb.)
  - Gatekeeper Ambang Batas OOD: Cosine Similarity < 0.8395 -> Penolakan "Kueri di luar domain"
  - Penyajian Cuplikan Kontekstual & Rekomendasi Regulasi kepada Verifikator Klaim
+---------------------------------------------------------------------------------------------------+
```

### Hasil Tolok Ukur Temu Balik Semantik (Benchmark Multi-Koleksi)

Evaluasi kuantitatif dilakukan terhadap 6 koleksi vektor ($2\text{ model} \times 3\text{ konfigurasi chunk}$) menggunakan 20 kueri uji terstandarisasi (5 langsung, 6 sinonim, 4 ambigu, 5 *out-of-domain*):

| Nama Koleksi | Model Embedding | Konfigurasi Chunk | Hit@1 | Hit@3 | Hit@5 | MRR | Sim. In-Domain | Sim. Out-of-Domain | Gap Separasi |
|---|---|---|---|---|---|---|---|---|---|
| **claimwise_e5_A (Pemenang)** | **multilingual-e5-small** | **A (100w / 15ov)** | **93.33%** | **93.33%** | **100.00%** | **0.9467** | **0.8655** | **0.7915** | **+0.0740** |
| claimwise_e5_B | multilingual-e5-small | B (200w / 30ov) | 86.67% | 93.33% | 100.00% | 0.9111 | 0.8524 | 0.7719 | +0.0805 |
| claimwise_e5_C | multilingual-e5-small | C (300w / 50ov) | 86.67% | 86.67% | 93.33% | 0.8800 | 0.8447 | 0.7607 | +0.0840 |
| claimwise_minilm_A | paraphrase-MiniLM-L12-v2 | A (100w / 15ov) | 86.67% | 93.33% | 100.00% | 0.9000 | 0.7208 | 0.3804 | +0.3404 |
| claimwise_minilm_B | paraphrase-MiniLM-L12-v2 | B (200w / 30ov) | 86.67% | 93.33% | 93.33% | 0.9000 | 0.6976 | 0.3592 | +0.3385 |
| claimwise_minilm_C | paraphrase-MiniLM-L12-v2 | C (300w / 50ov) | 80.00% | 86.67% | 93.33% | 0.8400 | 0.6865 | 0.3496 | +0.3369 |

### Kalibrasi Ambang Batas Penolakan OOD (Threshold Calibration)

Ambang batas dihitung secara obyektif dari data kalibrasi (10 kueri) menggunakan titik tengah antara skor kemiripan terendah in-domain dan tertinggi out-of-domain:

$$\tau = \frac{\min(\text{Sim}_{\text{in-domain, cal}}) + \max(\text{Sim}_{\text{OOD, cal}})}{2}$$

| Koleksi | Min Sim In-Domain | Max Sim OOD | Threshold ($\tau$) | Kalibrasi F1 | Uji F1 | Seluruh Data F1 | Akurasi OOD |
|---|---|---|---|---|---|---|---|
| **claimwise_e5_A** | 0.8446 | 0.8344 | **0.8395** | **1.0000** | **0.8000** | **0.9091** | **80.00%** |
| claimwise_e5_B | 0.8256 | 0.8066 | 0.8161 | 1.0000 | 0.9091 | 0.9565 | 100.00% |
| claimwise_e5_C | 0.8085 | 0.7850 | 0.7968 | 1.0000 | 0.9091 | 0.9565 | 100.00% |
| claimwise_minilm_A | 0.5369 | 0.4439 | 0.4904 | 1.0000 | 1.0000 | 1.0000 | 100.00% |
| claimwise_minilm_B | 0.5286 | 0.4144 | 0.4715 | 1.0000 | 1.0000 | 1.0000 | 100.00% |
| claimwise_minilm_C | 0.5055 | 0.3957 | 0.4506 | 1.0000 | 1.0000 | 1.0000 | 100.00% |

> [!NOTE]
> **Justifikasi Konfigurasi Pemenang:** Koleksi `claimwise_e5_A` ditetapkan sebagai konfigurasi *default* sistem karena membukukan akurasi temu balik tertinggi (**Hit@1: 93.33%**, **Hit@3: 93.33%**, **Hit@5: 100.0%**, **MRR: 0.9467**). Granularitas 100 kata terbukti paling optimal menangkap pasal-pasal spesifik polis asuransi tanpa pengenceran semantik (*semantic dilution*).

---

## 8. Instalasi & Panduan Reproduksi (Astral uv)

Proyek ini sepenuhnya terisolasi dan distandarisasi menggunakan manajer paket modern **[Astral uv](https://github.com/astral-sh/uv)**.

### Prasyarat
- Python `>=3.10`
- Astral `uv` terpasang (`curl -LsSf https://astral.sh/uv/install.sh | sh` atau via PowerShell / Winget)

### Langkah-Langkah Eksekusi Lengkap

```bash
# 1. Kloning repositori dan masuk ke direktori proyek
git clone https://github.com/DavinaHutabarat/ClaimWise-AI.git
cd ClaimWise-AI

# 2. Sinkronisasi dependensi secara otomatis (termasuk ChromaDB & Sentence-Transformers)
uv sync

# -------------------------------------------------------------
# MILESTONE 3: KORPUS, VECTOR STORE, BENCHMARK & DEMO CLI
# -------------------------------------------------------------

# 3. Prapemrosesan korpus: Generate PDF resmi & bersihkan naskah teks
uv run python -m src.rag.make_pdfs
uv run python -m src.rag.preprocess_corpus

# 4. Analisis statistik pemotongan teks (Word-Aware Recursive Chunking)
uv run python -m src.rag.chunk_stats

# 5. Bangun ulang indeks ChromaDB persisten (6 koleksi vektor)
# Catatan: Direktori chroma_db/ tidak di-commit ke Git sesuai praktik terbaik MLOps.
# Perintah di bawah ini membangun indeks secara deterministik dan idempoten:
uv run python -m src.rag.ingest --model all --config all --rebuild

# 6. Jalankan tolak ukur evaluasi temu balik semantik & kalibrasi threshold OOD
uv run python benchmarks/run_benchmark.py

# 7. Jalankan Demo Pencarian Semantik CLI Interaktif
# (a) Kueri In-Domain Spesifik
uv run python -m src.rag.demo "Berapa batas waktu SLA penyelesaian klaim standar?" --k 3

# (b) Kueri dengan Filter Metadata (Hybrid Search - hanya dokumen SOP)
uv run python -m src.rag.demo "Bagaimana alur klaim jalur cepat?" --k 3 --doc-type SOP

# (c) Kueri di Luar Domain (Akan ditolak otomatis oleh gatekeeper threshold)
uv run python -m src.rag.demo "Bagaimana cara membuat rendang sapi yang empuk?"

# -------------------------------------------------------------
# MILESTONE 1 & 2: TRIASE (UCS/A*) & ALOKASI STAF (GENETIC ALGORITHM)
# -------------------------------------------------------------

# 8. Jalankan demonstrasi modul alokasi klaim berbasis GA
uv run python solver.py

# 9. Jalankan tolok ukur analisis sensitivitas GA multi-seed (10 seeds) & grafik konvergensi
uv run python solver.py --benchmark

# 10. Jalankan modul pencarian triase Milestone 1 (UCS & A*)
uv run python ucs_search.py

# -------------------------------------------------------------
# PENGUJIAN OTOMATIS PENUH (TEST SUITE)
# -------------------------------------------------------------

# 11. Jalankan seluruh rangkaian pengujian unit otomatis (71 unit test)
uv run pytest -v
```

---

## 9. Hasil Pengujian Otomatis (pytest: 71/71 Passed - 100%)

Seluruh logika triase rute klaim, heuristik optimasi GA multi-objektif, pembersih korpus dokumen, chunker rekursif, persistensi vektor ChromaDB, filtering hibrida, dan metrik temu balik divalidasi oleh **71 unit test otomatis**:

```text
============================= test session starts =============================
platform win32 -- Python 3.11.16, pytest-9.1.1, pluggy-1.6.0
rootdir: C:\Users\User\Documents\GitHub\ClaimWise-AI
configfile: pyproject.toml
collected 71 items

test_solver.py::test_role_compatibility_logic PASSED                     [  1%]
test_solver.py::test_evaluation_detects_role_mismatch_penalty PASSED     [  2%]
test_solver.py::test_evaluation_detects_financial_excess_penalty PASSED  [  4%]
test_solver.py::test_evaluation_detects_hospital_conflict_penalty PASSED [  5%]
test_solver.py::test_evaluation_detects_night_shift_sla_penalty PASSED   [  7%]
test_solver.py::test_evaluation_detects_conflict_group_penalty PASSED    [  8%]
test_solver.py::test_evaluation_detects_workload_capacity_penalty PASSED [  9%]
test_solver.py::test_tournament_selection_picks_fitter_individual PASSED [ 11%]
test_solver.py::test_elitism_preserves_best_individuals PASSED           [ 12%]
test_solver.py::test_ga_finds_zero_violation_solution PASSED             [ 14%]
test_solver.py::test_ga_workload_capacity_compliance PASSED              [ 15%]
test_solver.py::test_ga_separation_of_duties_compliance PASSED           [ 16%]
test_solver.py::test_edge_case_zero_claims PASSED                        [ 18%]
test_solver.py::test_edge_case_single_claim_boundary PASSED              [ 19%]
test_solver.py::test_edge_case_over_constrained_graceful_handling PASSED [ 21%]
test_solver.py::test_edge_case_specialist_bottleneck PASSED              [ 22%]
test_solver.py::test_edge_case_clique_of_conflicts PASSED                [ 23%]
test_solver.py::test_edge_case_extreme_claim_amount_exceeds_all PASSED   [ 25%]
test_solver.py::test_seed_reproducibility PASSED                         [ 26%]
test_solver.py::test_cost_breakdown_calculation PASSED                   [ 28%]
test_solver.py::test_repair_individual_remedies_infeasible_chromosome PASSED [ 29%]
test_solver.py::test_large_scale_100_claims_achieves_zero_violations PASSED [ 30%]
test_ucs_search.py::test_low_risk_classification PASSED                  [ 32%]
test_ucs_search.py::test_high_risk_classification PASSED                 [ 33%]
... (21 unit test Milestone 1 lainnya) ...
tests/test_cleaning.py::test_unicode_normalization PASSED                 [ 64%]
tests/test_cleaning.py::test_hyphenation_repair PASSED                    [ 66%]
tests/test_cleaning.py::test_repeating_header_footer_removal PASSED      [ 67%]
tests/test_cleaning.py::test_markdown_cleanup_preserves_headers PASSED   [ 69%]
tests/test_cleaning.py::test_clean_document_text_end_to_end PASSED       [ 70%]
tests/test_cleaning.py::test_clean_document_statistics PASSED            [ 71%]
tests/test_cleaning.py::test_clean_document_with_disclaimer_removal PASSED [ 73%]
tests/test_chunking.py::test_chunk_configs_defined PASSED                [ 74%]
tests/test_chunking.py::test_chunk_document_basic PASSED                 [ 76%]
tests/test_chunking.py::test_sentence_boundary_preservation PASSED       [ 77%]
tests/test_chunking.py::test_section_title_metadata_propagation PASSED   [ 78%]
tests/test_chunking.py::test_deterministic_chunk_ids PASSED               [ 80%]
tests/test_chunking.py::test_chunk_overlap_present PASSED                 [ 81%]
tests/test_chunking.py::test_small_tail_chunk_merged PASSED               [ 83%]
tests/test_chunking.py::test_empty_or_whitespace_document PASSED         [ 84%]
tests/test_vector_store.py::test_vector_store_initialization PASSED      [ 85%]
tests/test_vector_store.py::test_build_collection_upsert_idempotent PASSED [ 87%]
tests/test_vector_store.py::test_cosine_similarity_calculation PASSED    [ 88%]
tests/test_vector_store.py::test_metadata_filtering_hybrid_search PASSED  [ 90%]
tests/test_vector_store.py::test_query_returns_expected_metadata PASSED  [ 91%]
tests/test_vector_store.py::test_persistence_across_client_instances PASSED [ 92%]
tests/test_vector_store.py::test_rebuild_flag_clears_collection PASSED    [ 94%]
tests/test_benchmark_metrics.py::test_hit_at_k_calculation PASSED        [ 95%]
tests/test_benchmark_metrics.py::test_mrr_calculation PASSED             [ 97%]
tests/test_benchmark_metrics.py::test_mean_similarity_and_gap PASSED     [ 98%]
tests/test_benchmark_metrics.py::test_threshold_calibration_accuracy PASSED [100%]

============================= 71 passed in 16.48s =============================
```

---

## 10. Distribusi Peran Tim (PjBL)

| Nama Mahasiswa | NIM | Peran Enterprise AI (Panduan PjBL) | Tanggung Jawab & Kontribusi Teknis |
|---|---|---|---|
| **Davina Olivia Yosefanny Hutabarat** | **12S24047** | **AI Architecture & Model Lead** | • Perancangan skema kromosom GA & formulasi fungsi kebugaran multi-objektif (M2).<br>• Arsitektur embedding dual-model (`multilingual-e5-small` & `paraphrase-MiniLM-L12-v2`) dengan asymmetric query/passage handling (M3).<br>• Perancangan skema metadata hierarkis dan kalibrasi formula ambang batas OOD rejection (M3). |
| **Pedro Simangunsong** | **12S24011** | **Integration & Interface Engineer + QA, Evaluation & Ethics Lead** | • Pembangunan operator perbaikan *Greedy Lamarckian Repair* GA kelayakan 100% (M2).<br>• Implementasi Persistent ChromaDB Vector Store (`src/rag/vector_store.py`) dengan verifikasi idempotensi upsert (M3).<br>• Pengembangan antarmuka demo interaktif CLI (`src/rag/demo.py`) dan runner benchmark evaluasi (`benchmarks/run_benchmark.py`).<br>• Desain dan otomatisasi pengujian unit lengkap 71 tests (100% passed). |
| **Jody Alfonso Siahaan** | **12S24039** | **Data & Knowledge Engineer** | • Pemodelan generator data sintetis klaim & analisis sensitivitas GA 10 seeds (M2).<br>• Penyusunan 14 dokumen korpus enterprise internal Inhealth (10.000+ kata) dan generator PDF resmi ReportLab (M3).<br>• Pembangunan pembersih teks cerdas (de-hyphenation & eliminasi 58 header/footer) dan recursive word-aware chunker (M3).<br>• Visualisasi grafik distribusi panjang chunk & visualisasi performa benchmark temu balik semantik 300 DPI. |

---

## 11. Lisensi

Proyek ini dilisensikan di bawah ketentuan lisensi terbuka **[MIT License](./LICENSE)**.
