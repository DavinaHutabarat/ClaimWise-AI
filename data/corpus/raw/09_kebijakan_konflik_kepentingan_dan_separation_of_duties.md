# KEBIJAKAN TATA KELOLA DAN KEPATUHAN
## PEMISAHAN FUNGSI (SEPARATION OF DUTIES) DAN PENCEGAHAN BENTURAN KEPENTINGAN

**Nomor Dokumen:** INH-POL-009  
**Revisi:** 03  
**Tanggal Berlaku:** 15 Februari 2026  
**Klasifikasi:** Kepatuhan & Tata Kelola Internal Enterprise  
**Penanggung Jawab:** Divisi Kepatuhan, Hukum, & Tata Kelola Perusahaan Inhealth  

---

### BAB I: PRINSIP DASAR DAN TUJUAN

#### Pasal 1: Tujuan Kebijakan
1. Menegakkan tata kelola perusahaan yang bersih, transparan, dan akuntabel (*Good Corporate Governance*) dalam seluruh siklus hidup pemrosesan ganti rugi asuransi kesehatan Inhealth.
2. Mencegah terjadinya penyalahgunaan wewenang, manipulasi persetujuan klaim, kecurangan internal (internal fraud), serta benturan kepentingan pribadi dalam pengambilan keputusan operasional.
3. Menetapkan pemisahan fungsi operasional yang tegas (*Separation of Duties*) antara unit intake data, unit penilai medis dan finansial, unit otorisasi persetujuan, serta unit eksekusi perbankan.

#### Pasal 2: Ruang Lingkup
Kebijakan ini mengikat seluruh karyawan tetap, karyawan kontrak, konsultan medis independen, dan tenaga alih daya yang mengemban peran sebagai **Junior Adjuster**, **Senior Adjuster**, **Medical Advisor**, **Fraud Investigator**, maupun **Approval Officer** pada seluruh unit kerja Inhealth.

---

### BAB II: PRINSIP PEMISAHAN FUNGSI (SEPARATION OF DUTIES)

#### Pasal 3: Larangan Perangkapan Fungsi Operasional
Untuk meminimalkan celah penyimpangan, sistem ClaimWise AI dan hierarki organisasi menetapkan larangan perangkapan tugas secara mutlak:
1. **Pemisahan Intake dan Verifikasi:**  
   Petugas yang bertugas menerima berkas pada status **Submitted** dan melakukan pemeriksaan fisik pada **DocCheck** dilarang bertindak sebagai penilai polis (**PolicyValidation**) atau pengkaji risiko pada klaim yang bersangkutan.
2. **Pemisahan Pengkaji dan Penyetuju:**  
   Verifikator yang menangani telaah berkas pada status **StandardReview** maupun **MedicalReview** dilarang keras merangkap sebagai **Approval Officer** untuk memberikan persetujuan final atas berkas yang sama. Setiap berkas wajib melewati penelaah yang berbeda dari pejabat penyetuju (prinsip *four-eyes*).
3. **Pemisahan Otorisasi dan Pencairan Kas:**  
   Pejabat **Approval Officer** dilarang memiliki akses operasional terhadap modul pembayaran (**Disbursement**) pada sistem perbankan terpadu (Host-to-Host). Eksekusi pencairan dana hanya dapat dilakukan oleh Divisi Treasury setelah berkas disahkan statusnya.

---

### BAB III: PENGENDALIAN BENTURAN KEPENTINGAN

#### Pasal 4: Definisi dan Situasi Benturan Kepentingan
Benturan kepentingan terjadi manakala pertimbangan objektif verifikator dalam menilai klaim dipengaruhi oleh kepentingan finansial pribadi, hubungan keluarga, atau afiliasi bisnis eksternal:
1. Hubungan kekerabatan sedarah atau semenda hingga derajat kedua (suami/istri, anak, orang tua, mertua, saudara kandung) antara verifikator dengan peserta atau pemegang polis yang mengajukan santunan manfaat.
2. Verifikator atau dokter penasihat (**Medical Advisor**) memiliki kepemilikan saham, menjabat sebagai pengurus, atau menerima imbalan honorarium dari fasilitas kesehatan (rumah sakit, klinik, laboratorium) tempat klaim diterbitkan.
3. Tuntutan ganti rugi diajukan atas nama pribadi verifikator atau tanggungan langsungnya dalam program asuransi kesehatan karyawan Inhealth.

#### Pasal 5: Kewajiban Deklarasi dan Penarikan Diri (Recusal)
1. Setiap karyawan wajib menandatangani Pakta Integritas dan *Annual Conflict of Interest Disclosure Form* (Formulir Deklarasi Benturan Kepentingan Tahunan).
2. Apabila suatu berkas klaim yang ditugaskan kepada seorang verifikator memiliki keterkaitan dengan kerabat atau faskes afiliasinya, verifikator tersebut **wajib segera menyatakan penarikan diri (recusal)** melalui sistem ClaimWise AI dalam kurun waktu 1 (satu) jam kerja sejak berkas diterima.
3. Berkas yang ditarik diri akan dialokasikan ulang secara otomatis oleh sistem kepada pemeriksa lain tanpa adanya sanksi penurunan kinerja.

---

### BAB IV: MEKANISME SISTEMIK PENCEGAHAN (SYSTEMIC CONTROLS)

#### Pasal 6: Algoritma Penugasan Acak Terdistribusi (Blind Assignment)
1. Seluruh proses penugasan berkas klaim kepada Junior Adjuster, Senior Adjuster, dan Medical Advisor diatur secara otomatis oleh algoritma penugasan cerdas tanpa intervensi manual dari pimpinan unit kerja.
<<<<<<< Updated upstream
2. Algoritma melakukan penyaringan otomatis untuk memblokir penugasan berkas kepada verifikator apabila ditemukan:  
=======
2. Algoritma melakukan penyaringan otomatis untuk memblokir penugasan berkas kepada verifikator apabila ditemukan:
>>>>>>> Stashed changes
   a. Kesamaan nama keluarga atau kesamaan alamat domisili antara verifikator dengan nasabah;  
   b. Nomor rekening tujuan pencairan dana memiliki kesamaan data dengan basis data penggajian internal;  
   c. Fasilitas kesehatan penerbit klaim berada dalam daftar riwayat afiliasi yang dideklarasikan oleh verifikator.

---

### BAB V: PENGAWASAN DAN KONSEKUENSI PELANGGARAN

#### Pasal 7: Audit Jejak Digital dan Sanksi Kepatuhan
1. Seluruh rekam jejak aktivitas (*audit logs*) pada sistem ClaimWise AI dicatat secara permanen dan tidak dapat dihapus (*immutable logging*), mencakup identitas pengguna, cap waktu, alamat IP, dan histori keputusan penelaahan.
2. Divisi Audit Internal melakukan pemeriksaan berkala terhadap pola persetujuan klaim guna mendeteksi kecenderungan kolusi antara pemeriksa dan pihak pemohon klaim.
3. Karyawan yang terbukti sengaja menyembunyikan benturan kepentingan atau memanipulasi pemisahan fungsi dikenakan sanksi Pemutusan Hubungan Kerja (PHK) tanpa pesangon serta dilaporkan ke pihak berwajib atas tindak pidana penggelapan dalam jabatan.

---

*Dokumen sintetis untuk keperluan akademik; bukan dokumen resmi perusahaan.*
