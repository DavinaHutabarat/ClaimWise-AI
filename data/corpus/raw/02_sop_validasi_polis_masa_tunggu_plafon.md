# STANDAR OPERASIONAL PROSEDUR
## VALIDASI STATUS POLIS, MASA TUNGGU, DAN PLAFON MANFAAT

**Nomor Dokumen:** INH-SOP-002  
**Revisi:** 04  
**Tanggal Berlaku:** 15 Januari 2026  
**Klasifikasi:** Operasional Internal Enterprise  
**Penanggung Jawab:** Divisi Underwriting & Validasi Polis Inhealth  

---

### BAB I: TUJUAN DAN DASAR KEBIJAKAN

#### Pasal 1: Tujuan
1. Menetapkan prosedur standar pemeriksaan kepesertaan, keabsahan klausul kontrak asuransi, ketentuan masa tunggu (waiting period), serta batas plafon tahunan atas setiap pengajuan reimbursement medis.
2. Memastikan seluruh berkas yang berpindah dari status **DocCheck** menuju status **PolicyValidation** diverifikasi secara presisi terhadap buku polis elektronik sebelum diarahkan ke tahapan **RiskScoring**.
3. Menjamin bahwa hak atas tuntutan manfaat hanya diberikan kepada pemegang polis aktif yang memenuhi seluruh syarat kepatuhan kepesertaan.

#### Pasal 2: Ruang Lingkup
1. Prosedur ini berlaku untuk seluruh produk asuransi kesehatan kumpulan (corporate group) dan individu di lingkungan Inhealth, mencakup santunan **OUTPATIENT** (rawat jalan), **INPATIENT** (rawat inap), dan **SURGICAL** (tindakan bedah).
2. Verifikasi dilaksanakan oleh petugas berjabatan **Junior Adjuster** pada tahap validasi dasar, dengan asistensi dari **Senior Adjuster** apabila ditemukan indikasi lapse polis, klausul pengecualian khusus, atau pemakaian batas ambang kritis.

---

### BAB II: DEFINISI DAN ATURAN KONTRAK

#### Pasal 3: Terminologi Kepesertaan
1. **PolicyValidation** adalah status dalam sistem ClaimWise AI di mana hak hukum pemegang polis, masa berlaku polis, dan ketersediaan sisa pagu manfaat dinilai secara komparatif terhadap klaim yang diajukan.
2. **Masa Tunggu (Waiting Period)** adalah periode waktu tertentu sejak tanggal penerbitan polis atau tanggal kepesertaan aktif, di mana tertanggung belum berhak mengajukan reimbursement untuk diagnosis atau tindakan medis tertentu.
3. **Kondisi yang Sudah Ada Sebelumnya (Pre-Existing Conditions)** adalah cedera, kecacatan, atau penyakit yang tanda-tanda atau gejalanya telah ada, atau telah dikonsultasikan/didiagnosis/diobati oleh dokter sebelum tanggal efektif kepesertaan.
4. **Masa Tenggang Premi (Grace Period)** adalah jangka waktu 30 (tiga puluh) hari kalender terhitung sejak tanggal jatuh tempo premi, di mana polis tetap dianggap aktif namun hak pembayaran manfaat dapat ditangguhkan sementara hingga pelunasan premi dilakukan.
5. **Plafon Manfaat (Benefit Limit)** adalah batas maksimum pertanggungan finansial per tahun polis, per ketidakmampuan (per disability), atau per mata manfaat sesuai jadwal pertanggungan yang tercantum dalam sertifikat asuransi.

---

### BAB III: PROSEDUR VALIDASI KELAYAKAN POLIS

#### Pasal 4: Pengujian Status Polis dan Pembayaran Iuran
1. Junior Adjuster wajib memasukkan nomor sertifikat polis ke dalam modul validasi terpadu untuk memeriksa status kontrak:
   a. **Aktif (In-Force):** Pemrosesan berkas dapat dilanjutkan secara penuh ke tahapan berikutnya.  
   b. **Masa Tenggang (Grace Period):** Berkas dapat divalidasi hingga tahap penghitungan, namun penerbitan rekomendasi pembayaran ditahan sampai ada konfirmasi pelunasan premi dari Bagian Keuangan.  
   c. **Gugur/Batal (Lapsed):** Klaim langsung dialihkan ke status **Rejected** dengan alasan penolakan "Polis dalam keadaan tidak aktif pada saat tanggal pelayanan medis diberikan".

#### Pasal 5: Penilaian Masa Tunggu Penyakit
<<<<<<< Updated upstream
1. **Ketentuan Masa Tunggu Umum (30 Hari):**  
   Segala bentuk perawatan medis non-kecelakaan yang timbul dalam kurun waktu 30 (tiga puluh) hari pertama kalender sejak tanggal mulai berlakunya kepesertaan berada di luar lingkup pertanggungan asuransi.
2. **Ketentuan Masa Tunggu Khusus (12 Bulan / 365 Hari):**  
=======
1. **Ketentuan Masa Tunggu Umum (30 Hari):**
   Segala bentuk perawatan medis non-kecelakaan yang timbul dalam kurun waktu 30 (tiga puluh) hari pertama kalender sejak tanggal mulai berlakunya kepesertaan berada di luar lingkup pertanggungan asuransi.
2. **Ketentuan Masa Tunggu Khusus (12 Bulan / 365 Hari):**
>>>>>>> Stashed changes
   Manfaat asuransi tidak dapat dibayarkan apabila pelayanan medis terkait dengan daftar 18 penyakit khusus berikut yang terjadi dalam 12 bulan pertama kepesertaan:
   a. Semua jenis hernia;  
   b. Wasir (hemoroid) dan fistula ani;  
   c. Penyakit pada amandel (tonsil) atau adenoid;  
   d. Seluruh penyakit pada sistem reproduksi wanita (endometriosis, mioma uteri, kista ovarium);  
   e. Batu ginjal, kandung kemih, atau saluran kemih;  
   f. Hipertensi, penyakit jantung, dan penyakit serebrovaskular (stroke);  
   g. Diabetes melitus dan komplikasi metabolik;  
   h. Penyakit tukak lambung dan duodenum;  
   i. Seluruh ragam neoplasma, tumor jinak, dan tumor ganas (kanker);  
   j. Katarak dan kelainan lensa mata.
<<<<<<< Updated upstream
3. **Pengecualian Khusus Kasus Kecelakaan:**  
=======
3. **Pengecualian Khusus Kasus Kecelakaan:**
>>>>>>> Stashed changes
   Ketentuan masa tunggu 30 hari maupun 12 bulan gugur secara otomatis apabila perawatan medis diakibatkan murni oleh kecelakaan fisik yang dibuktikan dengan resume medis IGD dan/atau laporan kepolisian lalu lintas yang sah.

---

### BAB IV: PEMERIKSAAN KLAUSUL PENGECUALIAN DAN PLAFON

#### Pasal 6: Klausul Pengecualian Umum (Exclusions)
Tuntutan ganti rugi wajib dinyatakan gugur atau ditolak sebagian apabila menyangkut biaya-biaya berikut:
1. Bedah plastik atau bedah estetika untuk tujuan kecantikan tanpa adanya indikasi rekonstruktif pasca-trauma berat.
2. Pemeriksaan kesehatan berkala (medical check-up), skrining preventif, imunisasi/vaksinasi rutin (kecuali pada paket polis premium dengan rider pencegahan khusus).
3. Pengobatan untuk mengatasi infertilitas, program bayi tabung, sterilisasi, impotensi, atau prosedur reproduksi buatan lainnya.
4. Terapi alternatif, akupunktur tanpa rujukan dokter spesialis, serta obat tradisional atau jamu yang belum terdaftar di Badan Pengawas Obat dan Makanan (BPOM).
5. Cedera yang diakibatkan oleh tindakan sengaja mencederai diri sendiri, percobaan bunuh diri, partisipasi dalam aksi tawuran, atau kejahatan melanggar hukum.

#### Pasal 7: Perhitungan Saldo Plafon dan Alokasi Biaya
1. Petugas pemeriksa membandingkan besaran nilai kuitansi tagihan terhadap sisa plafon tahunan kategori manfaat tertanggung:
   a. Jika sisa plafon lebih besar atau sama dengan jumlah klaim yang disetujui, maka klaim disetujui sebesar nominal netto tagihan medis.  
   b. Jika sisa plafon lebih kecil dari jumlah klaim yang diajukan, maka nilai manfaat disetujui maksimal sebesar sisa pagu, dan selisihnya (excess claim) menjadi tanggungan mandiri peserta.  
2. Setiap penggunaan pagu manfaat wajib dicatatkan secara terperinci per sub-manfaat (honorarium dokter, biaya kamar, obat-obatan, biaya ruang bedah).

---

### BAB V: HASIL KEPUTUSAN DAN PERALIHAN STATE

#### Pasal 8: Keputusan Validasi Polis
1. Berkas yang lolos pemeriksaan masa tunggu, memiliki sisa plafon yang mencukupi, dan tidak melanggar klausul pengecualian akan diperbarui statusnya dari **PolicyValidation** menuju **RiskScoring**.
2. Berkas yang melanggar ketentuan masa tunggu atau berstatus polis tidak aktif segera dialihkan menuju status **Rejected** dengan disertai nota penolakan tertulis yang menyebutkan nomor pasal polis rujukan secara spesifik.
3. Apabila ditemukan keraguan riwayat medis terdahulu, Junior Adjuster berhak meneruskan berkas ke Senior Adjuster untuk dilakukan penyelidikan riwayat rekam medis retrospektif.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
