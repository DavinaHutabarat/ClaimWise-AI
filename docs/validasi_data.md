# Validasi Data, Batasan Sistem, dan Rencana Validasi Operasional

Dokumen ini disusun untuk memperjelas pemisahan antara **data seed ilustratif** yang digunakan dalam prototipe akademik ClaimWise AI dengan **data operasional nyata**, merangkum komponen yang sudah divalidasi secara empiris, serta memetakan rencana validasi produksi.

---

## 1. Pemisahan Data Seed Ilustratif vs Logika Tervalidasi

| Komponen Data / Artefak | Status Data | Sumber / Lokasi | Keterangan |
|---|---|---|---|
| **Tabel `policies` (5 polis: `POL-1001` s.d. `POL-1005`)** | **Data Seed Ilustratif** | `mcp_server.py` (`_seed_rows()`) &rarr; `data/claimwise.db` | Data sintetis buatan tim untuk merepresentasikan variasi status `ACTIVE`, `EXPIRED`, `SUSPENDED`, masa tunggu belum selesai (`POL-1002`), dan plafon hampir habis (`POL-1004`). **Bukan data nasabah nyata Inhealth.** |
| **Tabel `claims` (6 klaim: `CLM-00001` s.d. `CLM-00006`)** | **Data Seed Ilustratif** | `mcp_server.py` (`_seed_rows()`) &rarr; `data/claimwise.db` | Berisi variasi `OUTPATIENT`, `INPATIENT`, `SURGICAL`, `FRAUD_SUSPECT`, skor risiko, dan tanggal pengajuan relatif (`_days_ago`) untuk menguji SLA 14 hari kerja. |
| **Tabel `verifiers` (5 staf: `V-01` s.d. `V-05`)** | **Data Seed Ilustratif** | `mcp_server.py` (`_seed_rows()`) &rarr; `data/claimwise.db` | Memodelkan peran `JUNIOR`, `SENIOR`, `MEDICAL_ADVISOR`, `FRAUD_INVESTIGATOR`, afiliasi RS, dan beban harian saat ini. |
| **Korpus 14 Dokumen SOP/Kebijakan/FAQ (`INH-*`)** | **Korpus Sintetis Akademik** | `data/corpus/raw/` &amp; `data/corpus/processed/` | 14 dokumen sintetis (10.255 kata bersih) yang disusun sesuai standar tata kelola klaim dan POJK No. 69/POJK.05/2016 untuk keperluan PjBL. |
| **Bobot Graf Triase (`EDGES`, `HEURISTIC`) &amp; Parameter GA** | **Parameter Model Ilustratif** | `mcp_server.py`, `ucs_search.py`, `solver.py` | Estimasi bobot biaya staf dan durasi SLA per tahap triase dari Milestone 1 &amp; 2; `LOW_RISK_THRESHOLD = 0.35` dan `FRAUD_RISK_THRESHOLD = 0.65` diselaraskan dengan dokumen kebijakan korpus. |
| **Label UI Dashboard** | **Transparansi Eksplisit** | `app.py` (banner header &amp; status sistem) | Dashboard menampilkan badge **"Data Operasional: Data Seed Ilustratif"** secara permanen agar staf/penilai tidak keliru menganggap data demo sebagai data produksi. |

---

## 2. Hal yang Sudah Divalidasi

1. **Pencarian Rute Triase &amp; Optimasi GA (Milestone 1 &amp; 2):**
   - 23 unit test `test_ucs_search.py` dan 22 unit test `test_solver.py` lulus; kesetaraan biaya optimal A* = UCS dan sifat *admissible &amp; consistent* heuristik diverifikasi otomatis di `tests/test_mcp_server.py`.
2. **Pipeline RAG &amp; Kalibrasi Threshold E5 (Milestone 3 &amp; Penyelarasan M5):**
   - 26 unit test RAG (`test_cleaning.py`, `test_chunking.py`, `test_vector_store.py`, `test_benchmark_metrics.py`) lulus.
   - Benchmark 6 koleksi terhadap 20 kueri terkurasi (`benchmarks/results/summary_metrics.csv` &amp; `threshold_calibration.csv`) menetapkan `claimwise_e5_A` (`intfloat/multilingual-e5-small`, konfigurasi A, threshold `0.8395`) sebagai konfigurasi terbaik (`Hit@1 = 93,33%`, `Hit@3 = 93,33%`, `Hit@5 = 100%`, `MRR = 0,9467`).
   - **Perbaikan ketidaksinkronan M4:** Penambahan prefix `"query: "` dan threshold `0.8395` di `agent_core.py` terbukti menurunkan skor kueri out-of-domain `"investasi saham crypto"` dari `0,8491` (lolos palsu tanpa prefix di transkrip S7 M4) menjadi `0,8184` (ditolak `< 0,8395`), dan `"Bagaimana cara investasi saham crypto terbaik?"` menjadi `0,8008` (ditolak `< 0,8395`). Seluruh 5 kueri OOD `Q16`–`Q20` juga ditolak di bawah `0,8395`.
3. **Ketahanan MCP Server &amp; Koneksi Read-Only (Milestone 4 &amp; 5):**
   - 16 unit test di `tests/test_mcp_server.py` dan 10 skenario ketahanan di `tests/test_mcp_robustness.py` lulus: validasi skema Pydantic, ketahanan SQL injection, ID tidak ada, 10 panggilan paralel, koneksi SQLite `?mode=ro`, timeout, server mati, dan alur ujung-ke-ujung ChromaDB + FastMCP + SQLite.
4. **Stabilitas Agen &amp; Antarmuka Gradio (Milestone 5):**
   - Uji `tests/test_agent_core.py`, `tests/test_agent_resilience.py`, dan `tests/test_app.py` memverifikasi alur streaming token, verifikasi sitasi pasca-streaming, multi-turn history, pembatalan pengguna, API key kosong, kuota 429, timeout, ChromaDB hilang, serta input kosong/terlalu panjang.

---

## 3. Keterbatasan Sistem Saat Ini

1. **Skala Data Operasional &amp; Korpus Terbatas:** Basis data SQLite hanya memuat 5 polis, 6 klaim, dan 5 verifikator ilustratif; korpus hanya terdiri atas 14 dokumen sintetis dan evaluasi benchmark menggunakan 20 kueri (11 kalibrasi, 9 uji).
2. **Margin Separabilitas Cosine Model E5 yang Rapat:** Pada `claimwise_e5_A`, rata-rata cosine similarity in-domain adalah `0,8770` vs out-of-domain `0,8055` (gap `+0,0715`). Pada split uji benchmark M3, `test_precision` penolakan OOD adalah `0,6667` (`all_precision = 0,8333`), artinya kueri in-domain dengan parafrasa ekstrem atau kueri OOD yang memakai kosakata asuransi masih berisiko berada di sekitar batas `0,8395`.
3. **Ketergantungan Uji Live LLM pada Kredensial Eksternal:** Seluruh uji otomatis `pytest` memakai stub/mock untuk panggilan ke API Google Gemini sehingga tidak menguji latensi aktual atau variasi perilaku model live saat kuota/jaringan berubah-ubah. *(Pengujian live interaktif dilakukan manual saat `GEMINI_API_KEY` aktif di `.env`.)*
4. **Penyimpanan Tinjauan Staf Masih Berbasis Sesi:** Keputusan human-agency (*Setujui / Tandai untuk Ditinjau / Catatan Staf*) pada `app.py` disimpan di state sesi Gradio dan belum ditulis ke audit log persisten eksternal dengan autentikasi identitas pengguna.

---

## 4. Rencana Validasi dengan Data Operasional Nyata

| Fase | Aktivitas Validasi | Kriteria Keberhasilan |
|---|---|---|
| **Fase 1: Tata Kelola &amp; Anonimisasi Data** | De-identifikasi PII peserta (nama, NIK, nomor polis asli) dan data rumah sakit sesuai UU No. 27 Tahun 2022 tentang Pelindungan Data Pribadi (UU PDP) sebelum masuk lingkungan uji. | 0 PII mentah pada lingkungan pengembangan/benchmark; *mapping schema* SIMRS &amp; *Core Insurance* terverifikasi. |
| **Fase 2: Audit Korpus &amp; Re-kalibrasi Threshold** | Mengindeks dokumen SOP/polis operasional resmi Inhealth bersama *Subject Matter Expert* (SME) klaim, lalu menguji ulang threshold dengan &ge; 200 kueri historis staf klaim (termasuk kasus *edge-case* OOD yang mirip domain asuransi). | `Hit@3 >= 90%`, `MRR >= 0,90`, dan `OOD F1 >= 0,90` pada set uji terpisah tanpa kebocoran data. |
| **Fase 3: Uji Kinerja Database &amp; API Produksi** | Menghubungkan read-only replica basis data operasional (PostgreSQL/Oracle) melalui layer abstraksi MCP serta menjalankan *load testing* konkuren dan audit keamanan penetrasi. | P95 latensi alat MCP &lt; 500 ms, 0 kebocoran hak tulis (*read-only enforced*), 0 *unhandled exception*. |
| **Fase 4: *Shadow Deployment* &amp; Evaluasi Staf Klaim** | Menjalankan ClaimWise AI secara *shadow mode* bersama 5–10 verifikator senior Inhealth selama 2–4 minggu; mencatat tingkat persetujuan (*Approve vs Flag*) dan akurasi sitasi pada kasus nyata. | Tingkat persetujuan staf &ge; 85%, tingkat halusinasi sitasi 0%, dan waktu triase/pencarian aturan turun signifikan. |
