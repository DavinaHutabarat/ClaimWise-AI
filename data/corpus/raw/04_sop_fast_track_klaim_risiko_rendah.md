# STANDAR OPERASIONAL PROSEDUR
## PEMROSESAN KLAIM JALUR CEPAT (FAST TRACK PROCESSING)

**Nomor Dokumen:** INH-SOP-004  
**Revisi:** 02  
**Tanggal Berlaku:** 25 Januari 2026  
**Klasifikasi:** Operasional Internal Enterprise  
**Penanggung Jawab:** Bagian Otomasi dan Pelayanan Klaim Cepat Inhealth  

---

### BAB I: MAKSUD DAN TUJUAN

#### Pasal 1: Tujuan Prosedur
1. Memberikan panduan baku mengenai tata cara operasional pemrosesan klaim otomatis dan semi-otomatis melalui mekanisme Jalur Cepat (**FastTrack**) dalam arsitektur ClaimWise AI.
2. Mempercepat waktu penyelesaian pembayaran (turnaround time) atas tuntutan ganti rugi medis berisiko rendah yang diajukan oleh tertanggung, sehingga dapat diselesaikan dalam waktu kurang dari 24 (dua puluh empat) jam kerja.
3. Mengurangi beban antrean berkas reguler pada tim verifikator tanpa mengorbankan integritas kontrol finansial perusahaan.

#### Pasal 2: Ruang Lingkup
1. Prosedur ini mencakup seluruh permohonan santunan kesehatan rawat jalan (**OUTPATIENT**) dan rawat inap sederhana (**INPATIENT**) yang memenuhi kriteria seleksi risiko rendah.
2. Mekanisme FastTrack dijalankan melalui integrasi sistem otomatis dengan pengawasan mutu harian yang dilaksanakan oleh **Junior Adjuster** dan pengesahan akhir oleh **Approval Officer**.

---

### BAB II: KRITERIA KELAYAKAN JALUR CEPAT

#### Pasal 3: Persyaratan Utama Masuk Jalur FastTrack
Suatu berkas klaim hanya dapat diarahkan dari tahapan **RiskScoring** menuju status **FastTrack** apabila memenuhi seluruh persyaratan kumulatif berikut:
1. **Skor Risiko Rendah:** Indeks skor risiko yang dihasilkan oleh mesin ClaimWise AI bernilai kurang dari 25 (dua puluh lima) poin.
2. **Ambang Nominal Finansial:** Total nilai kuitansi pengajuan ganti rugi maksimal sebesar Rp5.000.000,- (lima juta rupiah) per episode perawatan.
3. **Penyedia Layanan Rekanan:** Pelayanan medis wajib diberikan oleh Rumah Sakit, Klinik, atau Laboratorium yang berstatus Rekanan Resmi (Preferred Provider Network) Inhealth dengan rekam jejak kepatuhan kategori A.
4. **Kelengkapan Dokumen Sempurna:** Berkas formulir klaim, resume medis, dan kuitansi rincian pembayaran telah diverifikasi beresolusi tinggi, terbaca sempurna oleh OCR, dan tidak memiliki catatan dokumen tunda pada tahap **DocCheck**.
5. **Kategori Diagnosa Ringan:** Diagnosa penyakit masuk dalam daftar diagnosis akut primer non-kronis (seperti faringitis akut, gastroenteritis ringan tanpa dehidrasi berat, demam tifoid tanpa komplikasi, atau influenza).
6. **Bukan Tindakan Bedah:** Berkas tidak memuat pos tagihan pembedahan (**SURGICAL**) maupun penggunaan fasilitas perawatan intensif (ICU/ICCU/HCU).

---

### BAB III: MEKANISME EKSEKUSI DAN VALIDASI OTOMATIS

#### Pasal 4: Alur Kerja Straight-Through Processing (STP)
1. **Penerimaan Berkas pada Jalur FastTrack:**  
   Ketika skor risiko di bawah 25 terkonfirmasi pada modul **RiskScoring**, sistem ClaimWise AI secara otomatis mengunci berkas pada antrean status **FastTrack**.
2. **Pencocokan Otomatis Biaya (Auto-Adjudication):**  
   Modul komputasi melakukan validasi silang antara rincian kuitansi farmasi dengan batas harga eceran tertinggi (HET) serta formularium obat Inhealth. Jika tidak ada tarif yang melampaui batas toleransi 5%, perhitungan kompensasi dihitung secara instan.
3. **Penerusan ke Approval Officer:**  
   Setelah ringkasan auto-adjudication terbentuk, berkas langsung dimutasikan ke status **ApprovalOfficer** dengan rekomendasi persetujuan penuh. Approval Officer dapat menyetujui paket klaim secara terkelompok (batch approval) hingga batas wewenang default sebesar Rp25.000.000,- (dua puluh lima juta rupiah).
4. **Pencairan Dana (Disbursement):**  
   Begitu berkas disetujui pada tingkat **ApprovalOfficer**, instruksi transfer elektronik dibuat secara otomatis menuju sistem perbankan untuk pencairan dana manfaat (**Disbursement**) ke rekening nasabah dalam batas waktu maksimal 1x24 jam kerja sejak berkas dinyatakan lengkap.

---

### BAB IV: PENGAWASAN MUTU DAN RANDOM AUDIT

#### Pasal 5: Uji Petik Acak Kepatuhan (Quality Control Sampling)
1. Untuk mencegah manipulasi atau eksploitasi celah algoritma otomatisasi, sistem ClaimWise AI menerapkan pengambilan sampel acak sebesar 5% (lima persen) dari seluruh berkas yang disetujui melalui jalur **FastTrack**.
2. Berkas sampel yang terpilih wajib diaudit ulang secara manual oleh **Junior Adjuster** dalam tempo 2x24 jam kalender pasca-disbursement.
<<<<<<< Updated upstream
3. Parameter audit uji petik mencakup:  
=======
3. Parameter audit uji petik mencakup:
>>>>>>> Stashed changes
   a. Keabsahan stempel basah atau tanda tangan digital dokter pada berkas sumber;  
   b. Kesesuaian jumlah obat yang diresepkan dengan lama sakit pasien;  
   c. Pengecekan silang terhadap potensi double claiming pada portal asuransi sosial kesehatan (BPJS Kesehatan).

#### Pasal 6: Penalti dan Pembatalan Jalur Cepat
1. Apabila pada proses random audit ditemukan kelalaian administrasi atau kecurangan dokumen, Junior Adjuster wajib menerbitkan laporan anomali kepada Senior Adjuster dan Kepala Divisi Operasional.
2. Peserta atau fasilitas kesehatan yang terbukti melakukan pengajuan fiktif pada jalur FastTrack akan dimasukkan ke dalam daftar hitam (blacklist), dan seluruh klaim di masa mendatang atas nama peserta tersebut dilarang keras diproses melalui jalur cepat selama 2 (dua) tahun kalender.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
