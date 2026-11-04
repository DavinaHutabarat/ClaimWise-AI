# Basis Pengetahuan Korpus Domain Asuransi Kesehatan Inhealth
## Milestone 3: Pembangunan Basis Pengetahuan Korpus & Vector Semantic Search

Direktori ini berisi koleksi dokumen enterprise sintetis berbahasa Indonesia yang merepresentasikan memori semantik perusahaan asuransi kesehatan fiktif **Inhealth**. Korpus ini dibangun khusus sebagai fondasi basis data vektor (*ChromaDB*) dan sistem *Retrieval-Augmented Generation* (RAG) pada proyek **ClaimWise AI**.

> [!NOTE]
> **Catatan Status Korpus:** Seluruh dokumen dalam korpus ini bersifat **sintetis dan ilustratif** untuk keperluan akademik penugasan terstruktur mata kuliah *10S3001 Kecerdasan Buatan (+P)* di Institut Teknologi Del. Dokumen ini bukan merupakan dokumen legal resmi dari institusi asuransi komersial riil.

---

### 1. Konsistensi Domain & Alur Bisnis ClaimWise AI

Seluruh konten dokumen dirancang agar selaras secara ketat dengan model operasional yang telah dibangun pada Milestone 1 (UCS/A*) dan Milestone 2 (Algoritma Genetika di `solver.py`):

- **State Alur Klaim (11 Tahapan):** `Submitted` $\rightarrow$ `DocCheck` $\rightarrow$ `PolicyValidation` $\rightarrow$ `RiskScoring` $\rightarrow$ (`FastTrack` / `StandardReview` / `MedicalReview` / `FraudInvestigation`) $\rightarrow$ `ApprovalOfficer` $\rightarrow$ `Disbursement` (atau berujung pada status `Rejected`).
- **Peran Verifikator (4 Jabatan):** `Junior Adjuster`, `Senior Adjuster`, `Medical Advisor`, dan `Fraud Investigator`.
- **Tipe Pelayanan Klaim:** `OUTPATIENT` (Rawat Jalan, bobot 1 poin), `INPATIENT` (Rawat Inap, bobot 2 poin), `SURGICAL` (Tindakan Bedah, bobot 3 poin), dan `FRAUD_SUSPECT` (Terindikasi Penipuan, bobot 4 poin).
- **Regulasi & Parameter Finansial:** Mengacu pada batasan SLA POJK No. 69/POJK.05/2016 (maksimal 30 hari kalender, dengan SLA internal Inhealth 1–14 hari kerja), plafon wewenang default persetujuan sebesar **Rp25.000.000,-**, batas beban harian **20 poin kompleksitas** dan **12 berkas** per pemeriksa, serta 3 giliran kerja (**Shift PAGI**, **Shift SIANG**, **Shift MALAM**).
- **Variasi Leksikal & Terminologis:** Disisipkan variasi padanan kata alami guna menguji ketahanan temu balik semantik (*dense vector retrieval*), seperti pertukaran istilah *klaim* $\leftrightarrow$ *pengajuan ganti rugi* $\leftrightarrow$ *reimbursement* $\leftrightarrow$ *tuntutan manfaat*; *klaim ganda* $\leftrightarrow$ *double claiming*; *tagihan fiktif* $\leftrightarrow$ *phantom billing*; serta *peserta* $\leftrightarrow$ *nasabah* $\leftrightarrow$ *tertanggung*.

---

### 2. Tabel Ringkasan Dokumen Korpus

Penghitungan jumlah kata dilakukan secara komputasi presisi menggunakan skrip Python (`len(content.split())`):

| No | Kode Dokumen | Nama Berkas | Judul Dokumen | Jenis Dokumen | Lokasi Berkas | Jumlah Kata |
|---|---|---|---|---|---|:---:|
| 01 | INH-SOP-001 | `01_sop_intake_dokumen_klaim.md` | Intake dan Pemeriksaan Kelengkapan Dokumen Klaim | SOP | `data/corpus/raw/` | 835 |
| 02 | INH-SOP-002 | `02_sop_validasi_polis_masa_tunggu_plafon.md` | Validasi Status Polis, Masa Tunggu, dan Plafon Manfaat | SOP | `data/corpus/raw/` | 934 |
| 03 | INH-POL-003 | `03_kebijakan_penilaian_risiko_klaim.md` | Penilaian Risiko dan Sistem Triase Klaim Kesehatan | Kebijakan | `data/corpus/raw/` | 816 |
| 04 | INH-SOP-004 | `04_sop_fast_track_klaim_risiko_rendah.md` | Pemrosesan Klaim Jalur Cepat (Fast Track Processing) | SOP | `data/corpus/raw/` | 693 |
| 05 | INH-SOP-005 | `05_sop_standard_review_dan_medical_review.md` | Penilaian Klaim Jalur Tinjauan Standar dan Tinjauan Medis | SOP | `data/corpus/raw/` | 760 |
| 06 | INH-GDL-006 | `06_pedoman_investigasi_fraud.md` | Tata Kelola dan Teknik Penyelidikan Fraud Klaim Asuransi Kesehatan | Pedoman | `data/corpus/raw/` | 666 |
| 07 | INH-POL-007 | `07_kebijakan_pencegahan_klaim_ganda_dan_tagihan_fiktif.md` | Pencegahan Klaim Ganda (Double Claiming) dan Penagihan Fiktif (Phantom Billing) | Kebijakan | `data/corpus/raw/` | 696 |
| 08 | INH-POL-008 | `08_matriks_wewenang_persetujuan.md` | Matriks Wewenang Persetujuan dan Limit Otorisasi Klaim Finansial | Kebijakan | `data/corpus/raw/` | 614 |
| 09 | INH-POL-009 | `09_kebijakan_konflik_kepentingan_dan_separation_of_duties.md` | Pemisahan Fungsi (Separation of Duties) dan Pencegahan Benturan Kepentingan | Kebijakan | `data/corpus/raw/` | 710 |
| 10 | INH-POL-010 | `10_kebijakan_sla_dan_penyelesaian_klaim.md` | Standar Tingkat Layanan (SLA) dan Batas Waktu Penyelesaian Klaim | Kebijakan | `data/corpus/source_for_pdf/` | 678 |
| 11 | INH-POL-011 | `11_kebijakan_beban_kerja_dan_shift_verifikator.md` | Manajemen Beban Kerja Harian dan Penjadwalan Shift Tim Verifikator Klaim | Kebijakan | `data/corpus/source_for_pdf/` | 713 |
| 12 | INH-GDL-012 | `12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah.md` | Petunjuk Penilaian Klaim Rawat Jalan, Rawat Inap, dan Tindakan Pembedahan | Panduan | `data/corpus/source_for_pdf/` | 799 |
| 13 | INH-POL-013 | `13_kebijakan_kerja_sama_rumah_sakit_rekanan.md` | Standar Operasional Kerja Sama Jaringan Rumah Sakit Rekanan | Kebijakan | `data/corpus/source_for_pdf/` | 726 |
| 14 | INH-FAQ-014 | `14_faq_nasabah_pengajuan_dan_penolakan_klaim.md` | Tanya Jawab Umum (FAQ) Seputar Pengajuan, Pemrosesan, dan Penolakan Klaim Kesehatan | FAQ | `data/corpus/source_for_pdf/` | 887 |
| **Total** | | | **14 Dokumen Terkurasi** | | | **10.527** |

---

### 3. Struktur Direktori Korpus

```text
data/corpus/
├── README.md                  # Dokumentasi ringkasan korpus (file ini)
├── raw/                       # Format Markdown dokumen 01 s.d. 09
│   ├── 01_sop_intake_dokumen_klaim.md
│   ├── 02_sop_validasi_polis_masa_tunggu_plafon.md
│   ├── 03_kebijakan_penilaian_risiko_klaim.md
│   ├── 04_sop_fast_track_klaim_risiko_rendah.md
│   ├── 05_sop_standard_review_dan_medical_review.md
│   ├── 06_pedoman_investigasi_fraud.md
│   ├── 07_kebijakan_pencegahan_klaim_ganda_dan_tagihan_fiktif.md
│   ├── 08_matriks_wewenang_persetujuan.md
│   └── 09_kebijakan_konflik_kepentingan_dan_separation_of_duties.md
├── source_for_pdf/            # Sumber Markdown dokumen 10 s.d. 14 untuk konversi PDF
│   ├── 10_kebijakan_sla_dan_penyelesaian_klaim.md
│   ├── 11_kebijakan_beban_kerja_dan_shift_verifikator.md
│   ├── 12_panduan_klaim_rawat_jalan_rawat_inap_dan_bedah.md
│   ├── 13_kebijakan_kerja_sama_rumah_sakit_rekanan.md
│   └── 14_faq_nasabah_pengajuan_dan_penolakan_klaim.md
└── processed/                 # Target penyimpanan hasil chunking dan ingestion RAG
```
