"""
app.py - Milestone 5 | ClaimWise AI (PT Asuransi Kesehatan Inhealth)

Dashboard web interaktif berbasis Gradio untuk staf klaim Inhealth:
  - Chat multi-turn dengan streaming token asli dari Google Gemini
  - Verifikasi sitasi otomatis pasca-streaming + panel sitasi interaktif
  - Accordion <details> untuk jejak penalaran ReAct (Thought -> Action -> Observation)
  - Indikator status real-time untuk tiap alat MCP & pencarian RAG
  - Kontrol human-agency: hentikan proses, percakapan baru, setujui/tandai jawaban, dan catatan staf
  - Label eksplisit "Data Seed Ilustratif" untuk data operasional SQLite

Menjalankan aplikasi:
  uv run python app.py
"""
import asyncio
import html
import os
import threading
import uuid
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

import gradio as gr
from dotenv import load_dotenv

import agent_core as ac
import mcp_server as ms

load_dotenv()

# --------------------------------------------------------------------------- #
# SINGLETON & STATE SESI
# --------------------------------------------------------------------------- #
_KB_LOCK = threading.Lock()
_KB_INSTANCE: Optional[ac.KnowledgeBase] = None
_ACTIVE_CANCELS: dict[str, asyncio.Event] = {}

TOOL_LABELS = {
    ac.RAG_TOOL: ("RAG: Basis Pengetahuan SOP & Kebijakan", "ChromaDB"),
    "check_policy_status": ("MCP: Cek Status & Plafon Polis", "SQLite"),
    "get_claim_status": ("MCP: Status & SLA Klaim", "SQLite"),
    "find_eligible_verifiers": ("MCP: Alokasi Verifikator (M2)", "FastMCP"),
    "calculate_claim_route": ("MCP: Rute Triase Biaya Minimum (M1)", "FastMCP"),
}

EXAMPLE_QUESTIONS = [
    [
        "Klaim CLM-00002 atas polis POL-1002 nilainya Rp18 juta. Apakah polisnya sudah boleh diklaim? "
        "Jelaskan juga aturan masa tunggu menurut SOP validasi polis."
    ],
    ["Berapa batas waktu penyelesaian klaim menurut kebijakan SLA Inhealth?"],
    ["Bagaimana status klaim CLM-00003 dan apakah sudah melewati batas SLA?"],
    [
        "Klaim CLM-00004 berisiko tinggi. Siapa verifikator yang boleh menanganinya dan "
        "berapa biaya rute triase minimumnya jika fraud terbukti?"
    ],
    ["Tolong cek polis pol1001 apakah masih aktif dan berapa sisa plafonnya."],
    ["Cek status klaim CLM-99999 dong."],
    ["Bagaimana cara investasi saham crypto terbaik?"],
]

CUSTOM_CSS = """
:root {
    --cw-navy: #0f3d5e;
    --cw-teal: #0e7490;
    --cw-bg: #f4f7fb;
    --cw-card: #ffffff;
    --cw-border: #dbe4ef;
    --cw-muted: #475569;
}
.gradio-container {
    max-width: 1440px !important;
    margin: 0 auto !important;
    background: var(--cw-bg) !important;
    font-family: 'Inter', 'Segoe UI', system-ui, -apple-system, sans-serif !important;
}
.cw-hero {
    background: linear-gradient(135deg, #0b2e4a 0%, #0f4c75 60%, #0e7490 100%);
    color: #ffffff;
    border-radius: 14px;
    padding: 18px 22px;
    margin-bottom: 12px;
    box-shadow: 0 8px 24px rgba(11, 46, 74, 0.14);
}
.cw-hero-top {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
}
.cw-hero h1 {
    margin: 0;
    font-size: 1.45rem;
    font-weight: 700;
    color: #ffffff;
}
.cw-hero p {
    margin: 6px 0 0 0;
    font-size: 0.92rem;
    color: #e2e8f0;
}
.cw-badges {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
}
.cw-pill {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    padding: 5px 11px;
    border-radius: 999px;
    font-size: 0.78rem;
    font-weight: 600;
    background: rgba(255, 255, 255, 0.14);
    color: #ffffff;
    border: 1px solid rgba(255, 255, 255, 0.25);
}
.cw-pill-warn {
    background: #fef3c7;
    color: #92400e;
    border-color: #f59e0b;
}
.cw-card {
    background: var(--cw-card);
    border: 1px solid var(--cw-border);
    border-radius: 12px;
    padding: 12px 14px;
    box-shadow: 0 2px 8px rgba(15, 61, 94, 0.04);
}
.cw-status-banner {
    border-radius: 10px;
    padding: 10px 14px;
    font-size: 0.88rem;
    border: 1px solid var(--cw-border);
    background: #ffffff;
}
.cw-status-ok { border-left: 4px solid #059669; background: #ecfdf5; color: #065f46; }
.cw-status-run { border-left: 4px solid #0284c7; background: #f0f9ff; color: #075985; }
.cw-status-warn { border-left: 4px solid #d97706; background: #fffbeb; color: #92400e; }
.cw-status-err { border-left: 4px solid #dc2626; background: #fef2f2; color: #991b1b; }
.cw-tool-grid {
    display: grid;
    grid-template-columns: repeat(auto-fit, minmax(220px, 1fr));
    gap: 8px;
}
.cw-tool-item {
    border: 1px solid var(--cw-border);
    border-radius: 10px;
    padding: 9px 11px;
    background: #f8fafc;
}
.cw-tool-head {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 6px;
    margin-bottom: 4px;
}
.cw-tool-name {
    font-size: 0.82rem;
    font-weight: 700;
    color: #0f172a;
}
.cw-tool-meta {
    font-size: 0.76rem;
    color: var(--cw-muted);
    word-break: break-word;
}
.cw-tag {
    font-size: 0.72rem;
    font-weight: 700;
    padding: 2px 8px;
    border-radius: 999px;
    white-space: nowrap;
}
.cw-tag-idle { background: #e2e8f0; color: #334155; }
.cw-tag-running { background: #dbeafe; color: #1d4ed8; }
.cw-tag-success { background: #d1fae5; color: #047857; }
.cw-tag-warn { background: #fef3c7; color: #92400e; }
.cw-tag-error { background: #fee2e2; color: #b91c1c; }
.cw-details {
    border: 1px solid var(--cw-border);
    border-radius: 10px;
    background: #ffffff;
    padding: 8px 12px;
}
.cw-details summary {
    cursor: pointer;
    font-weight: 700;
    font-size: 0.9rem;
    color: var(--cw-navy);
    padding: 4px 0;
}
.cw-trace-list {
    margin: 8px 0 0 0;
    padding: 0;
    list-style: none;
    display: flex;
    flex-direction: column;
    gap: 6px;
    max-height: 320px;
    overflow-y: auto;
}
.cw-trace-step {
    border-left: 3px solid #94a3b8;
    background: #f8fafc;
    padding: 6px 10px;
    border-radius: 6px;
    font-size: 0.82rem;
    line-height: 1.45;
    color: #1e293b;
}
.cw-trace-thought { border-left-color: #6366f1; background: #eef2ff; }
.cw-trace-action { border-left-color: #0284c7; background: #f0f9ff; }
.cw-trace-observation { border-left-color: #059669; background: #ecfdf5; }
.cw-trace-error { border-left-color: #dc2626; background: #fef2f2; }
.cw-trace-guard { border-left-color: #d97706; background: #fffbeb; }
.cw-trace-final { border-left-color: #0f3d5e; background: #e2e8f0; }
.cw-cite-box {
    border: 1px solid var(--cw-border);
    border-radius: 10px;
    padding: 12px;
    background: #ffffff;
    font-size: 0.85rem;
    line-height: 1.5;
}
.cw-cite-text {
    margin-top: 8px;
    padding: 10px;
    border-radius: 8px;
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    white-space: pre-wrap;
    max-height: 220px;
    overflow-y: auto;
    color: #0f172a;
}
.cw-sim-bar {
    height: 6px;
    border-radius: 999px;
    background: #e2e8f0;
    overflow: hidden;
    margin: 6px 0;
}
.cw-sim-fill {
    height: 100%;
    background: linear-gradient(90deg, #0ea5e9, #059669);
}
@media (max-width: 960px) {
    .cw-hero { padding: 14px 14px; }
    .cw-hero h1 { font-size: 1.2rem; }
    .cw-tool-grid { grid-template-columns: 1fr; }
    .gradio-container { padding-left: 8px !important; padding-right: 8px !important; }
}
"""


def get_kb() -> ac.KnowledgeBase:
    """Mengembalikan singleton KnowledgeBase agar model E5 tidak dimuat ulang tiap pertanyaan."""
    global _KB_INSTANCE
    with _KB_LOCK:
        if _KB_INSTANCE is None:
            _KB_INSTANCE = ac.KnowledgeBase()
        return _KB_INSTANCE


def warmup_rag(kb: Optional[ac.KnowledgeBase] = None) -> dict[str, Any]:
    """Memuat model E5 & koleksi ChromaDB lalu menjalankan satu kueri pemanasan secara sinkron."""
    target_kb = kb if kb is not None else get_kb()
    if hasattr(target_kb, "_load"):
        target_kb._load()
    result = target_kb.search("batas waktu penyelesaian klaim Inhealth", top_k=1)
    print("RAG siap", flush=True)
    return result


def check_system_health() -> dict[str, Any]:
    """Memeriksa kesiapan API key, ChromaDB, dan skrip MCP tanpa melempar eksepsi."""
    api_key = (os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY") or "").strip()
    chroma_ok = ac.CHROMA_DIR.exists()
    mcp_ok = ac.MCP_SERVER_SCRIPT.is_file()
    issues = []
    if not api_key:
        issues.append("GEMINI_API_KEY belum diisi (salin .env.example ke .env dan isi kunci API).")
    if not chroma_ok:
        issues.append(f"Direktori ChromaDB belum ditemukan di '{ac.CHROMA_DIR}'.")
    if not mcp_ok:
        issues.append(f"Skrip server MCP tidak ditemukan di '{ac.MCP_SERVER_SCRIPT}'.")
    return {
        "api_key_set": bool(api_key),
        "chroma_ok": chroma_ok,
        "mcp_ok": mcp_ok,
        "collection": ac.CHROMA_COLLECTION,
        "threshold": ac.SIM_THRESHOLD,
        "model": ac.MODEL_NAME,
        "issues": issues,
    }


def render_health_banner(health: Optional[dict[str, Any]] = None) -> str:
    h = health or check_system_health()
    if not h["issues"]:
        return (
            f"<div class='cw-status-banner cw-status-ok'>"
            f"<strong>Sistem Siap</strong> &bull; LLM: <code>{html.escape(h['model'])}</code> &bull; "
            f"RAG: <code>{html.escape(h['collection'])}</code> (threshold <code>{h['threshold']:.4f}</code>) &bull; "
            f"MCP Tools: <code>mcp_server.py</code> &bull; "
            f"<strong>Basis data operasional SQLite menggunakan data seed ilustratif</strong>."
            f"</div>"
        )
    items = "".join(f"<li>{html.escape(msg)}</li>" for msg in h["issues"])
    return (
        "<div class='cw-status-banner cw-status-warn'>"
        "<strong>Perhatian Konfigurasi Sistem:</strong>"
        f"<ul style='margin:6px 0 0 18px;padding:0;'>{items}</ul>"
        "</div>"
    )


def render_exec_status_html(level: str, text: str) -> str:
    cls_map = {
        "ok": "cw-status-ok",
        "running": "cw-status-run",
        "warn": "cw-status-warn",
        "error": "cw-status-err",
    }
    cls = cls_map.get(level, "cw-status-ok")
    return f"<div class='cw-status-banner {cls}'>{html.escape(text)}</div>"


def render_tool_status_html(tool_statuses: Optional[dict[str, dict[str, Any]]] = None) -> str:
    statuses = tool_statuses or ac.ReActAgent._init_tool_statuses()
    badge_map = {
        "idle": ("Siap", "cw-tag-idle"),
        "running": ("Berjalan...", "cw-tag-running"),
        "success": ("Berhasil", "cw-tag-success"),
        "no_relevant_documents": ("Tidak relevan", "cw-tag-warn"),
        "error": ("Gagal", "cw-tag-error"),
    }
    cards = []
    for name in ac.ALL_TOOL_NAMES:
        st = statuses.get(name, {"status": "idle", "calls": 0, "last_message": "Belum dipanggil", "latency_ms": 0.0})
        title, source = TOOL_LABELS.get(name, (name, "Alat"))
        label, tag_cls = badge_map.get(st.get("status", "idle"), ("Siap", "cw-tag-idle"))
        calls = int(st.get("calls", 0))
        detail = st.get("last_message") or "Belum dipanggil"
        cards.append(
            "<div class='cw-tool-item'>"
            "<div class='cw-tool-head'>"
            f"<span class='cw-tool-name'>{html.escape(title)}</span>"
            f"<span class='cw-tag {tag_cls}'>{html.escape(label)}</span>"
            "</div>"
            f"<div class='cw-tool-meta'><code>{html.escape(name)}</code> ({html.escape(source)}) "
            f"&bull; {calls}x &bull; {html.escape(str(detail))}</div>"
            "</div>"
        )
    return f"<div class='cw-tool-grid'>{''.join(cards)}</div>"


def render_trace_details_html(trace: list[ac.TraceStep], opened: bool = False) -> str:
    open_attr = " open" if opened else ""
    if not trace:
        return (
            f"<details class='cw-details'{open_attr}>"
            "<summary>Jejak Penalaran ReAct (Belum ada langkah)</summary>"
            "<p style='font-size:0.84rem;color:#64748b;margin:8px 0 2px;'>"
            "Kirim pertanyaan untuk melihat tahapan Thought, Action, Observation, dan Guard secara transparan.</p>"
            "</details>"
        )
    labels = {
        "thought": "Thought",
        "action": "Action",
        "observation": "Observation",
        "error": "Error / Self-Correction",
        "guard": "Guard",
        "final": "Final Answer",
    }
    rows = []
    for t in trace:
        kind = t.kind if t.kind in labels else "thought"
        lbl = labels[kind]
        rows.append(
            f"<li class='cw-trace-step cw-trace-{kind}'>"
            f"<strong>[Langkah {int(t.step)}] {html.escape(lbl)}:</strong> "
            f"{html.escape(str(t.content))}</li>"
        )
    return (
        f"<details class='cw-details'{open_attr}>"
        f"<summary>Jejak Penalaran ReAct ({len(trace)} langkah tercatat)</summary>"
        f"<ul class='cw-trace-list'>{''.join(rows)}</ul>"
        "</details>"
    )


def format_citation_choice(chunk: dict[str, Any], idx: int) -> str:
    code = chunk.get("doc_code", "INH-DOC")
    c_idx = chunk.get("chunk_index", "?")
    sim = float(chunk.get("similarity", 0.0))
    title = str(chunk.get("title", "Dokumen"))[:46]
    return f"#{idx + 1} | {code} (chunk {c_idx}) | sim={sim:.4f} — {title}"


def render_citation_detail_html(chunks: list[dict[str, Any]], selected_choice: Optional[str] = None) -> str:
    if not chunks:
        return (
            "<div class='cw-cite-box'>"
            "<strong>Panel Sitasi Grounding</strong>"
            "<p style='margin:6px 0 0;color:#64748b;'>"
            "Belum ada potongan dokumen RAG yang ditarik untuk jawaban ini. "
            "Pertanyaan berbasis aturan/SOP akan menampilkan isi chunk, kode dokumen, dan skor similarity di sini."
            "</p></div>"
        )
    chosen = chunks[0]
    if selected_choice:
        for i, ch in enumerate(chunks):
            if format_citation_choice(ch, i) == selected_choice:
                chosen = ch
                break
    code = str(chosen.get("doc_code", "-"))
    title = str(chosen.get("title", "Dokumen Inhealth"))
    section = str(chosen.get("section_title", "-")) or "-"
    doc_type = str(chosen.get("doc_type", "-")) or "-"
    chunk_idx = str(chosen.get("chunk_index", "?"))
    sim = float(chosen.get("similarity", 0.0))
    pct = max(0, min(100, int(round(sim * 100))))
    text = str(chosen.get("text", ""))
    return (
        "<div class='cw-cite-box'>"
        f"<div style='display:flex;justify-content:space-between;flex-wrap:wrap;gap:6px;'>"
        f"<strong>{html.escape(code)} &mdash; {html.escape(title)}</strong>"
        f"<span class='cw-tag cw-tag-success'>Similarity: {sim:.4f} ({pct}%)</span>"
        "</div>"
        f"<div style='font-size:0.8rem;color:#475569;margin-top:4px;'>"
        f"Tipe: <code>{html.escape(doc_type)}</code> &bull; "
        f"Bagian: <em>{html.escape(section)}</em> &bull; "
        f"Chunk: <code>#{html.escape(chunk_idx)}</code> &bull; "
        f"Threshold: <code>{ac.SIM_THRESHOLD:.4f}</code>"
        "</div>"
        f"<div class='cw-sim-bar'><div class='cw-sim-fill' style='width:{pct}%;'></div></div>"
        f"<div class='cw-cite-text'>{html.escape(text)}</div>"
        "</div>"
    )


def handle_review_action(
    decision: str,
    note: str,
    chatbot_history: list[dict[str, Any]],
    review_records: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], str, str]:
    """Mencatat keputusan human-agency staf (Setujui / Tandai untuk Ditinjau + Catatan)."""
    last_answer = ""
    last_question = ""
    for msg in reversed(chatbot_history or []):
        role = msg.get("role")
        txt = ac._extract_plain_text(msg.get("content", "")).strip()
        if role == "assistant" and not last_answer:
            last_answer = txt
        elif role == "user" and last_answer and not last_question:
            last_question = txt
            break

    if not last_answer:
        return review_records, "Belum ada jawaban asisten yang dapat ditinjau.", _format_review_log(review_records)

    entry = {
        "timestamp": datetime.now().strftime("%H:%M:%S"),
        "decision": decision,
        "note": (note or "").strip() or "-",
        "question": last_question[:90],
        "answer_preview": last_answer[:90],
    }
    updated = [entry, *(review_records or [])][:10]
    badge = "Disetujui Staf" if decision == "Disetujui" else "Ditandai untuk Ditinjau Ulang"
    status_text = f"Status Tinjauan Terbaru: **{badge}** ({entry['timestamp']}) — Catatan: {entry['note']}"
    return updated, status_text, _format_review_log(updated)


def _format_review_log(records: list[dict[str, Any]]) -> str:
    if not records:
        return "_Belum ada keputusan tinjauan pada sesi ini._"
    lines = ["| Waktu | Keputusan | Ringkasan Pertanyaan | Catatan Staf |", "|---|---|---|---|"]
    for r in records:
        q = r["question"].replace("|", "/")
        n = r["note"].replace("|", "/")
        lines.append(f"| {r['timestamp']} | **{r['decision']}** | {q} | {n} |")
    return "\n".join(lines)


# --------------------------------------------------------------------------- #
# STREAMING HANDLER GRADIO
# --------------------------------------------------------------------------- #
async def chat_stream_handler(
    user_message: str,
    history: Optional[list[dict[str, Any]]],
    session_id: Optional[str],
    agent_factory=None,
):
    """Generator async Gradio untuk streaming token, jejak ReAct, sitasi, dan status MCP."""
    history = list(history or [])
    sid = session_id or str(uuid.uuid4())
    clean_q = (user_message or "").strip()

    if not clean_q:
        yield (
            history,
            "",
            sid,
            render_exec_status_html("warn", "Input kosong: masukkan pertanyaan seputar SOP, kebijakan, polis, atau klaim."),
            render_trace_details_html([], opened=False),
            render_tool_status_html(),
            gr.update(choices=[], value=None),
            render_citation_detail_html([]),
            [],
        )
        return

    if len(clean_q) > ac.MAX_INPUT_CHARS:
        err_msg = (
            f"Pertanyaan terlalu panjang ({len(clean_q):,} karakter; batas {ac.MAX_INPUT_CHARS:,} karakter). "
            "Mohon ringkas pertanyaan Anda."
        )
        new_hist = history + [
            {"role": "user", "content": clean_q[:200] + "... [dipotong pada tampilan]"},
            {"role": "assistant", "content": err_msg},
        ]
        yield (
            new_hist,
            "",
            sid,
            render_exec_status_html("warn", err_msg),
            render_trace_details_html([ac.TraceStep(0, "guard", err_msg)], opened=True),
            render_tool_status_html(),
            gr.update(choices=[], value=None),
            render_citation_detail_html([]),
            [],
        )
        return

    prev_cancel = _ACTIVE_CANCELS.get(sid)
    if prev_cancel is not None:
        prev_cancel.set()
    cancel_event = asyncio.Event()
    _ACTIVE_CANCELS[sid] = cancel_event

    prior_history = list(history)
    working_history = prior_history + [
        {"role": "user", "content": clean_q},
        {"role": "assistant", "content": "_Sedang menganalisis pertanyaan dan menyiapkan alat..._"},
    ]
    trace_steps: list[ac.TraceStep] = []
    tool_statuses = ac.ReActAgent._init_tool_statuses()
    chunks: list[dict[str, Any]] = []
    selected_choice = None

    yield (
        working_history,
        "",
        sid,
        render_exec_status_html("running", "Memproses pertanyaan dengan pola ReAct..."),
        render_trace_details_html(trace_steps, opened=True),
        render_tool_status_html(tool_statuses),
        gr.update(choices=[], value=None),
        render_citation_detail_html(chunks),
        chunks,
    )

    try:
        agent = agent_factory() if agent_factory is not None else ac.ReActAgent(kb=get_kb())
    except Exception as e:
        err_msg = ac._format_api_error(e) if not isinstance(e, RuntimeError) else str(e)
        working_history[-1]["content"] = f"⚠️ {err_msg}"
        yield (
            working_history,
            "",
            sid,
            render_exec_status_html("error", err_msg),
            render_trace_details_html([ac.TraceStep(0, "error", err_msg)], opened=True),
            render_tool_status_html(tool_statuses),
            gr.update(choices=[], value=None),
            render_citation_detail_html([]),
            [],
        )
        return

    try:
        async with agent:
            if not agent.mcp_available and agent.mcp_error:
                trace_steps.append(ac.TraceStep(0, "guard", f"Peringatan MCP: {agent.mcp_error}"))
            stream_started = False
            async for ev in agent.run_stream(clean_q, history=prior_history, cancel_event=cancel_event):
                ev_type = ev.get("type")
                if ev_type == "trace":
                    trace_steps.append(ev["trace_step"])
                    status_html = render_exec_status_html(
                        "running",
                        f"Langkah {ev.get('step', 0)} ({ev.get('kind', '')}): {str(ev.get('content', ''))[:95]}",
                    )
                    yield (
                        working_history,
                        "",
                        sid,
                        status_html,
                        render_trace_details_html(trace_steps, opened=True),
                        render_tool_status_html(tool_statuses),
                        gr.update(),
                        gr.update(),
                        chunks,
                    )
                elif ev_type == "tool_status":
                    tool_statuses = ev["all_statuses"]
                    t_name = ev["tool"]
                    t_state = ev["state"]["status"]
                    yield (
                        working_history,
                        "",
                        sid,
                        render_exec_status_html("running", f"Alat {t_name}: {t_state}"),
                        render_trace_details_html(trace_steps, opened=True),
                        render_tool_status_html(tool_statuses),
                        gr.update(),
                        gr.update(),
                        chunks,
                    )
                elif ev_type == "citations":
                    chunks = ev["chunks"]
                    choices = [format_citation_choice(c, i) for i, c in enumerate(chunks)]
                    selected_choice = choices[0] if choices else None
                    yield (
                        working_history,
                        "",
                        sid,
                        render_exec_status_html("running", f"Ditemukan {len(chunks)} chunk relevan; menyusun jawaban..."),
                        render_trace_details_html(trace_steps, opened=True),
                        render_tool_status_html(tool_statuses),
                        gr.update(choices=choices, value=selected_choice),
                        render_citation_detail_html(chunks, selected_choice),
                        chunks,
                    )
                elif ev_type == "token":
                    stream_started = True
                    working_history[-1]["content"] = ev["answer"]
                    yield (
                        working_history,
                        "",
                        sid,
                        render_exec_status_html("running", "Streaming token jawaban langsung dari Gemini..."),
                        render_trace_details_html(trace_steps, opened=True),
                        render_tool_status_html(tool_statuses),
                        gr.update(),
                        gr.update(),
                        chunks,
                    )
                elif ev_type == "replace_answer":
                    working_history[-1]["content"] = ev["answer"]
                    yield (
                        working_history,
                        "",
                        sid,
                        render_exec_status_html("running", "Memverifikasi sitasi & grounding jawaban..."),
                        render_trace_details_html(trace_steps, opened=True),
                        render_tool_status_html(tool_statuses),
                        gr.update(),
                        gr.update(),
                        chunks,
                    )
                elif ev_type == "done":
                    res: ac.AgentResult = ev["result"]
                    working_history[-1]["content"] = res.answer
                    chunks = res.retrieved_chunks or chunks
                    choices = [format_citation_choice(c, i) for i, c in enumerate(chunks)]
                    selected_choice = choices[0] if choices else None
                    if res.aborted:
                        banner = render_exec_status_html("warn", "Proses dihentikan oleh pengguna.")
                    elif res.error:
                        banner = render_exec_status_html("error", res.error)
                    elif not res.grounding_ok:
                        banner = render_exec_status_html(
                            "warn",
                            f"Selesai dengan peringatan verifikasi sitasi: {res.grounding_note}",
                        )
                    else:
                        cite_info = ", ".join(res.citations) if res.citations else "tidak ada sitasi dokumen"
                        mode_lbl = "Streaming + Verifikasi Sitasi OK" if stream_started else "Penolakan Aman / Selesai"
                        banner = render_exec_status_html(
                            "ok",
                            f"{mode_lbl} • {res.steps_used} iterasi, {res.tool_calls} alat, sitasi: {cite_info}",
                        )
                    yield (
                        working_history,
                        "",
                        sid,
                        banner,
                        render_trace_details_html(res.trace, opened=False),
                        render_tool_status_html(res.tool_statuses),
                        gr.update(choices=choices, value=selected_choice),
                        render_citation_detail_html(chunks, selected_choice),
                        chunks,
                    )
    except Exception as e:
        err_msg = ac._format_api_error(e)
        working_history[-1]["content"] = f"⚠️ {err_msg}"
        trace_steps.append(ac.TraceStep(1, "error", err_msg))
        yield (
            working_history,
            "",
            sid,
            render_exec_status_html("error", err_msg),
            render_trace_details_html(trace_steps, opened=True),
            render_tool_status_html(tool_statuses),
            gr.update(choices=[], value=None),
            render_citation_detail_html(chunks),
            chunks,
        )
    finally:
        if _ACTIVE_CANCELS.get(sid) is cancel_event:
            _ACTIVE_CANCELS.pop(sid, None)


def stop_active_process(session_id: Optional[str]) -> str:
    """Membatalkan proses streaming yang sedang berjalan untuk sesi terkait."""
    if session_id and session_id in _ACTIVE_CANCELS:
        _ACTIVE_CANCELS[session_id].set()
        return render_exec_status_html("warn", "Permintaan penghentian dikirim; menghentikan proses...")
    return render_exec_status_html("ok", "Tidak ada proses aktif yang sedang berjalan.")


def reset_conversation(session_id: Optional[str]):
    """Memulai percakapan baru dan membersihkan seluruh panel inspeksi."""
    if session_id and session_id in _ACTIVE_CANCELS:
        _ACTIVE_CANCELS[session_id].set()
    new_sid = str(uuid.uuid4())
    return (
        [],
        "",
        new_sid,
        render_exec_status_html("ok", "Percakapan baru siap."),
        render_trace_details_html([], opened=False),
        render_tool_status_html(),
        gr.update(choices=[], value=None),
        render_citation_detail_html([]),
        [],
        "",
        "Status Tinjauan: _Belum ada jawaban ditinjau._",
    )


def on_select_citation(choice: Optional[str], chunks: list[dict[str, Any]]) -> str:
    return render_citation_detail_html(chunks or [], choice)


def build_app() -> gr.Blocks:
    """Membangun antarmuka Gradio Blocks ClaimWise AI."""
    health = check_system_health()

    with gr.Blocks(title="ClaimWise AI — Enterprise Copilot Klaim Inhealth") as demo:
        session_state = gr.State(value=lambda: str(uuid.uuid4()))
        chunks_state = gr.State(value=[])
        review_state = gr.State(value=[])

        gr.HTML(
            """
            <div class='cw-hero'>
                <div class='cw-hero-top'>
                    <div>
                        <h1>ClaimWise AI &mdash; Enterprise Copilot Staf Klaim Inhealth</h1>
                        <p>Asisten verifikasi polis, klaim, alokasi verifikator, dan penelusuran SOP berbasis ReAct + RAG + FastMCP.</p>
                    </div>
                    <div class='cw-badges'>
                        <span class='cw-pill'>Milestone 5 &bull; Gradio Dashboard</span>
                        <span class='cw-pill cw-pill-warn'>Data Operasional: Data Seed Ilustratif</span>
                    </div>
                </div>
            </div>
            """
        )

        health_banner = gr.HTML(value=render_health_banner(health))
        exec_status = gr.HTML(value=render_exec_status_html("ok", "Siap menerima pertanyaan staf klaim."))

        with gr.Row(equal_height=False):
            # Kolom Kiri: Percakapan Utama & Human Agency
            with gr.Column(scale=7, min_width=320):
                chatbot = gr.Chatbot(
                    value=[],
                    label="Ruang Konsultasi Klaim & SOP (Multi-Turn)",
                    height=470,
                    layout="bubble",
                    buttons=["copy", "copy_all"],
                    placeholder=(
                        "<div style='text-align:center;padding:24px;color:#64748b;'>"
                        "<strong>Selamat datang di ClaimWise AI</strong><br>"
                        "Ajukan pertanyaan seputar SOP/kebijakan Inhealth atau cek data polis (<code>POL-XXXX</code>) "
                        "&amp; klaim (<code>CLM-XXXXX</code>) dari data ilustratif di bawah."
                        "</div>"
                    ),
                )

                with gr.Row():
                    msg_box = gr.Textbox(
                        placeholder="Ketik pertanyaan klaim/polis/SOP di sini (maks. 4.000 karakter)...",
                        label="Pertanyaan Staf",
                        lines=2,
                        scale=6,
                    )

                with gr.Row():
                    send_btn = gr.Button("Kirim Pertanyaan", variant="primary", scale=3)
                    stop_btn = gr.Button("Hentikan Proses", variant="stop", scale=2)
                    new_btn = gr.Button("Percakapan Baru", variant="secondary", scale=2)

                gr.Examples(
                    examples=EXAMPLE_QUESTIONS,
                    inputs=[msg_box],
                    label="Contoh Pertanyaan Cepat (Skenario S1–S7)",
                )

                with gr.Group():
                    gr.Markdown("#### Kontrol Human-Agency & Tinjauan Staf")
                    review_note = gr.Textbox(
                        label="Catatan Staf / Auditor",
                        placeholder="Tambahkan catatan verifikasi atau alasan peninjauan ulang...",
                        lines=2,
                    )
                    with gr.Row():
                        approve_btn = gr.Button("Setujui Jawaban", variant="secondary")
                        flag_btn = gr.Button("Tandai untuk Ditinjau", variant="secondary")
                    review_status_md = gr.Markdown("Status Tinjauan: _Belum ada jawaban ditinjau._")
                    with gr.Accordion("Riwayat Keputusan Tinjauan Sesi Ini", open=False):
                        review_log_md = gr.Markdown("_Belum ada keputusan tinjauan pada sesi ini._")

            # Kolom Kanan: Transparansi Alat, Jejak ReAct, & Panel Sitasi Interaktif
            with gr.Column(scale=5, min_width=300):
                gr.Markdown("### Transparansi & Grounding")
                tool_status_html = gr.HTML(value=render_tool_status_html())
                trace_html = gr.HTML(value=render_trace_details_html([], opened=False))

                gr.Markdown("#### Panel Sitasi Grounding Interaktif")
                citation_dropdown = gr.Dropdown(
                    choices=[],
                    value=None,
                    label="Pilih Sitasi Dokumen (Kode, Chunk, Similarity)",
                    interactive=True,
                )
                citation_detail_html = gr.HTML(value=render_citation_detail_html([]))

        stream_outputs = [
            chatbot,
            msg_box,
            session_state,
            exec_status,
            trace_html,
            tool_status_html,
            citation_dropdown,
            citation_detail_html,
            chunks_state,
        ]

        send_event = send_btn.click(
            fn=chat_stream_handler,
            inputs=[msg_box, chatbot, session_state],
            outputs=stream_outputs,
        )
        submit_event = msg_box.submit(
            fn=chat_stream_handler,
            inputs=[msg_box, chatbot, session_state],
            outputs=stream_outputs,
        )

        stop_btn.click(
            fn=stop_active_process,
            inputs=[session_state],
            outputs=[exec_status],
            cancels=[send_event, submit_event],
        )

        new_btn.click(
            fn=reset_conversation,
            inputs=[session_state],
            outputs=[
                chatbot,
                msg_box,
                session_state,
                exec_status,
                trace_html,
                tool_status_html,
                citation_dropdown,
                citation_detail_html,
                chunks_state,
                review_note,
                review_status_md,
            ],
            cancels=[send_event, submit_event],
        )

        citation_dropdown.change(
            fn=on_select_citation,
            inputs=[citation_dropdown, chunks_state],
            outputs=[citation_detail_html],
        )

        approve_btn.click(
            fn=lambda note, hist, recs: handle_review_action("Disetujui", note, hist, recs),
            inputs=[review_note, chatbot, review_state],
            outputs=[review_state, review_status_md, review_log_md],
        )
        flag_btn.click(
            fn=lambda note, hist, recs: handle_review_action("Ditandai untuk Ditinjau", note, hist, recs),
            inputs=[review_note, chatbot, review_state],
            outputs=[review_state, review_status_md, review_log_md],
        )

    return demo


def main():
    ms.init_db()
    demo = build_app()
    try:
        warmup_rag()
    except Exception as exc:
        print(f"Peringatan pemanasan RAG gagal: {exc}", flush=True)
    port = int(os.getenv("GRADIO_SERVER_PORT", "7860"))
    host = os.getenv("GRADIO_SERVER_NAME", "127.0.0.1")
    demo.queue(default_concurrency_limit=4).launch(
        server_name=host,
        server_port=port,
        theme=gr.themes.Soft(primary_hue="sky", secondary_hue="teal"),
        css=CUSTOM_CSS,
    )


if __name__ == "__main__":
    main()
