# Naskah Video Demo ClaimWise AI — Milestone 5 (Maksimal 3 Menit)

**Durasi Target:** 2 menit 50 detik (170 detik, aman di bawah batas 3 menit)  
**Format:** Rekaman layar (*screen recording*) + sulih suara (*voice-over*) Bahasa Indonesia

---

## [00:00 – 00:25] Pembukaan & Gambaran Umum Dashboard (25 detik)
- **Visual:** Terminal menjalankan `uv run python app.py`, lalu browser membuka `http://127.0.0.1:7860`. Sorot header korporat Inhealth, badge **"Data Operasional: Data Seed Ilustratif"**, banner status sistem (`claimwise_e5_A`, threshold `0.8395`), area chat, serta panel kanan (Status Alat MCP, Accordion `<details>` Jejak ReAct, dan Panel Sitasi Interaktif).
- **Narasi:**  
  *"Halo, kami dari Grup 08 mata kuliah Kecerdasan Buatan Institut Teknologi Del. Ini adalah dashboard web Gradio untuk ClaimWise AI, Enterprise Copilot bagi staf klaim Inhealth. Di bagian atas terlihat status integrasi ke Google Gemini, koleksi ChromaDB `claimwise_e5_A` dengan threshold terkalibrasi `0,8395`, serta label eksplisit bahwa database SQLite operasional menggunakan data seed ilustratif."*

## [00:25 – 01:10] Demo Skenario Campuran (RAG + FastMCP + Streaming + Sitasi) (45 detik)
- **Visual:** Klik contoh pertanyaan S1: *"Klaim CLM-00002 atas polis POL-1002 nilainya Rp18 juta. Apakah polisnya sudah boleh diklaim? Jelaskan juga aturan masa tunggu menurut SOP validasi polis."*
  - Tunjukkan indikator alat `check_policy_status` dan `search_knowledge_base` berubah dari **Siap** &rarr; **Berjalan** &rarr; **Berhasil**.
  - Tunjukkan jawaban final mengalir secara **streaming token asli** dari Gemini ke `gr.Chatbot`.
  - Buka accordion `<details>` **Jejak Penalaran ReAct** (*Thought &rarr; Action &rarr; Observation &rarr; Final Answer*).
  - Pilih sitasi di **Panel Sitasi Grounding Interaktif** untuk memperlihatkan kode dokumen (`INH-SOP-002`), nomor chunk, skor similarity, dan isi teks chunk.
- **Narasi:**  
  *"Saat pertanyaan klaim sekaligus aturan diajukan, agen ReAct memanggil `check_policy_status` lewat FastMCP dan `search_knowledge_base` ke ChromaDB secara berurutan. Status tiap alat tampil real-time. Jawaban akhir di-stream token demi token dari Gemini, lalu verifikasi sitasi dijalankan otomatis setelah streaming selesai. Di panel kanan, staf dapat membuka accordion `<details>` untuk melihat jejak penalaran serta memeriksa isi chunk asli dan skor similarity pada panel sitasi interaktif."*

## [01:10 – 01:45] Multi-Turn Context & Human-Agency (35 detik)
- **Visual:**
  1. Ajukan pertanyaan lanjutan singkat tanpa mengulang ID: *"Kalau begitu, kapan polis itu baru boleh diklaim?"* (menunjukkan konteks multi-turn terjaga).
  2. Tunjukkan tombol **Setujui Jawaban** atau **Tandai untuk Ditinjau**, isi **Catatan Staf** (*"Tunggu masa tunggu berakhir sesuai SOP"*), lalu buka **Riwayat Keputusan Tinjauan Sesi Ini**.
  3. Mulai satu pertanyaan baru lalu klik **Hentikan Proses** untuk memperlihatkan pembatalan aktif tanpa crash, lalu klik **Percakapan Baru**.
- **Narasi:**  
  *"Dashboard mendukung percakapan multi-turn yang menjaga konteks antar-giliran. Untuk menjaga kendali penuh di tangan staf atau human-agency, pengguna dapat menghentikan proses yang sedang berjalan, memulai percakapan baru, menyetujui atau menandai jawaban untuk ditinjau ulang, serta mencatat alasan audit."*

## [01:45 – 02:20] Perbaikan Threshold E5 & Penolakan Out-of-Domain (35 detik)
- **Visual:** Klik contoh S7: *"Bagaimana cara investasi saham crypto terbaik?"*
  - Sorot jejak `<details>` yang menunjukkan `search_knowledge_base` dengan koleksi `claimwise_e5_A`, model E5 + prefix `"query: "`, menghasilkan `no_relevant_documents` (skor `0,8008 < 0,8395`), dan penolakan aman deterministik.
  - Uji juga input kosong / salah ID (`CLM-99999`) untuk menunjukkan pesan galat ramah tanpa *unhandled exception*.
- **Narasi:**  
  *"Pada Milestone 5 kami juga memperbaiki ketidaksinkronan Milestone 4: menyamakan model `multilingual-e5-small` beserta prefix `query: ` dan threshold `0,8395`. Hasilnya, pertanyaan out-of-domain seperti investasi saham crypto memperoleh skor `0,8008`—di bawah `0,8395`—sehingga ditolak secara aman tanpa halusinasi."*

## [02:20 – 02:50] Penutup & Bukti Pengujian Otomatis (30 detik)
- **Visual:** Beralih singkat ke terminal menampilkan hasil `uv run pytest` (seluruh test suite lulus) dan tampilan singkat berkas `docs/bukti_uji_mcp.md` serta `docs/validasi_data.md`.
- **Narasi:**  
  *"Seluruh integrasi front-end Gradio, agen ReAct, ChromaDB, dan ketahanan server FastMCP—termasuk SQL injection, koneksi SQLite read-only, panggilan bersamaan, timeout, dan simulasi server mati—telah diuji otomatis dan didokumentasikan pada `docs/bukti_uji_mcp.md` dan `docs/validasi_data.md`. Terima kasih."*
