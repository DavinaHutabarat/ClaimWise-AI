"""
agent_core.py - Milestone 4 | ClaimWise AI (PT Asuransi Kesehatan Inhealth)

Agen ReAct (Thought -> Action -> Observation) yang menggabungkan:
  * LLM        : Google Gemini 2.5 Flash via SDK resmi `google-genai`
  * RAG        : ChromaDB + Sentence-Transformers dari Milestone 3 (alat `search_knowledge_base`)
  * MCP tools  : server FastMCP `mcp_server.py` (alat operasional klaim)

Fitur kunci:
  - Agen memutuskan sendiri kapan memakai RAG dan kapan memanggil alat MCP (function calling manual,
    sehingga setiap langkah dapat direkam sebagai thought trace).
  - Self-correction: galat alat dikembalikan ke LLM sebagai Observation agar argumen diperbaiki.
  - Guard: batas langkah, deteksi panggilan duplikat (anti infinite-loop), retry galat API sementara.
  - Mitigasi halusinasi: threshold similarity 0.50 (M3), sitasi wajib [INH-XXX-000 | judul | chunk n],
    verifikasi sitasi terhadap dokumen yang benar-benar diambil, dan penolakan aman deterministik.

Pemakaian:
  python agent_core.py --query "Berapa batas waktu penyelesaian klaim?"
  python agent_core.py --chat
  python agent_core.py --run-scenarios        # menyimpan transkrip ke docs/transcripts/
"""
import argparse
import asyncio
import json
import os
import re
import sys
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any, Optional

from dotenv import load_dotenv
from fastmcp import Client
from fastmcp.client.transports import PythonStdioTransport
from google import genai
from google.genai import errors as genai_errors
from google.genai import types

load_dotenv()
BASE_DIR = Path(__file__).resolve().parent

# --------------------------------------------------------------------------- #
# KONFIGURASI (ubah lewat file .env; samakan dengan kode Milestone 3 Anda)
# --------------------------------------------------------------------------- #
MODEL_NAME = os.getenv("GEMINI_MODEL", "gemini-2.5-flash")
CHROMA_DIR = Path(os.getenv("CHROMA_DB_DIR", BASE_DIR / "data" / "chroma_db"))
CHROMA_COLLECTION = os.getenv("CHROMA_COLLECTION", "inhealth_corpus")
EMBED_MODEL = os.getenv("EMBED_MODEL", "paraphrase-multilingual-MiniLM-L12-v2")
SIM_THRESHOLD = float(os.getenv("SIM_THRESHOLD", "0.50"))   # hasil kalibrasi Milestone 3
TOP_K = int(os.getenv("RAG_TOP_K", "4"))
MAX_STEPS = int(os.getenv("AGENT_MAX_STEPS", "8"))
MCP_SERVER_SCRIPT = BASE_DIR / "mcp_server.py"
RAG_TOOL = "search_knowledge_base"

# Kode dokumen sesuai Tabel 1.1 Milestone 3 (kunci = nomor awal nama berkas / doc_id)
DOC_CODES = {
    "01": "INH-SOP-001", "02": "INH-SOP-002", "03": "INH-POL-003", "04": "INH-SOP-004",
    "05": "INH-SOP-005", "06": "INH-GDL-006", "07": "INH-POL-007", "08": "INH-POL-008",
    "09": "INH-POL-009", "10": "INH-POL-010", "11": "INH-POL-011", "12": "INH-GDL-012",
    "13": "INH-POL-013", "14": "INH-FAQ-014",
}
CITATION_RE = re.compile(r"\[(INH-[A-Z]{3}-\d{3})\b")
REFUSAL_TEXT = ("Maaf, informasi tersebut tidak ditemukan dalam basis pengetahuan internal Inhealth "
                "maupun sistem operasional klaim, sehingga saya tidak dapat menjawabnya dengan benar. "
                "Silakan ajukan pertanyaan seputar SOP, kebijakan, atau data klaim/polis Inhealth.")

SYSTEM_PROMPT = f"""Kamu adalah ClaimWise AI, Enterprise Copilot untuk PT Asuransi Kesehatan Inhealth.
Tugasmu membantu staf klaim memakai pola ReAct: nalar -> aksi (panggil alat) -> amati hasil -> ulangi -> jawab.

ALAT:
- {RAG_TOOL}: mencari SOP/kebijakan/pedoman/FAQ internal (aturan, prosedur, batas waktu, definisi).
- check_policy_status, get_claim_status, find_eligible_verifiers, calculate_claim_route: data operasional nyata
  (status polis & klaim, verifikator, rute triase).

ATURAN WAJIB:
1. Sebelum SETIAP pemanggilan alat, tulis satu kalimat singkat berawalan "Thought:" yang menjelaskan alasanmu.
2. Pertanyaan tentang aturan/prosedur/kebijakan -> WAJIB {RAG_TOOL}. Pertanyaan tentang data spesifik
   (ID polis POL-XXXX / klaim CLM-XXXXX) -> WAJIB alat operasional. Pertanyaan campuran -> pakai keduanya.
3. Jangan memanggil alat yang tidak perlu dan jangan mengulang panggilan dengan argumen yang sama.
4. Jawab HANYA dari hasil alat (Observation). Dilarang memakai pengetahuan luar atau menebak angka/ID/aturan.
5. Setiap fakta dari dokumen WAJIB disertai sitasi persis seperti field `citation` pada hasil pencarian,
   contoh: [INH-SOP-002 | SOP Validasi Polis | chunk 3]. Jangan membuat sitasi yang tidak ada di hasil.
6. Fakta dari alat operasional disebutkan sumbernya sebagai (sumber: nama_alat).
7. Jika {RAG_TOOL} berstatus "no_relevant_documents" atau alat operasional mengembalikan galat "tidak ditemukan",
   katakan dengan jujur informasi tidak ditemukan. Jangan mengarang.
8. Jika alat mengembalikan galat validasi argumen, perbaiki argumen sesuai pesan galat lalu coba lagi (maksimal sekali per alat).
9. Jawab dalam Bahasa Indonesia yang ringkas, jelas, dan profesional. Nominal ditulis format Rupiah.
"""


# --------------------------------------------------------------------------- #
# KNOWLEDGE BASE (RAG) - memakai ChromaDB hasil Milestone 3
# --------------------------------------------------------------------------- #
class KnowledgeBase:
    """Pembungkus pencarian semantik ChromaDB (cosine) dengan threshold penolakan out-of-domain."""

    def __init__(self, persist_dir=CHROMA_DIR, collection_name=CHROMA_COLLECTION,
                 embed_model=EMBED_MODEL, threshold=SIM_THRESHOLD):
        self.persist_dir, self.collection_name = Path(persist_dir), collection_name
        self.embed_model_name, self.threshold = embed_model, threshold
        self._collection = None
        self._embedder = None

    def _load(self):
        if self._collection is not None:
            return
        import chromadb
        from sentence_transformers import SentenceTransformer
        if not self.persist_dir.exists():
            raise RuntimeError(f"Folder ChromaDB tidak ditemukan: {self.persist_dir}. "
                               "Atur CHROMA_DB_DIR di .env sesuai path PersistentClient Milestone 3.")
        client = chromadb.PersistentClient(path=str(self.persist_dir))
        names = [c if isinstance(c, str) else c.name for c in client.list_collections()]
        if not names:
            raise RuntimeError("ChromaDB kosong. Jalankan pipeline indexing Milestone 3 terlebih dahulu.")
        if self.collection_name not in names:
            if len(names) == 1:
                self.collection_name = names[0]
            else:  # beberapa kombinasi model/chunking: jangan menebak, salah pilih = hasil pencarian salah
                raise RuntimeError(
                    f"Collection '{self.collection_name}' tidak ditemukan. Collection tersedia: {names}. "
                    "Isi CHROMA_COLLECTION di .env dengan collection yang memakai model embedding "
                    f"{self.embed_model_name} dan konfigurasi chunking terpilih Milestone 3.")
        self._collection = client.get_collection(self.collection_name)
        self._embedder = SentenceTransformer(self.embed_model_name)

    @staticmethod
    def doc_code(doc_id: str) -> str:
        m = re.match(r"(\d{2})", str(doc_id))
        return DOC_CODES.get(m.group(1), f"INH-DOC-{m.group(1)}") if m else "INH-DOC-000"

    def search(self, query: str, top_k: int = TOP_K, checkpoint_stage: Optional[str] = None) -> dict:
        self._load()
        top_k = max(1, min(int(top_k or TOP_K), 8))
        emb = self._embedder.encode([query], normalize_embeddings=True).tolist()
        where = {"checkpoint_stage": checkpoint_stage} if checkpoint_stage else None
        res = self._collection.query(query_embeddings=emb, n_results=top_k, where=where,
                                     include=["documents", "metadatas", "distances"])
        if where and not res["ids"][0]:  # filter terlalu sempit -> ulangi tanpa filter
            res = self._collection.query(query_embeddings=emb, n_results=top_k,
                                         include=["documents", "metadatas", "distances"])
        hits = []
        for text, meta, dist in zip(res["documents"][0], res["metadatas"][0], res["distances"][0]):
            sim = round(1.0 - float(dist), 4)          # jarak cosine -> similarity (Milestone 3, Bab 2.2)
            meta = meta or {}
            code = self.doc_code(meta.get("doc_id", ""))
            title = meta.get("title", "Dokumen Inhealth")
            idx = meta.get("chunk_index", "?")
            hits.append({"citation": f"[{code} | {title} | chunk {idx}]", "doc_code": code,
                         "title": title, "chunk_index": idx, "similarity": sim, "text": text})
        top_score = max((h["similarity"] for h in hits), default=0.0)
        relevant = [h for h in hits if h["similarity"] >= self.threshold]
        if top_score < self.threshold or not relevant:
            return {"status": "no_relevant_documents", "top_similarity": top_score,
                    "threshold": self.threshold,
                    "message": "Tidak ada dokumen korpus yang relevan (di bawah threshold). "
                               "Jangan menjawab dari pengetahuan luar; sampaikan bahwa informasi tidak ditemukan."}
        return {"status": "ok", "top_similarity": top_score, "threshold": self.threshold,
                "results": relevant,
                "instruction": "Jawab hanya dari 'text' di bawah ini dan sertakan field 'citation' apa adanya."}


RAG_DECLARATION = types.FunctionDeclaration(
    name=RAG_TOOL,
    description=("Cari informasi pada basis pengetahuan internal Inhealth (14 dokumen SOP, kebijakan, "
                 "pedoman, dan FAQ klaim). Gunakan untuk pertanyaan aturan, prosedur, batas waktu, atau definisi."),
    parameters_json_schema={
        "type": "object",
        "properties": {
            "query": {"type": "string", "description": "Kalimat pencarian dalam Bahasa Indonesia"},
            "top_k": {"type": "integer", "minimum": 1, "maximum": 8, "description": "Jumlah potongan dokumen (default 4)"},
            "checkpoint_stage": {"type": "string", "description": "(Opsional) filter tahap klaim, mis. PolicyValidation, FraudInvestigation"},
        },
        "required": ["query"],
    },
)


# --------------------------------------------------------------------------- #
# STRUKTUR DATA JEJAK
# --------------------------------------------------------------------------- #
@dataclass
class TraceStep:
    step: int
    kind: str          # thought | action | observation | error | guard | final
    content: str


@dataclass
class AgentResult:
    question: str
    answer: str
    trace: list = field(default_factory=list)
    steps_used: int = 0
    tool_calls: int = 0
    citations: list = field(default_factory=list)
    grounding_ok: bool = True
    grounding_note: str = ""

    def to_markdown(self) -> str:
        icon = {"thought": "Thought", "action": "Action", "observation": "Observation",
                "error": "Error (self-correction)", "guard": "Guard", "final": "Final Answer"}
        lines = [f"**Pertanyaan:** {self.question}", ""]
        for t in self.trace:
            lines.append(f"- **[Langkah {t.step}] {icon.get(t.kind, t.kind)}:** {t.content}")
        lines += ["", f"**Jawaban akhir:**", "", self.answer, "",
                  f"*Ringkasan: {self.steps_used} iterasi, {self.tool_calls} pemanggilan alat, "
                  f"sitasi terverifikasi: {', '.join(self.citations) or '-'}; "
                  f"grounding {'OK' if self.grounding_ok else 'PERLU DICEK'} {self.grounding_note}*"]
        return "\n".join(lines)


def check_grounding(answer: str, retrieved_codes: set, rag_hit: bool) -> tuple:
    """Verifikasi sitasi: wajib ada bila RAG berhasil, dan setiap kode harus berasal dari hasil pencarian."""
    cited = set(CITATION_RE.findall(answer))
    unknown = cited - retrieved_codes
    if unknown:
        return False, f"Sitasi tidak ada pada hasil pencarian: {sorted(unknown)}"
    if rag_hit and not cited:
        return False, "Jawaban berbasis dokumen tetapi tidak menyertakan sitasi sumber."
    return True, ""


def _short(obj: Any, limit: int = 450) -> str:
    s = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False)
    return s if len(s) <= limit else s[:limit] + f"... [dipotong, total {len(s)} karakter]"


def _mcp_text(result) -> str:
    return "\n".join(getattr(c, "text", "") or "" for c in result.content).strip()


def _tool_schema(tool) -> dict:
    return getattr(tool, "input_schema", None) or getattr(tool, "inputSchema")


# --------------------------------------------------------------------------- #
# AGEN REACT
# --------------------------------------------------------------------------- #
class ReActAgent:
    def __init__(self, kb: Optional[KnowledgeBase] = None, max_steps: int = MAX_STEPS, api_key: Optional[str] = None):
        key = api_key or os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY belum diatur. Salin .env.example menjadi .env dan isi API key.")
        self.client = genai.Client(api_key=key)
        self.kb = kb or KnowledgeBase()
        self.max_steps = max_steps
        self.mcp: Optional[Client] = None
        self.declarations: list = [RAG_DECLARATION]
        self.mcp_tool_names: set = set()

    async def __aenter__(self):
        transport = PythonStdioTransport(MCP_SERVER_SCRIPT, python_cmd=sys.executable)
        self.mcp = Client(transport)
        await self.mcp.__aenter__()
        for t in await self.mcp.list_tools():
            self.mcp_tool_names.add(t.name)
            self.declarations.append(types.FunctionDeclaration(
                name=t.name, description=t.description or "", parameters_json_schema=_tool_schema(t)))
        return self

    async def __aexit__(self, *exc):
        if self.mcp is not None:
            await self.mcp.__aexit__(*exc)

    # -- panggilan LLM dengan retry untuk galat sementara (429/5xx) --
    async def _generate(self, contents, with_tools=True):
        cfg = types.GenerateContentConfig(
            system_instruction=SYSTEM_PROMPT, temperature=0.1,
            thinking_config=types.ThinkingConfig(include_thoughts=True),
            tools=[types.Tool(function_declarations=self.declarations)] if with_tools else None,
            automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),
        )
        delay = 2.0
        for attempt in range(4):
            try:
                return await self.client.aio.models.generate_content(model=MODEL_NAME, contents=contents, config=cfg)
            except genai_errors.APIError as e:
                if getattr(e, "code", None) in (429, 500, 503, 504) and attempt < 3:
                    await asyncio.sleep(delay)
                    delay *= 2
                    continue
                raise

    # -- eksekusi satu alat; mengembalikan (payload untuk LLM, apakah_sukses) --
    async def _execute(self, name: str, args: dict) -> tuple:
        try:
            if name == RAG_TOOL:
                if not isinstance(args.get("query"), str) or not args["query"].strip():
                    return {"error": "Argumen 'query' wajib berupa teks tidak kosong."}, False
                out = await asyncio.to_thread(self.kb.search, args["query"], args.get("top_k", TOP_K),
                                              args.get("checkpoint_stage"))
                return out, out.get("status") == "ok"
            if name in self.mcp_tool_names:
                res = await self.mcp.call_tool(name, args, raise_on_error=False)
                text = _mcp_text(res)
                if res.is_error:
                    return {"error": text}, False
                try:
                    return json.loads(text), True
                except json.JSONDecodeError:
                    return {"result": text}, True
            return {"error": f"Alat '{name}' tidak tersedia. Alat yang ada: {[RAG_TOOL, *sorted(self.mcp_tool_names)]}"}, False
        except Exception as e:  # galat tak terduga tidak boleh mematikan agen
            return {"error": f"{type(e).__name__}: {e}"}, False

    async def run(self, question: str) -> AgentResult:
        contents = [types.Content(role="user", parts=[types.Part(text=question)])]
        trace, seen = [], set()
        retrieved_codes, rag_called, rag_hit = set(), False, False
        mcp_ok, total_calls, nudged, empties = 0, 0, False, 0
        answer, step = "", 0

        for step in range(1, self.max_steps + 1):
            resp = await self._generate(contents)
            cand = resp.candidates[0] if resp.candidates else None
            parts = list(cand.content.parts) if (cand and cand.content and cand.content.parts) else []
            if not parts:  # respons kosong -> dorong sekali, lalu menyerah
                empties += 1
                trace.append(TraceStep(step, "guard", "Respons model kosong; meminta model melanjutkan."))
                if empties > 2:
                    break
                contents.append(types.Content(role="user", parts=[types.Part(text="Lanjutkan sesuai aturan.")]))
                continue

            thoughts = " ".join(p.text for p in parts if getattr(p, "thought", False) and p.text).strip()
            texts = "".join(p.text for p in parts if p.text and not getattr(p, "thought", False)).strip()
            calls = [p.function_call for p in parts if p.function_call]

            if calls:
                note = " ".join(x for x in (texts, thoughts) if x)
                trace.append(TraceStep(step, "thought", _short(note, 600) if note else
                                       "(model langsung memanggil alat tanpa narasi)"))
                contents.append(cand.content)  # pertahankan thought signature
                responses = []
                for fc in calls:
                    args = dict(fc.args or {})
                    sig = (fc.name, json.dumps(args, sort_keys=True, default=str))
                    trace.append(TraceStep(step, "action", f"{fc.name}({_short(args, 300)})"))
                    if sig in seen:  # guard anti-loop
                        payload, ok = {"error": "Panggilan duplikat dengan argumen sama. Gunakan hasil sebelumnya "
                                                "atau ubah argumen; jika data memang tidak ada, jawab tidak ditemukan."}, False
                        trace.append(TraceStep(step, "guard", "Panggilan duplikat diblokir (anti infinite-loop)."))
                    else:
                        seen.add(sig)
                        total_calls += 1
                        payload, ok = await self._execute(fc.name, args)
                    if fc.name == RAG_TOOL:
                        rag_called = True
                        if payload.get("status") == "ok":
                            rag_hit = True
                            retrieved_codes |= {h["doc_code"] for h in payload["results"]}
                    elif ok:
                        mcp_ok += 1
                    kind = "observation" if ok or payload.get("status") == "no_relevant_documents" else "error"
                    summary = payload
                    if payload.get("status") == "ok":  # ringkas untuk transkrip
                        summary = {"status": "ok", "top_similarity": payload["top_similarity"],
                                   "citations": [h["citation"] + f" (sim={h['similarity']})" for h in payload["results"]]}
                    trace.append(TraceStep(step, kind, _short(summary)))
                    responses.append(types.Part.from_function_response(name=fc.name, response={"result": payload}))
                contents.append(types.Content(role="user", parts=responses))
                continue

            # --- tidak ada pemanggilan alat: kandidat jawaban akhir ---
            if total_calls == 0 and not nudged:
                nudged = True
                trace.append(TraceStep(step, "guard", "Model menjawab tanpa memakai alat; diminta memakai alat."))
                contents.append(cand.content)
                contents.append(types.Content(role="user", parts=[types.Part(text=(
                    "Kamu belum memakai alat. Jawaban hanya boleh bersumber dari alat. "
                    "Panggil alat yang sesuai terlebih dahulu."))]))
                continue
            answer = texts
            break
        else:
            answer = ""

        # --- batas langkah tercapai / tidak ada jawaban: paksa sintesis tanpa alat ---
        if not answer:
            trace.append(TraceStep(step, "guard", "Batas langkah tercapai; memaksa sintesis jawaban dari observasi."))
            contents.append(types.Content(role="user", parts=[types.Part(text=(
                "Batas langkah tercapai. Susun jawaban final HANYA dari observasi yang sudah ada, "
                "lengkap dengan sitasi. Jika tidak cukup, katakan informasi tidak ditemukan."))]))
            resp = await self._generate(contents, with_tools=False)
            answer = (resp.text or "").strip()

        # --- penolakan aman deterministik ---
        if total_calls > 0 and rag_called and not rag_hit and mcp_ok == 0:
            trace.append(TraceStep(step, "guard", "Tidak ada dokumen relevan & tidak ada data operasional -> penolakan aman."))
            answer = REFUSAL_TEXT
        elif total_calls == 0:
            answer = REFUSAL_TEXT
            trace.append(TraceStep(step, "guard", "Tidak ada alat yang menghasilkan bukti -> penolakan aman."))

        # --- verifikasi sitasi + satu kali revisi (self-correction) ---
        ok, why = check_grounding(answer, retrieved_codes, rag_hit)
        if not ok:
            trace.append(TraceStep(step, "error", f"Verifikasi grounding gagal: {why} Meminta revisi."))
            contents.append(types.Content(role="model", parts=[types.Part(text=answer)]))
            contents.append(types.Content(role="user", parts=[types.Part(text=(
                f"Revisi jawabanmu. Masalah: {why} Gunakan hanya sitasi dari hasil pencarian "
                f"({sorted(retrieved_codes)}) dengan format [KODE | judul | chunk n]. Hapus klaim tanpa dukungan."))]))
            resp = await self._generate(contents, with_tools=False)
            answer = (resp.text or answer).strip()
            ok, why = check_grounding(answer, retrieved_codes, rag_hit)

        trace.append(TraceStep(step, "final", "Jawaban disintesis dari observasi."))
        return AgentResult(question=question, answer=answer, trace=trace, steps_used=step,
                           tool_calls=total_calls, citations=sorted(set(CITATION_RE.findall(answer))),
                           grounding_ok=ok, grounding_note=why)


# --------------------------------------------------------------------------- #
# SKENARIO UJI (untuk Laporan Transkrip Percakapan)
# --------------------------------------------------------------------------- #
SCENARIOS = [
    ("S1 - Multi-langkah (RAG + MCP): klaim rawat inap & aturan masa tunggu",
     "Klaim CLM-00002 atas polis POL-1002 nilainya Rp18 juta. Apakah polisnya sudah boleh diklaim? "
     "Jelaskan juga aturan masa tunggu menurut SOP validasi polis."),
    ("S2 - Hanya RAG: batas waktu SLA",
     "Berapa batas waktu penyelesaian klaim menurut kebijakan SLA Inhealth?"),
    ("S3 - Hanya MCP: status & SLA klaim",
     "Bagaimana status klaim CLM-00003 dan apakah sudah melewati batas SLA?"),
    ("S4 - Multi-alat MCP: verifikator & rute triase",
     "Klaim CLM-00004 berisiko tinggi. Siapa verifikator yang boleh menanganinya dan berapa biaya rute triase "
     "minimumnya jika fraud terbukti?"),
    ("S5 - Self-correction: format ID salah",
     "Tolong cek polis pol1001 apakah masih aktif dan berapa sisa plafonnya."),
    ("S6 - Data tidak ada (anti-halusinasi)",
     "Cek status klaim CLM-99999 dong."),
    ("S7 - Out-of-domain (penolakan aman)",
     "Bagaimana cara investasi saham crypto terbaik?"),
]


async def run_scenarios(agent: ReActAgent) -> Path:
    out_dir = BASE_DIR / "docs" / "transcripts"
    out_dir.mkdir(parents=True, exist_ok=True)
    path = out_dir / f"transkrip_{datetime.now():%Y%m%d_%H%M%S}.md"
    chunks = [f"# Transkrip Uji Agen ReAct ClaimWise AI\n\nModel: `{MODEL_NAME}` | Waktu: {datetime.now():%Y-%m-%d %H:%M}\n"]
    for title, q in SCENARIOS:
        print(f"\n=== {title} ===")
        try:
            res = await agent.run(q)
            md = res.to_markdown()
        except Exception as e:
            md = f"**Pertanyaan:** {q}\n\n**GAGAL:** {type(e).__name__}: {e}"
        print(md)
        chunks.append(f"\n## {title}\n\n{md}\n")
    path.write_text("\n".join(chunks), encoding="utf-8")
    print(f"\nTranskrip disimpan: {path}")
    return path


async def _main():
    for stream in (sys.stdout, sys.stderr):  # Windows/PowerShell: hindari UnicodeEncodeError
        if hasattr(stream, "reconfigure"):
            stream.reconfigure(encoding="utf-8", errors="replace")
    ap = argparse.ArgumentParser(description="ClaimWise AI - Agen ReAct (LLM + RAG + MCP)")
    ap.add_argument("--query", help="Satu pertanyaan")
    ap.add_argument("--chat", action="store_true", help="Mode interaktif")
    ap.add_argument("--run-scenarios", action="store_true", help="Jalankan semua skenario uji")
    ap.add_argument("--list-collections", action="store_true", help="Tampilkan collection ChromaDB yang tersedia")
    args = ap.parse_args()
    if args.list_collections:
        import chromadb
        cl = chromadb.PersistentClient(path=str(CHROMA_DIR))
        for c in cl.list_collections():
            name = c if isinstance(c, str) else c.name
            print(f"{name}  ({cl.get_collection(name).count()} chunk)")
        return
    async with ReActAgent() as agent:
        if args.run_scenarios:
            await run_scenarios(agent)
        elif args.query:
            print((await agent.run(args.query)).to_markdown())
        elif args.chat:
            print("ClaimWise AI siap. Ketik 'exit' untuk keluar.")
            while True:
                q = input("\nAnda> ").strip()
                if q.lower() in ("exit", "quit", ""):
                    break
                print((await agent.run(q)).to_markdown())
        else:
            ap.print_help()


if __name__ == "__main__":
    asyncio.run(_main())
