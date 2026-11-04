# KEBIJAKAN MANAJEMEN RISIKO PERUSAHAAN
## PENILAIAN RISIKO DAN SISTEM TRIASE KLAIM KESEHATAN

**Nomor Dokumen:** INH-POL-003  
**Revisi:** 03  
**Tanggal Berlaku:** 20 Januari 2026  
**Klasifikasi:** Rahasia Internal Enterprise  
**Penanggung Jawab:** Komite Manajemen Risiko & Operasional Klaim Inhealth  

---

### BAB I: PRINSIP DASAR DAN LATAR BELAKANG

#### Pasal 1: Tujuan Kebijakan
1. Menetapkan kerangka kerja objektif berbasis bukti dan kecerdasan buatan untuk menilai tingkat eksposur risiko atas setiap pengajuan ganti rugi (reimbursement) medis yang diajukan ke Inhealth.
2. Mengotomasi proses pemilahan (triase) berkas dari status **PolicyValidation** menuju tahap **RiskScoring**, guna menentukan jalur pemeriksaan yang proporsional sesuai tingkat kompleksitas dan indikator anomali klaim.
3. Menjaga keseimbangan antara kecepatan layanan pencairan hak peserta dengan mitigasi kebocoran dana pertanggungan (claims leakage) akibat penipuan atau pemborosan medis.

#### Pasal 2: Ruang Lingkup Kebijakan
Kebijakan ini berlaku bagi seluruh tipe berkas klaim, mencakup klaim rawat jalan (**OUTPATIENT**), rawat inap (**INPATIENT**), tindakan operasi pembedahan (**SURGICAL**), serta pengajuan yang terindikasi kecurigaan khusus (**FRAUD_SUSPECT**).

---

### BAB II: ARSITEKTUR MODEL PENILAIAN SKOR RISIKO

#### Pasal 3: Parameter dan Bobot Penilaian
Sistem ClaimWise AI menghitung Indeks Skor Risiko (Risk Score) pada skala terstandarisasi 0 hingga 100 poin, dengan memperhitungkan lima variabel utama:

1. **Rasio Deviasi Biaya Medis (Bobot 30%):**  
   Mengukur selisih antara total biaya klaim yang diajukan terhadap rata-rata tarif acuan regional untuk kode diagnosis ICD-10 dan tindakan ICD-9-CM yang sebanding. Apabila deviasi tagihan melampaui 150% dari standar tarif rata-rata, variabel ini menghasilkan poin risiko maksimal.
2. **Riwayat dan Frekuensi Klaim Peserta (Bobot 20%):**  
   Menilai akumulasi jumlah tuntutan manfaat yang diajukan oleh tertanggung dalam kurun waktu 180 (seratus delapan puluh) hari kalender terakhir. Tingkat pengajuan lebih dari 4 (empat) kali dalam satu semester memberikan kontribusi skor risiko yang meningkat.
3. **Maturitas Usia Polis (Bobot 20%):**  
   Memeriksa jeda waktu antara tanggal mulai aktif polis dengan tanggal timbulnya klaim pertama. Pengajuan biaya besar pada kurun waktu hari ke-31 hingga hari ke-90 kalender pasca-berlakunya polis dinilai memiliki kerentanan informasi asimetris yang tinggi.
4. **Profil Kepatuhan Fasilitas Kesehatan (Bobot 15%):**  
   Mengevaluasi skor rekam jejak penyedia layanan kesehatan (faskes). Fasilitas kesehatan non-rekanan atau faskes dengan histori koreksi tagihan yang sering akan menyumbang angka penalti risiko.
5. **Kesesuaian Diagnosis dan Resep Terapi (Bobot 15%):**  
   Menguji konsistensi klinis antara resume diagnosa dokter dengan jenis obat, lama rawat inap (length of stay), dan daftar pemeriksaan penunjang yang tercantum pada kuitansi.

---

### BAB III: MATRIKS AMBANG BATAS DAN JALUR TRIASE

#### Pasal 4: Klasifikasi Jalur Pemrosesan Berdasarkan Skor
Berdasarkan nilai agregat penghitungan RiskScoring, klaim dialokasikan secara deterministik ke dalam 4 (empat) jalur tindak lanjut berikut:

1. **Jalur Cepat (FastTrack) — Skor 0 hingga 24 Poin:**  
   Kategori risiko rendah dengan profil klinis standar, biaya wajar di bawah ambang deviasi, dan diajukan oleh peserta beritikad baik pada jaringan rumah sakit rekanan terakreditasi. Berkas langsung dialihkan ke status **FastTrack** untuk persetujuan otomatis.
2. **Jalur Standar (StandardReview) — Skor 25 hingga 60 Poin:**  
   Kategori risiko moderat yang memerlukan pemeriksaan analitis dokumen finansial dan justifikasi medis tingkat pertama. Berkas dialihkan ke status **StandardReview** dan ditugaskan kepada **Junior Adjuster** atau **Senior Adjuster**.
3. **Jalur Tinjauan Medis (MedicalReview) — Skor 61 hingga 80 Poin:**  
   Kategori risiko tinggi atau kasus dengan komorbiditas kompleks, terapi obat langka berbiaya tinggi, durasi rawat inap abnormal, atau prosedur operasi bedah besar. Berkas dialihkan ke status **MedicalReview** dan wajib diperiksa oleh **Medical Advisor**.
4. **Jalur Investigasi Khusus (FraudInvestigation) — Skor 81 hingga 100 Poin:**  
   Kategori risiko kritis yang memuat anomali substansial, tanda-tanda manipulasi dokumen, indikasi rawat inap semu, atau terdeteksi oleh sistem pencegahan klaim ganda. Berkas secara otomatis berstatus **FRAUD_SUSPECT** dan dialihkan ke jalur **FraudInvestigation** di bawah wewenang **Fraud Investigator**.

---

### BAB IV: PENETAPAN RED FLAGS SEBAGAI JALUR PINTAS (OVERRIDE)

#### Pasal 5: Kondisi Pemicu Khusus (Hard Red Flags)
Tanpa memandang hasil kalkulasi agregat poin reguler, berkas klaim wajib segera ditingkatkan ke skor 90 dan langsung dialihkan ke status **FraudInvestigation** apabila ditemukan salah satu kondisi mutlak berikut:
1. Terdeteksi adanya kesamaan nomor seri kuitansi atau nomor rekening tagihan pada dua pengajuan berbeda dari rumah sakit yang berbeda (indikasi kloning dokumen).
2. Ditemukan nomor registrasi Surat Izin Praktik (SIP) dokter yang terbukti kadaluwarsa, tidak terdaftar pada Konsil Kedokteran Indonesia (KKI), atau dicatut tanpa izin dokter yang bersangkutan.
3. Kuitansi pembayaran mencantumkan stempel basah yang memiliki indikasi rekayasa digital berbasis olah gambar atau manipulasi metadata PDF.
4. Tanggal perawatan tumpang tindih secara simultan di dua fasilitas kesehatan yang berjarak geografis lebih dari 50 kilometer pada hari yang sama.

---

### BAB V: AUDIT DAN PENYESUAIAN MODEL

#### Pasal 6: Evaluasi Berkala Parameter Risiko
1. Komite Manajemen Risiko wajib menggelar rapat tinjauan kalibrasi bobot parameter scoring triase setiap kuartal (tiga bulan sekali).
2. Metrik presisi penolakan (rejection precision) dan rasio rujukan palsu (false positive rate) terhadap unit investigasi fraud harus dipantau secara mingguan menggunakan dashboard analitik terpadu.
3. Setiap penyesuaian nilai ambang batas skor wajib disahkan oleh Direktur Operasional dan Kepala Kepatuhan Perusahaan sebelum diimplementasikan pada konfigurasi ClaimWise AI.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
