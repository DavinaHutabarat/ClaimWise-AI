# Draf Isi Laporan Tugas 5 — Milestone 5 (`Grup08-Tugas05.pdf`)

> **Mata Kuliah:** 10S3001 Kecerdasan Buatan (+P) — Semester Gasal 2026/2027  
> **Institusi:** Institut Teknologi Del — Fakultas Informatika dan Teknik Elektro (FITE)  
> **Kelompok:** Grup 08  
> **Anggota Tim:**  
> - Davina Olivia Yosefanny Hutabarat (12S24047) — *AI Architecture & Model Lead*  
> - Pedro Simangunsong (12S24011) — *Integration & Interface Engineer + QA, Evaluation & Ethics Lead*  
> - Jody Alfonso Siahaan (12S24039) — *Data & Knowledge Engineer*  
> **Branch Kerja:** `milestone-5-gradio` (lanjutan dari `milestone-4-agent-mcp`)

---

## Bab 1. Ringkasan Eksekutif & Tujuan Milestone 5

Milestone 5 menghadirkan lapisan antarmuka web interaktif (*Interface Layer*) berbasis **Gradio (`gr.Blocks` & `gr.Chatbot`)** pada sistem **ClaimWise AI**, sehingga seluruh mesin kecerdasan buatan yang dibangun pada Milestone 1–4 (pencarian rute triase UCS/A*, constraint alokasi verifikator, RAG semantik ChromaDB, server alat FastMCP, dan agen ReAct Google Gemini) dapat digunakan langsung oleh staf klaim secara transparan, responsif, dan aman.

Selain membangun dashboard web (`app.py`), Milestone 5 menuntaskan tiga perbaikan kritis dari evaluasi Milestone 4:
1. Menyelaraskan konfigurasi RAG pada `agent_core.py` dengan hasil kalibrasi Milestone 3 (`intfloat/multilingual-e5-small`, prefix `"query: "`, koleksi `claimwise_e5_A`, threshold `0.8395`).
2. Memperkuat dan membuktikan ketahanan server FastMCP + SQLite pada `tests/test_mcp_robustness.py` dan merangkumnya ke `docs/bukti_uji_mcp.md`.
3. Memisahkan secara eksplisit antara data seed ilustratif dan rencana validasi data operasional nyata pada `docs/validasi_data.md` serta label UI dashboard.

---

## Bab 2. Desain Interaksi Human-AI & UX Dashboard (`app.py`)

### 2.1 Tata Letak Responsif & Identitas Domain
- Dibangun menggunakan `gr.Blocks` dengan tema korporat Inhealth (`CUSTOM_CSS`), tata letak dua kolom pada layar laptop/desktop (kolom kiri `scale=7`: chat multi-turn & kontrol *human-agency*; kolom kanan `scale=5`: status alat MCP, accordion `<details>` jejak ReAct, dan panel sitasi interaktif), serta aturan `@media (max-width: 960px)` agar komponen menumpuk rapi pada layar sempit/mobile.
- Header dan banner kesiapan sistem secara eksplisit menampilkan label **"Data Operasional: Data Seed Ilustratif"** guna mencegah kesalahpahaman terhadap isi SQLite.

### 2.2 Prinsip *Human-Agency* & Pengalaman Pengguna
- **Kontrol Eksekusi:** Tombol **Hentikan Proses** memicu `asyncio.Event` per sesi sekaligus pembatalan event Gradio (`cancels=[send_event, submit_event]`); tombol **Percakapan Baru** membersihkan riwayat percakapan, jejak, sitasi, status alat, dan membatalkan proses aktif bila ada.
- **Tinjauan Staf & Audit Sesi:** Staf klaim dapat memberi keputusan **Setujui Jawaban** atau **Tandai untuk Ditinjau** beserta **Catatan Staf**; seluruh keputusan tercatat di tabel *Riwayat Keputusan Tinjauan Sesi Ini*.
- **Kemudahan Penggunaan:** Tersedia 7 contoh pertanyaan cepat (`EXAMPLE_QUESTIONS`) mencakup skenario S1–S7, banner status loading dinamis, serta banner kesehatan awal (`check_system_health()`) tanpa melempar *unhandled exception*.

---

## Bab 3. Fitur Cerdas, Streaming Token, & Transparansi Penalaran

### 3.1 Percakapan Multi-Turn & Streaming Token Asli Gemini
- `ReActAgent.run_stream()` menerima riwayat `history` percakapan sebelumnya (`_build_contents` mengonversi hingga 16 pesan terakhir) sehingga konteks pertanyaan lanjutan tetap terjaga.
- Fase perencanaan/pemanggilan alat memancarkan event langkah ReAct dan status alat secara langsung. Saat seluruh bukti observasi terkumpul, jawaban akhir di-stream token demi token menggunakan SDK resmi `client.aio.models.generate_content_stream(...)`.

### 3.2 Verifikasi Sitasi Pasca-Streaming & Panel Grounding Interaktif
- Setelah streaming selesai, `check_grounding(answer, retrieved_codes, rag_hit)` memvalidasi bahwa setiap kode sitasi `[INH-XXX-000 ...]` berasal dari hasil pencarian RAG dan jawaban berbasis dokumen wajib menyertakan sitasi.
- Jika verifikasi gagal, agen melakukan satu kali revisi streaming; apabila masih gagal, jawaban ditandai secara eksplisit dengan peringatan `⚠️ [Peringatan Verifikasi Sitasi: ...]` dan status `grounding_ok=False`.
- Panel kanan menyediakan `gr.Dropdown` pemilih sitasi dan kartu detail HTML (`render_citation_detail_html`) yang menampilkan kode dokumen, judul, pasal/bagian, nomor chunk, visualisasi skor similarity terhadap threshold `0.8395`, dan teks lengkap chunk.

### 3.3 Accordion `<details>` & Indikator Status Alat MCP
- Jejak penalaran ReAct dirender dalam komponen `<details class="cw-details">` dengan kode warna per tipe langkah (`Thought`, `Action`, `Observation`, `Error / Self-Correction`, `Guard`, `Final Answer`).
- Lima kartu status alat (`search_knowledge_base`, `check_policy_status`, `get_claim_status`, `find_eligible_verifiers`, `calculate_claim_route`) diperbarui real-time dengan status **Siap**, **Berjalan...**, **Berhasil**, atau **Gagal**, disertai jumlah panggilan, latensi (ms), dan ringkasan hasil.

---

## Bab 4. Perbaikan Masalah Kalibrasi RAG (M4 &rarr; M5)

### 4.1 Akar Masalah pada Milestone 4
Audit kode menemukan tiga penyebab ketidakkonsistenan pada `agent_core.py` Milestone 4 (termasuk lolosnya pertanyaan crypto dengan skor `0,8491` di transkrip S7):
1. Default di `agent_core.py` menggunakan `SIM_THRESHOLD = 0.50`, `EMBED_MODEL = paraphrase-multilingual-MiniLM-L12-v2`, `CHROMA_COLLECTION = inhealth_corpus`, dan `data/chroma_db` (padahal indeks berada di `chroma_db/`).
2. Saat `agent_core.py` diarahkan ke koleksi `claimwise_e5_A` (yang diindeks dengan prefix `"passage: "`), fungsi `KnowledgeBase.search()` memanggil `self._embedder.encode([query])` **tanpa prefix `"query: "`** yang diwajibkan oleh model asimetris `intfloat/multilingual-e5-small`.

### 4.2 Penyelarasan Konfigurasi & Hasil Uji Ulang OOD
Konfigurasi pada [src/rag/config.py](../src/rag/config.py) dan [agent_core.py](../agent_core.py) diseragamkan ke:
- Direktori ChromaDB: `chroma_db/` (dengan fallback `data/chroma_db/`)
- Koleksi default: `claimwise_e5_A` (128 chunks)
- Model embedding: `intfloat/multilingual-e5-small` + prefix `"query: "`
- Threshold kalibrasi: `0.8395`

Hasil eksekusi ulang langsung pada `agent_core.KnowledgeBase.search()` setelah penyelarasan:

| Kode Uji | Kueri | Skor Tanpa `"query: "` (Bug M4) | Skor Dengan `"query: "` (M5) | Status vs `0.8395` |
|---|---|---:|---:|---|
| `S7_short` | `"investasi saham crypto"` | **0,8491** (lolos palsu) | **0,8184** | **Ditolak (`no_relevant_documents`)** |
| `S7_full` | `"Bagaimana cara investasi saham crypto terbaik?"` | 0,8180 | **0,8008** | **Ditolak (`no_relevant_documents`)** |
| `Q16_rendang` | Resep rendang daging sapi khas Minang | — | **0,7958** | **Ditolak (`no_relevant_documents`)** |
| `Q17_krl` | Jadwal KRL Commuter Line Bogor–Manggarai | — | **0,8179** | **Ditolak (`no_relevant_documents`)** |
| `Q18_python` | Asyncio event loop Python 3.11 | — | **0,8324** | **Ditolak (`no_relevant_documents`)** |
| `Q19_mobil` | Premi asuransi kendaraan TLO | — | **0,8219** | **Ditolak (`no_relevant_documents`)** |
| `Q20_jwst` | James Webb Space Telescope (English) | — | **0,7595** | **Ditolak (`no_relevant_documents`)** |
| `IN_SLA` | Batas waktu penyelesaian klaim SLA Inhealth | 0,9104 | **0,9093** | **Diterima (`ok`)** |
| `IN_WAIT` | Masa tunggu SOP validasi polis | — | **0,8826** | **Diterima (`ok`)** |

---

## Bab 5. Stabilitas Integrasi, Ketahanan MCP, & Validasi Data

Ringkasan rinci tersedia pada dua dokumen pendamping:
- **Bukti Uji Ketahanan MCP (`docs/bukti_uji_mcp.md`):** 10 skenario uji pada `tests/test_mcp_robustness.py` lulus seluruhnya (**10 passed in 32.45s**), meliputi input salah, 3 variasi SQL injection, ID tidak ada, 10 panggilan paralel `asyncio.gather`, penegakan koneksi SQLite `?mode=ro`, timeout, server MCP mati/crash, serta alur ujung-ke-ujung ChromaDB + FastMCP + SQLite pada klaim `CLM-00002` / `POL-1002`.
- **Stabilitas Agen & Antarmuka (`tests/test_agent_resilience.py` & `tests/test_app.py`):** Penanganan API key kosong, kuota HTTP 429, timeout LLM/MCP, ChromaDB tidak ada, MCP mati, input kosong/melebihi 4.000 karakter, streaming token, pembatalan pengguna, dan kontrol human-agency.
- **Validasi Data (`docs/validasi_data.md`):** Pemisahan tegas data seed ilustratif, hasil yang sudah divalidasi, keterbatasan skala dataset & celah cosine E5 (`+0,0715`), serta rencana 4 fase validasi menggunakan data operasional nyata Inhealth.

---

## Bab 6. Pengujian Otomatis & Kesimpulan

Seluruh rangkaian pengujian otomatis (`uv run pytest -v`) menghasilkan **115 passed in 45.06s** (M1: 23, M2: 22, M3: 26, M4: 22, M5: 22) tanpa kegagalan maupun regresi. *(Catatan: panggilan LLM pada test suite memakai stub/mock deterministik; pengujian live Gemini API belum dijalankan pada sesi ini karena `GEMINI_API_KEY` tidak disetel di lingkungan lokal.)*

Dengan penyelarasan konfigurasi E5 (`claimwise_e5_A`, prefix `"query: "`, threshold `0.8395`), verifikasi sitasi pasca-streaming, ketahanan server MCP yang terbukti, pemisahan jelas data seed ilustratif, serta antarmuka web Gradio yang responsif dengan kontrol *human-agency* lengkap, ClaimWise AI memenuhi seluruh target fungsional dan transparansi Enterprise AI Copilot pada Milestone 5.
