import os
import re
import uuid
import asyncio
from pathlib import Path
from datetime import datetime, timezone

import requests
from bs4 import BeautifulSoup
from pypdf import PdfReader

import chromadb
from chromadb.config import Settings
from chromadb.utils import embedding_functions

from emergentintegrations.llm.chat import LlmChat, UserMessage, TextDelta, StreamDone

EMERGENT_KEY = os.environ.get("EMERGENT_LLM_KEY")
MODEL_PROVIDER = "anthropic"
MODEL_NAME = "claude-sonnet-4-6"

CHROMA_PATH = str(Path(__file__).parent / "chroma_db")
EMBED_MODEL = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"
COLLECTION_NAME = "worklaw_chunks"
MIN_SIMILARITY = 0.20  # seuil de similarité cosinus en dessous duquel un chunk est jugé non pertinent


# ---------- Chunking ----------
def chunk_text(text: str, chunk_size: int = 1100, overlap: int = 180):
    text = re.sub(r"\n{3,}", "\n\n", text).strip()
    if not text:
        return []
    paragraphs = re.split(r"\n\s*\n", text)
    chunks, current = [], ""
    for para in paragraphs:
        para = para.strip()
        if not para:
            continue
        if len(current) + len(para) + 1 <= chunk_size:
            current = f"{current}\n{para}".strip()
        else:
            if current:
                chunks.append(current)
            if len(para) > chunk_size:
                start = 0
                while start < len(para):
                    chunks.append(para[start:start + chunk_size])
                    start += chunk_size - overlap
                current = ""
            else:
                current = para
    if current:
        chunks.append(current)
    return chunks


# ---------- Extraction ----------
def extract_pdf_text(data: bytes) -> str:
    import io
    reader = PdfReader(io.BytesIO(data))
    parts = []
    for page in reader.pages:
        parts.append(page.extract_text() or "")
    return "\n\n".join(parts)


def fetch_url_text(url: str):
    headers = {"User-Agent": "Mozilla/5.0 (compatible; WorkLawAI/1.0)"}
    resp = requests.get(url, headers=headers, timeout=30)
    resp.raise_for_status()
    soup = BeautifulSoup(resp.text, "lxml")
    for tag in soup(["script", "style", "nav", "header", "footer", "aside", "form", "noscript"]):
        tag.decompose()
    title = soup.title.get_text(strip=True) if soup.title else url
    main = soup.find("main") or soup.find("article") or soup.body or soup
    text = main.get_text("\n", strip=True)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return title, text


# ---------- Vector store (ChromaDB + embeddings locaux) ----------
class RagIndex:
    """Base vectorielle locale ChromaDB.
    - Embeddings : sentence-transformers multilingue (local, adapté au français).
    - Persistance sur disque (CHROMA_PATH).
    - Recherche par similarité cosinus.
    MongoDB reste la source de vérité ; Chroma est (re)synchronisé à partir d'elle.
    """

    def __init__(self):
        self._collection = None
        self.lock = asyncio.Lock()

    def _ensure(self):
        if self._collection is None:
            client = chromadb.PersistentClient(
                path=CHROMA_PATH,
                settings=Settings(anonymized_telemetry=False, allow_reset=True),
            )
            ef = embedding_functions.SentenceTransformerEmbeddingFunction(model_name=EMBED_MODEL)
            self._collection = client.get_or_create_collection(
                name=COLLECTION_NAME,
                embedding_function=ef,
                metadata={"hnsw:space": "cosine"},
            )
        return self._collection

    @staticmethod
    def _to_meta(c):
        return {
            "document_id": c["document_id"],
            "doc_title": c["doc_title"],
            "source_type": c["source_type"],
            "source_ref": c["source_ref"],
            "official_ref": c.get("official_ref") or "",
            "chunk_index": c["chunk_index"],
        }

    def _add_sync(self, chunks):
        col = self._ensure()
        col.add(
            ids=[c["id"] for c in chunks],
            documents=[c["text"] for c in chunks],
            metadatas=[self._to_meta(c) for c in chunks],
        )

    async def add_chunks(self, chunks):
        if not chunks:
            return
        async with self.lock:
            await asyncio.to_thread(self._add_sync, chunks)

    async def remove_document(self, document_id):
        async with self.lock:
            def _del():
                col = self._ensure()
                col.delete(where={"document_id": document_id})
            await asyncio.to_thread(_del)

    async def sync(self, db):
        """Aligne Chroma sur MongoDB : ajoute les chunks manquants, supprime les orphelins."""
        async with self.lock:
            mongo_chunks = await db.chunks.find({}, {"_id": 0}).to_list(100000)
            mongo_by_id = {c["id"]: c for c in mongo_chunks}

            def _sync():
                col = self._ensure()
                existing = set(col.get(include=[])["ids"])
                mongo_ids = set(mongo_by_id.keys())
                to_add = [mongo_by_id[i] for i in (mongo_ids - existing)]
                to_remove = list(existing - mongo_ids)
                if to_remove:
                    col.delete(ids=to_remove)
                if to_add:
                    col.add(
                        ids=[c["id"] for c in to_add],
                        documents=[c["text"] for c in to_add],
                        metadatas=[self._to_meta(c) for c in to_add],
                    )
                return col.count()

            return await asyncio.to_thread(_sync)

    async def count(self):
        def _c():
            return self._ensure().count()
        return await asyncio.to_thread(_c)

    async def search(self, query, k=5, per_doc_cap=2):
        def _search():
            col = self._ensure()
            total = col.count()
            if total == 0:
                return []
            res = col.query(
                query_texts=[query],
                n_results=min(total, k * 4),
                include=["documents", "metadatas", "distances"],
            )
            out, per_doc = [], {}
            for i in range(len(res["ids"][0])):
                meta = res["metadatas"][0][i]
                similarity = 1.0 - res["distances"][0][i]  # espace cosinus
                if similarity < MIN_SIMILARITY:
                    continue
                doc_id = meta["document_id"]
                if per_doc.get(doc_id, 0) >= per_doc_cap:
                    continue
                per_doc[doc_id] = per_doc.get(doc_id, 0) + 1
                out.append({
                    "document_id": doc_id,
                    "doc_title": meta["doc_title"],
                    "source_type": meta["source_type"],
                    "source_ref": meta["source_ref"],
                    "official_ref": meta.get("official_ref") or None,
                    "text": res["documents"][0][i],
                    "score": round(similarity, 4),
                })
                if len(out) >= k:
                    break
            return out
        return await asyncio.to_thread(_search)


rag_index = RagIndex()


# ---------- Ingestion ----------
async def ingest_document(db, *, title, source_type, source_ref, text, user_id,
                          official_ref=None):
    doc_id = str(uuid.uuid4())
    pieces = chunk_text(text)
    now = datetime.now(timezone.utc).isoformat()
    document = {
        "id": doc_id,
        "title": title,
        "source_type": source_type,          # 'upload' | 'web' | 'seed'
        "source_ref": source_ref,            # filename or URL
        "official_ref": official_ref,        # e.g. "Code du travail, art. L3141-1"
        "chunk_count": len(pieces),
        "char_count": len(text),
        "user_id": user_id,
        "created_at": now,
    }
    await db.documents.insert_one(dict(document))
    chunk_docs = []
    if pieces:
        chunk_docs = [{
            "id": str(uuid.uuid4()),
            "document_id": doc_id,
            "doc_title": title,
            "source_type": source_type,
            "source_ref": source_ref,
            "official_ref": official_ref,
            "chunk_index": i,
            "text": piece,
            "created_at": now,
        } for i, piece in enumerate(pieces)]
        await db.chunks.insert_many(chunk_docs)
        await rag_index.add_chunks(chunk_docs)
    document.pop("_id", None)
    return document


async def delete_document(db, doc_id: str):
    await db.chunks.delete_many({"document_id": doc_id})
    await db.documents.delete_one({"id": doc_id})
    await rag_index.remove_document(doc_id)


# ---------- LLM answer generation ----------
SYSTEM_PROMPT = (
    "Tu es WorkLaw AI, un assistant juridique spécialisé en droit du travail français. "
    "Ta mission est de faciliter la recherche d'informations, PAS de remplacer un avocat ou un juriste.\n\n"
    "RÈGLES STRICTES :\n"
    "1. Réponds UNIQUEMENT à partir des SOURCES fournies ci-dessous. N'invente jamais d'information.\n"
    "2. Si les sources ne contiennent pas la réponse, dis clairement que tu ne disposes pas de "
    "l'information dans les documents officiels et invite l'utilisateur à consulter un professionnel "
    "ou les sites officiels (legifrance.gouv.fr, service-public.fr).\n"
    "3. Cite précisément tes sources dans le corps de la réponse avec la notation [1], [2], etc. "
    "correspondant aux numéros des sources fournies.\n"
    "4. Rédige en français clair, structuré (listes, paragraphes courts), accessible à un non-juriste.\n"
    "5. Termine toujours par un bref rappel : cette réponse est fournie à titre informatif et ne "
    "constitue pas un conseil juridique.\n"
)


def build_context(sources):
    blocks = []
    for i, s in enumerate(sources, 1):
        ref = s.get("official_ref") or ""
        blocks.append(
            f"[{i}] Document : {s['doc_title']}"
            + (f" — {ref}" if ref else "")
            + f"\nSource : {s['source_ref']}\nExtrait : {s['text']}"
        )
    return "\n\n".join(blocks)


async def stream_answer(question: str, sources, history):
    if sources:
        context = build_context(sources)
        prompt = (
            f"SOURCES OFFICIELLES DISPONIBLES :\n\n{context}\n\n"
            f"----\nQUESTION DE L'UTILISATEUR : {question}\n\n"
            "Réponds en t'appuyant exclusivement sur ces sources et en les citant avec [n]."
        )
    else:
        prompt = (
            f"QUESTION DE L'UTILISATEUR : {question}\n\n"
            "Aucune source officielle pertinente n'a été trouvée dans la base documentaire. "
            "Indique-le clairement et invite à consulter un professionnel ou les sites officiels."
        )

    chat = LlmChat(
        api_key=EMERGENT_KEY,
        session_id=str(uuid.uuid4()),
        system_message=SYSTEM_PROMPT,
    ).with_model(MODEL_PROVIDER, MODEL_NAME)

    async for event in chat.stream_message(UserMessage(text=prompt)):
        if isinstance(event, TextDelta):
            yield event.content
        elif isinstance(event, StreamDone):
            break
