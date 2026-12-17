# Bukti Uji Ketahanan Server MCP & Integrasi Ujung-ke-Ujung

Dokumen ini mencatat hasil eksekusi nyata rangkaian uji ketahanan pada server FastMCP ([mcp_server.py](../../mcp_server.py)), basis data SQLite (`data/claimwise.db`), dan integrasinya dengan [agent_core.py](../../agent_core.py) serta ChromaDB ([chroma_db/](../../chroma_db/)).

- **Berkas Uji:** [tests/test_mcp_robustness.py](../../tests/test_mcp_robustness.py) dan [tests/test_mcp_server.py](../../tests/test_mcp_server.py)
- **Perintah Eksekusi:** `uv run pytest tests/test_mcp_robustness.py -v`
- **Hasil Ringkas `test_mcp_robustness.py`:** **10 passed in 32.45s** (dieksekusi pada lingkungan Python 3.11.16, FastMCP 4.2.10, Windows)

## Tabel Hasil Pengujian Ketahanan MCP & Alur Ujung-ke-Ujung

| No | Skenario | Hasil Diharapkan | Hasil Aktual | Status |
|---|---|---|---|---|
| 1 | **Input salah (format ID, nominal negatif, nominal berlebih, skor risiko &gt; 1, algoritma tidak valid)** (`test_mcp_invalid_inputs_via_fastmcp_stdio`) | FastMCP memvalidasi skema Pydantic dan mengembalikan `is_error=True` beserta pesan perbaikan tanpa menjatuhkan server. | Seluruh 5 panggilan salah (`pol1001`, `-500`, `99_999_999_999`, `risk_score=1.5`, `algorithm='bfs'`) mengembalikan `is_error=True`; server tetap aktif. | **LULUS** |
| 2 | **Serangan SQL Injection (`' OR '1'='1`, `; DROP TABLE policies; --`, `UNION SELECT`)** (`test_mcp_sql_injection_blocked_and_db_intact`) | Validasi pola regex menolak payload; query SQL berparameter mencegah eksekusi injeksi dan tabel tetap utuh. | Ketiga payload ditolak (`is_error=True`) pada `check_policy_status` dan `get_claim_status`; pemanggilan normal `POL-1001` setelahnya tetap sukses dan data utuh. | **LULUS** |
| 3 | **ID tidak ditemukan (`POL-9999`, `CLM-99999`)** (`test_mcp_nonexistent_ids_return_tool_error`) | Alat mengembalikan `ToolError` (`is_error=True`) dengan pesan jelas *"tidak ditemukan"* agar agen tidak berhalusinasi. | Ketiga alat (`check_policy_status`, `get_claim_status`, `find_eligible_verifiers`) mengembalikan `is_error=True` dengan pesan `"tidak ditemukan"`. | **LULUS** |
| 4 | **Panggilan bersamaan / konkuren (10 pemanggilan paralel `asyncio.gather`)** (`test_mcp_concurrent_tool_calls`) | Seluruh 10 panggilan lintas 4 alat MCP berhasil paralel tanpa *database lock* atau *race condition*. | 10/10 panggilan sukses (`is_error=False`): `POL-1001` claimable `True`, `POL-1002` `False`, `CLM-00003` `sla_breached=True`, rute fraud `Rejected`. | **LULUS** |
| 5 | **Penegakan koneksi SQLite Read-Only (`?mode=ro`)** (`test_database_connection_enforces_read_only`) | Operasi baca berhasil, sedangkan `INSERT`, `UPDATE`, dan `DELETE` ditolak di tingkat driver SQLite. | `SELECT COUNT(*)` mengembalikan `5`; percobaan `INSERT`, `UPDATE`, dan `DELETE` melempar `sqlite3.OperationalError: attempt to write a readonly database`. | **LULUS** |
| 6 | **Simulasi Timeout Alat MCP** (`test_mcp_tool_timeout_handled_cleanly`) | `ReActAgent._execute()` membatalkan panggilan yang melewati batas waktu (`0.8s` vs alat tidur `5s`) dan mengembalikan error terstruktur tanpa freeze. | Mengembalikan `(payload, False)` dengan pesan error `"Timeout saat menjalankan alat 'slow_op'..."` tanpa *unhandled exception*. | **LULUS** |
| 7 | **Server MCP Mati / Gagal Start (berkas tidak ada &amp; proses exit 1)** (`test_dead_or_crashing_mcp_server_handled_cleanly`) | `ReActAgent.__aenter__` dan `_execute()` menandai `mcp_available=False` dan mengembalikan pesan error bersih tanpa mematikan agen/UI. | Kedua kasus terdeteksi aman (`mcp_available=False`, `ok=False`, pesan error terbaca jelas). | **LULUS** |
| 8 | **Alur Ujung-ke-Ujung: ChromaDB + FastMCP + SQLite dalam satu alur klaim (`CLM-00002` / `POL-1002`)** (`test_end_to_end_chromadb_fastmcp_sqlite_claim_flow`) | Agen mengeksekusi `get_claim_status` &amp; `check_policy_status` (SQLite via FastMCP stdio) lalu `search_knowledge_base` (ChromaDB `claimwise_e5_A` dengan prefix `"query: "` dan threshold `0.8395`), menghasilkan jawaban terverifikasi sitasi. | 3 pemanggilan alat berhasil (`get_claim_status`, `check_policy_status`, `search_knowledge_base`), seluruh chunk RAG memenuhi `similarity >= 0.8395`, `grounding_ok=True`, sitasi `INH-SOP-002` terverifikasi (LLM di-stub dengan `FakeGenerate` untuk determinisme alur tanpa API key). | **LULUS** |

## Catatan Tambahan Pengujian Unit MCP (`tests/test_mcp_server.py`)

Selain 10 kasus ketahanan di atas, 16 kasus uji unit di [tests/test_mcp_server.py](../../tests/test_mcp_server.py) memvalidasi aturan bisnis domain:
- Validasi masa tunggu (`POL-1002`), plafon tersisa (`POL-1004`), status `EXPIRED` (`POL-1003`), dan `SUSPENDED` (`POL-1005`).
- Pemantauan SLA 14 hari kerja (`CLM-00003` breached, `CLM-00005` final tidak breached).
- Aturan hard constraint alokasi verifikator Milestone 2 (`SURGICAL` -> `MEDICAL_ADVISOR`, `FRAUD_SUSPECT` -> `FRAUD_INVESTIGATOR`, konflik RS `RS-003` pada `V-05`).
- Konsistensi rute biaya minimum A* = UCS dan sifat *admissible & consistent* heuristik graf triase Milestone 1.
