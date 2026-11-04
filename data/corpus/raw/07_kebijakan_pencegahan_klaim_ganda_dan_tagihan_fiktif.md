# KEBIJAKAN MANAJEMEN RISIKO OPERASIONAL
## PENCEGAHAN KLAIM GANDA (DOUBLE CLAIMING) DAN PENAGIHAN FIKTIF (PHANTOM BILLING)

**Nomor Dokumen:** INH-POL-007  
**Revisi:** 03  
**Tanggal Berlaku:** 5 Februari 2026  
**Klasifikasi:** Operasional Internal Enterprise  
**Penanggung Jawab:** Komite Kepatuhan & Manajemen Risiko Finansial Inhealth  

---

### BAB I: KETENTUAN UMUM DAN PRINSIP INDEMNITAS

#### Pasal 1: Tujuan Kebijakan
1. Menegakkan prinsip indemnitas (*principle of indemnity*) dalam perasuransian kesehatan, di mana tertanggung hanya berhak memperoleh penggantian finansial sebesar kerugian finansial aktual yang dialami, tidak diperkenankan memperoleh keuntungan finansial dari pengajuan klaim berulang.
2. Mencegah terjadinya praktik klaim ganda (**double claiming**) dan tagihan fiktif (**phantom billing**) yang berpotensi merugikan dana kelolaan peserta Inhealth.
3. Mengatur mekanisme integrasi data dan koordinasi manfaat (*Coordination of Benefit* / COB) dengan Badan Penyelenggara Jaminan Sosial Kesehatan (BPJS Kesehatan) maupun perusahaan asuransi komersial lainnya.

#### Pasal 2: Ruang Lingkup Kebijakan
Kebijakan ini mengikat seluruh jajaran operasional penerimaan berkas, verifikator pada status **DocCheck**, **PolicyValidation**, **RiskScoring**, hingga penetapan sanksi pada **FraudInvestigation**.

---

### BAB II: DEFINISI DAN MODUS OPERANDI

#### Pasal 3: Terminologi Penyimpangan
1. **Klaim Ganda (Double Claiming):**  
   Pengajuan tuntutan ganti rugi atas satu episode perawatan medis yang sama secara bersamaan atau beruntun kepada lebih dari satu penanggung asuransi dengan melampirkan kuitansi asli atau salinan tanpa mekanisme koordinasi manfaat resmi, sehingga total penggantian melebihi total biaya riil rumah sakit.
2. **Tagihan Fiktif (Phantom Billing):**  
   Modus penipuan di mana fasilitas kesehatan atau oknum peserta menagihkan biaya tindakan diagnostik, sewa alat bedah, obat-obatan paten, atau hari rawat inap yang faktanya tidak pernah diberikan kepada pasien.
3. **Koordinasi Manfaat (Coordination of Benefit / COB):**  
   Skema kerja sama penjaminan biaya kesehatan antara Inhealth dengan penjamin pertama (misalnya BPJS Kesehatan atau asuransi kantor pasangan) guna membagi proporsi pembayaran tagihan sesuai batas pertanggungan masing-masing pihak tanpa menimbulkan kelebihan bayar.

---

### BAB III: PROTOKOL PENCEGAHAN KLAIM GANDA

#### Pasal 4: Ketentuan Berkas Asli dan Kuitansi Salinan Legalisir
1. Untuk pengajuan reimbursement murni di mana Inhealth bertindak sebagai penanggung utama (Primary Insurer), nasabah wajib menyerahkan seluruh kuitansi asli beserta perincian biaya dari rumah sakit.
<<<<<<< Updated upstream
2. Apabila Inhealth bertindak sebagai penanggung kedua (Secondary Insurer) dalam skema COB:  
=======
2. Apabila Inhealth bertindak sebagai penanggung kedua (Secondary Insurer) dalam skema COB:
>>>>>>> Stashed changes
   a. Pengajuan diperbolehkan menggunakan salinan kuitansi yang telah dilegalisir basah oleh penanggung primer atau faskes penerbit.  
   b. Wajib melampirkan *Surat Keterangan Pembayaran Klaim* asli dari penanggung primer yang memerinci daftar biaya yang telah dibayarkan dan sisa biaya yang belum ter-cover.  
   c. Nilai ganti rugi yang dibayarkan oleh Inhealth dibatasi maksimal sebesar sisa biaya riil yang belum diganti oleh penanggung pertama, dengan tetap mengacu pada plafon manfaat polis Inhealth yang berlaku.

#### Pasal 5: Deteksi Otomatis Algoritma Kolisi Waktu
Sistem ClaimWise AI menjalankan modul komputasi otomatis *Temporal Collision Detection* yang menyaring seluruh pengajuan baru:
1. Memindai kesamaan nama peserta, nomor induk kependudukan (NIK), tanggal perawatan, dan kode rumah sakit dalam rentang waktu yang berhimpitan.
2. Mendeteksi pengajuan klaim rawat inap di dua rumah sakit berbeda pada rentang tanggal perawatan yang saling tumpang tindih (overlapping admission dates).
3. Setiap berkas yang memicu deteksi duplikasi otomatis langsung dibekukan dan dialihkan statusnya ke **FRAUD_SUSPECT** untuk diselidiki oleh unit investigasi.

---

### BAB IV: PENANGANAN INDIKASI TAGIHAN FIKTIF

#### Pasal 6: Verifikasi Silang Tagihan Farmasi dan Alat Bedah
1. Verifikator wajib memeriksa keabsahan tagihan obat berharga mahal (*high-cost pharmaceuticals*) dengan mencocokkan dosis pemberian harian terhadap resep dokter dan catatan grafik pemberian obat harian di rumah sakit.
2. Pada klaim tindakan operasi (**SURGICAL**), penggunaan implan medis, pelat ortopedi, ring jantung, atau lensa intraokular wajib dibuktikan dengan stiker barcode asli implan resmi yang ditempelkan pada lembar laporan operasi.
3. Klaim yang memuat tagihan implan atau alat kesehatan tanpa bukti stiker barcode resmi pabrikan otomatis ditolak pada tahapan verifikasi.

---

### BAB V: SANKSI DAN KONSEKUENSI HUKUM

#### Pasal 7: Tindakan Terhadap Pelanggaran Terbukti
<<<<<<< Updated upstream
1. Apabila tertanggung terbukti secara sengaja melakukan double claiming ilegal atau mengajukan phantom billing, maka:  
=======
1. Apabila tertanggung terbukti secara sengaja melakukan double claiming ilegal atau mengajukan phantom billing, maka:
>>>>>>> Stashed changes
   a. Klaim secara mutlak dialihkan ke status **Rejected**.  
   b. Polis asuransi tertanggung dibatalkan seketika tanpa kewajiban pengembalian sisa premi tahun berjalan.  
   c. Nama peserta dicantumkan dalam *Insurance Fraud Shared Database* asosiasi asuransi.  
2. Apabila kecurangan melibatkan pihak rumah sakit atau oknum dokter, Inhealth akan mencabut status kerja sama faskes rekanan dan menempuh jalur pelaporan pidana penipuan kepada pihak kepolisian.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
