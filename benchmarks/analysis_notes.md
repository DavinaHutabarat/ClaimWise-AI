# Laporan Analisis Evaluasi Temu Balik Semantik & Kalibrasi Threshold
## Proyek ClaimWise AI — Milestone 3 (Basis Pengetahuan Korpus & Vector Search)

Dokumen ini dihasilkan secara otomatis dari eksekusi benchmark pada 6 koleksi ChromaDB persisten (2 model embedding $\times$ 3 konfigurasi chunking).

---

### 1. Koleksi Pemenang (Winning Collection) & Justifikasi Numerik

Berdasarkan evaluasi komposit terbobot (bobot: 40% Hit@3, 30% MRR, dan 30% Test F1 penolakan out-of-domain):

- **Koleksi Terbaik:** `claimwise_e5_A`
- **Model Embedding:** `e5` (`intfloat/multilingual-e5-small`)
- **Konfigurasi Chunk:** `Konfigurasi A` (Ukuran: 100 kata, Overlap: 15 kata)
- **Akurasi Hit@3:** **93.33%**
- **Mean Reciprocal Rank (MRR):** **94.67%**
- **Similarity Gap In-Domain vs OOD:** **0.0715** (menunjukkan separabilitas semantik yang sangat tegas)
- **Ambang Batas Optimal (Threshold):** **0.8395**
- **F1-Score Penolakan Uji (Test F1):** **0.8000**

#### Alasan Numerik Keunggulan:
1. **Separabilitas Semantik Tinggi:** Model `e5` pada Konfigurasi `A` menghasilkan jurang skor kemiripan (*similarity gap*) yang lebar antara kueri asuransi riil dengan kueri di luar topik bisnis, meminimalkan positif palsu.
2. **Keseimbangan Konteks Kalimat:** Ukuran 100 kata memberikan densitas informasi yang utuh bagi model transformator untuk menangkap keterkaitan pasal regulasi tanpa mengorbankan batas token maksimal.

---

### 2. Analisis Kasus Kegagalan Temu Balik (Error Analysis)

Tabel berikut merangkum analisis kualitatif atas kueri yang mengalami salah peringkat (*rank mismatch*) pada peringkat pertama (Top-1):

| ID | Teks Kueri | Target Ekspektasi | Hasil Aktual (Top-1) | Cosine Sim | Analisis Dugaan Penyebab |
|---|---|---|---|:---:|---|
| `Q06` | "Bagaimana tata cara pengajuan ganti rugi biaya rumah sakit secara mandiri?" | `01_sop_intake_dokumen_klaim|14_faq_nasabah_pengajuan_dan_penolakan_klaim` | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah` (Pasal 1: Maksud dan Tujuan Panduan...) | 0.8927 | Kesenjangan leksikal: istilah sinonim memiliki overlap permukaan rendah dengan judul bab resmi dokumen target. |
| `Q01` | "Bagaimana prosedur intake berkas formulir dan resume medis pada status Submitted?" | `01_sop_intake_dokumen_klaim` | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah` (BAB V: PENYELESAIAN BIAYA DAN KOORD...) | 0.6345 | Konflik representasi semantik umum antara SOP rujukan dengan pedoman teknis. |
| `Q03` | "Kriteria apa saja yang membuat klaim masuk ke jalur FastTrack risiko rendah?" | `04_sop_fast_track_klaim_risiko_rendah` | `03_kebijakan_penilaian_risiko_klaim` (Pasal 4: Klasifikasi Jalur Pemroses...) | 0.7229 | Konflik representasi semantik umum antara SOP rujukan dengan pedoman teknis. |
| `Q06` | "Bagaimana tata cara pengajuan ganti rugi biaya rumah sakit secara mandiri?" | `01_sop_intake_dokumen_klaim|14_faq_nasabah_pengajuan_dan_penolakan_klaim` | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah` (Pasal 4: Syarat Rawat Inap dan Hak ...) | 0.7669 | Kesenjangan leksikal: istilah sinonim memiliki overlap permukaan rendah dengan judul bab resmi dokumen target. |

---

### 3. Rekomendasi Parameter Sistem untuk Tahap RAG Berikutnya

Berdasarkan bukti empiris pengujian 20 kueri bisnis:

1. **Rekomendasi Model Default:** `e5`  
   Format instruksi prefix terbukti efektif dalam memisahkan peran representasi dokumen (*passage*) dan pertanyaan pengguna (*query*).
2. **Rekomendasi Chunking Default:** `Konfigurasi A` (100 kata, overlap 15 kata)  
   Memberikan rasio keutuhan kalimat (*sentence boundary percentage*) tertinggi dan stabilitas retrieval terbaik.
3. **Rekomendasi Rejection Threshold Default:** **`0.8395`**  
   Kueri dengan similarity kosinus teratas di bawah ambang batas ini wajib ditolak secara aman (*safe rejection*) guna mencegah halusinasi jawaban pada Large Language Model (LLM).

> *Catatan Keterbatasan Statistik:* Evaluasi ini menggunakan 20 kueri terkurasi (11 split kalibrasi, 9 split uji). Kalibrasi threshold pada himpunan data kecil berpotensi memiliki variansi empiris sehingga disarankan dilakukan pengujian stres (*stress-testing*) berkelanjutan pada lingkungan produksi.
