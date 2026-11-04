# PEDOMAN OPERASIONAL INVESTIGASI
## TATA KELOLA DAN TEKNIK PENYELIDIKAN FRAUD KLAIM ASURANSI KESEHATAN

**Nomor Dokumen:** INH-GDL-006  
**Revisi:** 03  
**Tanggal Berlaku:** 2 Februari 2026  
**Klasifikasi:** Sangat Rahasia (Strictly Confidential) Enterprise  
**Penanggung Jawab:** Unit Investigasi Khusus (Special Investigation Unit / SIU) Inhealth  

---

### BAB I: LANDASAN HUKUM DAN PRINSIP INVESTIGASI

#### Pasal 1: Tujuan Pedoman
1. Memberikan panduan metodologis dan standar operasional bagi tenaga penyelidik dalam menangani tuntutan ganti rugi medis yang terindikasi kecurangan asuransi (claims fraud).
2. Membimbing penanganan berkas yang telah diklasifikasikan sebagai tipe **FRAUD_SUSPECT** dan dialihkan ke dalam status pemrosesan **FraudInvestigation** pada sistem ClaimWise AI.
3. Mengumpulkan bukti-bukti material dan digital yang sah secara hukum guna melindungi perusahaan dari kerugian finansial akibat penipuan terorganisir.

#### Pasal 2: Peran Fraud Investigator
1. Penyelidikan wajib dipimpin dan dilaksanakan oleh pejabat dengan peran **Fraud Investigator** yang tersertifikasi dalam audit forensik asuransi atau kepatuhan anti-fraud.
2. Fraud Investigator memiliki hak akses khusus untuk melakukan audit silang ke basis data riwayat medis eksternal, melakukan kontak langsung dengan faskes, serta melakukan kunjungan fisik investigatif.

---

### BAB II: TIPOLOGI KECURANGAN KLAIM KESEHATAN

#### Pasal 3: Klasifikasi Pola Fraud Utama
Dalam operasional Inhealth, anomali penipuan klaim dikelompokkan ke dalam empat tipologi utama:
1. **Tagihan Fiktif (Phantom Billing):**  
   Penerbitan kuitansi, resep obat, atau faktur tindakan medis atas layanan kesehatan yang pada kenyataannya tidak pernah diberikan sama sekali kepada nasabah.
2. **Rawat Inap Semu (Ghost Hospitalization):**  
   Kondisi di mana tertanggung tercatat secara administratif menempati ruang rawat inap di rumah sakit selama beberapa hari, namun pada praktiknya pasien tidak pernah menginap atau tetap beraktivitas normal di luar faskes.
3. **Rekayasa Pengkodean Medis (Upcoding dan Unbundling):**  
   Pengubahan kode diagnosis penyakit ke tingkat yang lebih parah atau pemecahan satu prosedur tindakan terpadu menjadi beberapa tagihan terpisah guna memaksimalkan penggantian klaim dari pagu polis.
4. **Peminjaman Kartu Peserta (Card Borrowing / Identity Theft):**  
   Penggunaan kartu asuransi kepesertaan Inhealth oleh individu yang bukan tertanggung sah, sering kali melibatkan kerja sama dengan oknum faskes untuk mengklaim penyakit kronis.

---

### BAB III: TAHAPAN PENYELIDIKAN PADA FRAUD INVESTIGATION

#### Pasal 4: Prosedur Analisis Bukti dan Dokumen Forensik
1. **Verifikasi Metadata Dokumen Digital:**  
   Fraud Investigator melakukan analisis forensik terhadap berkas pindaian yang masuk, memeriksa metadata file PDF/citra gambar untuk memastikan tidak adanya manipulasi tanggal pembuatan, stempel digital palsu, atau modifikasi angka tagihan menggunakan aplikasi editor grafis.
2. **Audit Forensik Rekam Medis (Medical Record Audit):**  
   Memeriksa catatan keperawatan harian (nursing notes), grafik tanda-tanda vital (vital signs chart), dan waktu pemberian obat (drug administration records) di faskes penyedia guna memverifikasi kehadiran fisik pasien.
3. **Penyelidikan Lapangan (Field Investigation):**  
   Fraud Investigator berwenang melakukan kunjungan mendadak ke rumah sakit penyedia layanan atau mendatangi tempat tinggal/tempat kerja tertanggung untuk membuktikan keberadaan perawatan medis yang diklaim.
4. **Wawancara Konfirmasi Dokter Penanggung Jawab Pelayanan (DPJP):**  
   Melakukan klarifikasi tatap muka secara resmi dengan dokter yang menandatangani resume medis untuk memastikan keaslian tanda tangan dan justifikasi tindakan klinis.

---

### BAB IV: DOKUMENTASI DAN PENGAMBILAN KEPUTUSAN

#### Pasal 5: Laporan Hasil Investigasi (Fraud Investigation Report / FIR)
1. Setelah penyelidikan selesai, Fraud Investigator wajib menyusun dokumen resmi *Fraud Investigation Report* (FIR) yang memuat:
   a. Kronologi kronologis kasus dan identitas lengkap tertanggung serta faskes terkait;  
   b. Bukti-bukti pelanggaran material (kuitansi fiktif, rekaman pernyataan saksi, ketidaksesuaian log registrasi faskes);  
   c. Kesimpulan akhir dan rekomendasi sanksi atau tindakan hukum.
2. Jangka waktu penyelidikan kasus pada status **FraudInvestigation** dibatasi maksimal 14 (empat belas) hari kerja terhitung sejak berkas dialihkan.

#### Pasal 6: Rekomendasi Status Akhir
Berdasarkan bukti-bukti yang tercantum dalam dokumen FIR, Fraud Investigator menetapkan keputusan:
1. **Fraud Terbukti (Confirmed Fraud):**  
   Klaim secara permanen dialihkan ke status **Rejected**. Polis tertanggung dapat dibatalkan secara sepihak tanpa pengembalian premi, fasilitas kesehatan non-kooperatif diputus kerja samanya, dan berkas diteruskan ke Divisi Hukum untuk pelaporan pidana penipuan.
2. **Fraud Tidak Terbukti (Cleared / False Alarm):**  
   Apabila dugaan anomali ternyata merupakan kekeliruan pencatatan administratif faskes yang dapat diklarifikasi secara sah, berkas dibersihkan dari label penipuan dan dikembalikan ke status **StandardReview** atau langsung diserahkan ke **ApprovalOfficer** untuk percepatan pembayaran.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
