# KEBIJAKAN MANAJEMEN SUMBER DAYA MANUSIA OPERASIONAL
## MANAJEMEN BEBAN KERJA HARIAN DAN PENJADWALAN SHIFT TIM VERIFIKATOR KLAIM

**Nomor Dokumen:** INH-POL-011  
**Revisi:** 04  
**Tanggal Berlaku:** 22 Februari 2026  
**Klasifikasi:** Operasional Internal Enterprise  
**Penanggung Jawab:** Divisi Sumber Daya Manusia & Operasional Klaim Terpadu Inhealth  

---

### BAB I: PRINSIP UMUM DAN TUJUAN KEBIJAKAN

#### Pasal 1: Tujuan Kebijakan
1. Menetapkan standar batas kapasitas kerja harian dan aturan pergiliran shift yang adil, ilmiah, dan terukur bagi seluruh verifikator klaim kesehatan di lingkungan Inhealth.
2. Mencegah terjadinya kelelahan mental (*mental burnout*) dan penurunan konsentrasi verifikator yang berpotensi memicu galat penilaian klaim (*adjudication error*) atau kelolosan klaim kecurangan.
3. Mengoptimalkan penjadwalan verifikator menggunakan model optimasi algoritmik berbasis kecerdasan buatan (*Genetic Algorithm Solver*) pada modul inti sistem ClaimWise AI.

#### Pasal 2: Ruang Lingkup
Kebijakan ini mengikat seluruh staf profesional pemeriksa klaim, mencakup peran **Junior Adjuster**, **Senior Adjuster**, **Medical Advisor**, dan **Fraud Investigator** pada seluruh kantor operasional dan pusat pemrosesan terpadu Inhealth.

---

### BAB II: SISTEM PEMBOBOTAN KOMPLEKSITAS DAN BATAS BEBAN HARIAN

#### Pasal 3: Poin Kompleksitas Berdasarkan Tipe Klaim
Setiap berkas klaim yang masuk ke sistem ClaimWise AI memiliki bobot beban kerja (*workload complexity points*) yang ditentukan oleh jenis pelayanan dan tingkat kesulitan analisisnya:
1. **Klaim Rawat Jalan (OUTPATIENT):** Diberikan bobot **1 (satu) poin kompleksitas**. Merupakan berkas pengobatan harian dengan struktur tagihan sederhana dan penelaahan resep standar.
2. **Klaim Rawat Inap (INPATIENT):** Diberikan bobot **2 (dua) poin kompleksitas**. Memerlukan analisis rincian kamar, rekam medis harian, dan verifikasi visit dokter berulang.
3. **Klaim Tindakan Bedah (SURGICAL):** Diberikan bobot **3 (tiga) poin kompleksitas**. Membutuhkan penelaahan laporan operasi, catatan pembiusan anestesi, kualifikasi dokter bedah, dan kewajaran biaya kamar operasi.
4. **Klaim Terindikasi Kecurangan (FRAUD_SUSPECT):** Diberikan bobot **4 (empat) poin kompleksitas**. Memerlukan pemeriksaan silang data forensik digital, audit histori keabsahan faskes, serta penyusunan lembar laporan investigasi terperinci.

#### Pasal 4: Batas Beban Kerja Harian Maksimum (Daily Workload Ceilings)
Demi menjaga akurasi pemeriksaan dan kesehatan kerja verifikator, setiap pemeriksa klaim dibatasi oleh dua ambang batas kuota harian yang bersifat mutlak:
1. **Batas Poin Kompleksitas:** Maksimal **20 (dua puluh) poin kompleksitas** per verifikator per hari kerja.
2. **Batas Jumlah Berkas Fisik/Digital:** Maksimal **12 (dua belas) berkas klaim** per verifikator per hari kerja.
3. Sistem secara otomatis menolak penugasan berkas tambahan kepada verifikator manakala salah satu dari kedua ambang batas tersebut telah tercapai pada hari berjalan.

---

### BAB III: STRUKTUR PENJADWALAN SHIFT KERJA

#### Pasal 5: Jam Kerja dan Pola Rotasi Shift
Layanan penerimaan dan pemrosesan klaim Inhealth beroperasi secara berkesinambungan 24 jam sehari guna memenuhi komitmen SLA nasabah, yang dibagi ke dalam 3 (tiga) shift kerja harian:
1. **Shift PAGI (Pukul 07.00 – 15.00 WIB):**  
   Fokus pada pemrosesan tumpukan berkas awal hari, koordinasi langsung dengan rumah sakit rekanan, dan layanan persetujuan klaim jalur cepat (**FastTrack**).
2. **Shift SIANG (Pukul 14.00 – 22.00 WIB):**  
   Fokus pada pemeriksaan lanjutan berkas rawat inap sore hari, validasi rujukan eskalasi oleh Senior Adjuster, dan telaah medis bedah (**MedicalReview**).
3. **Shift MALAM (Pukul 21.00 – 05.00 WIB):**  
   Fokus pada audit forensik data batch malam hari, deteksi anomali fraud algoritmik oleh Fraud Investigator, dan rekapitulasi pelaporan harian sistem.
4. **Periode Alih Tugas (Handover Period):**  
   Terdapat waktu tumpang tindih (*overlap*) selama 1 (satu) jam pada setiap pergantian shift guna memastikan serah terima berkas pending dan koordinasi penanganan kasus kritis berlangsung tanpa jeda.

---

### BAB IV: ALOKASI KOMPETENSI PERAN DAN PENYEIMBANGAN BEBAN

#### Pasal 6: Penugasan Berdasarkan Kompetensi Peran
1. **Junior Adjuster:** Diberikan penugasan utama pada tipe berkas OUTPATIENT dan INPATIENT risiko rendah dengan batas nominal per berkas sampai dengan Rp15.000.000,-.
2. **Senior Adjuster:** Menangani berkas INPATIENT kompleks, klaim dengan plafon wewenang default hingga Rp25.000.000,-, serta supervisi kendali mutu.
3. **Medical Advisor:** Wajib memiliki gelar profesi dokter, bertugas menangani seluruh berkas SURGICAL dan berkas dengan indeks risiko medis tinggi pada status **MedicalReview**.
4. **Fraud Investigator:** Pejabat bersertifikasi khusus yang secara eksklusif ditugaskan memproses berkas berstatus **FRAUD_SUSPECT** pada jalur **FraudInvestigation**.

#### Pasal 7: Penyeimbangan Beban Berbasis Algoritma Genetika
1. Pengaturan jadwal mingguan verifikator disusun secara otomatis menggunakan algoritma optimasi genetika multi-objektif (*Multi-Objective Genetic Algorithm Solver*).
2. Fungsi kebugaran (fitness function) algoritma dirancang untuk meminimalkan deviasi beban antar verifikator, memaksimalkan pemenuhan batas SLA 14 hari, dan memastikan tidak ada verifikator yang dijadwalkan pada shift berturut-turut tanpa jeda istirahat minimal 12 jam.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
