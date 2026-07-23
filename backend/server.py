from dotenv import load_dotenv
from pathlib import Path

ROOT_DIR = Path(__file__).parent
load_dotenv(ROOT_DIR / ".env")

import os
import json
import uuid
import logging
from datetime import datetime, timezone
from typing import Optional, List

from fastapi import FastAPI, APIRouter, Request, Response, HTTPException, Depends, UploadFile, File, Form
from fastapi.responses import StreamingResponse
from starlette.middleware.cors import CORSMiddleware
from motor.motor_asyncio import AsyncIOMotorClient
from pydantic import BaseModel, EmailStr, Field

import auth as auth_mod
from rag import (
    rag_index, ingest_document, delete_document, stream_answer,
    extract_pdf_text, fetch_url_text,
)
from seed_data import SEED_DOCUMENTS

logging.basicConfig(level=logging.INFO,
                    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s")
logger = logging.getLogger("worklaw")

mongo_url = os.environ["MONGO_URL"]
client = AsyncIOMotorClient(mongo_url)
db = client[os.environ["DB_NAME"]]

app = FastAPI(title="WorkLaw AI")
api_router = APIRouter(prefix="/api")


# ---------------- Models ----------------
class RegisterInput(BaseModel):
    email: EmailStr
    password: str = Field(min_length=6)
    name: str


class LoginInput(BaseModel):
    email: EmailStr
    password: str


class ChatInput(BaseModel):
    message: str
    conversation_id: Optional[str] = None


class WebIngestInput(BaseModel):
    url: str


async def current_user(request: Request):
    return await auth_mod.get_current_user(request, db)


def public_user(user: dict):
    return {"id": user["id"], "email": user["email"], "name": user.get("name"),
            "role": user.get("role", "user")}


# ---------------- Auth routes ----------------
@api_router.post("/auth/register")
async def register(payload: RegisterInput, response: Response):
    email = payload.email.lower()
    if await db.users.find_one({"email": email}):
        raise HTTPException(status_code=400, detail="Un compte existe déjà avec cet email.")
    doc = {
        "email": email,
        "password_hash": auth_mod.hash_password(payload.password),
        "name": payload.name,
        "role": "user",
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    result = await db.users.insert_one(doc)
    uid = str(result.inserted_id)
    access = auth_mod.create_access_token(uid, email)
    refresh = auth_mod.create_refresh_token(uid)
    auth_mod.set_auth_cookies(response, access, refresh)
    return {"id": uid, "email": email, "name": payload.name, "role": "user", "token": access}


@api_router.post("/auth/login")
async def login(payload: LoginInput, request: Request, response: Response):
    email = payload.email.lower()
    ip = request.client.host if request.client else "unknown"
    identifier = f"{ip}:{email}"
    await auth_mod.check_brute_force(db, identifier)
    user = await db.users.find_one({"email": email})
    if not user or not auth_mod.verify_password(payload.password, user["password_hash"]):
        await auth_mod.record_failed(db, identifier)
        raise HTTPException(status_code=401, detail="Email ou mot de passe incorrect.")
    await auth_mod.clear_attempts(db, identifier)
    uid = str(user["_id"])
    access = auth_mod.create_access_token(uid, email)
    refresh = auth_mod.create_refresh_token(uid)
    auth_mod.set_auth_cookies(response, access, refresh)
    return {"id": uid, "email": email, "name": user.get("name"),
            "role": user.get("role", "user"), "token": access}


@api_router.post("/auth/logout")
async def logout(response: Response, user: dict = Depends(current_user)):
    auth_mod.clear_auth_cookies(response)
    return {"ok": True}


@api_router.get("/auth/me")
async def me(user: dict = Depends(current_user)):
    return public_user(user)


@api_router.post("/auth/refresh")
async def refresh_token(request: Request, response: Response):
    token = request.cookies.get("refresh_token")
    if not token:
        raise HTTPException(status_code=401, detail="Pas de jeton de rafraîchissement")
    import jwt
    try:
        payload = jwt.decode(token, auth_mod.get_jwt_secret(), algorithms=[auth_mod.JWT_ALGORITHM])
        if payload.get("type") != "refresh":
            raise HTTPException(status_code=401, detail="Type de jeton invalide")
    except jwt.InvalidTokenError:
        raise HTTPException(status_code=401, detail="Jeton invalide")
    from bson import ObjectId
    u = await db.users.find_one({"_id": ObjectId(payload["sub"])})
    if not u:
        raise HTTPException(status_code=401, detail="Utilisateur introuvable")
    access = auth_mod.create_access_token(str(u["_id"]), u["email"])
    response.set_cookie(key="access_token", value=access, httponly=True, secure=True,
                        samesite="none", max_age=auth_mod.ACCESS_MINUTES * 60, path="/")
    return {"token": access}


# ---------------- Documents ----------------
@api_router.get("/documents")
async def list_documents(user: dict = Depends(current_user)):
    docs = await db.documents.find({}, {"_id": 0}).sort("created_at", -1).to_list(1000)
    return docs


@api_router.get("/documents/{doc_id}")
async def get_document(doc_id: str, user: dict = Depends(current_user)):
    doc = await db.documents.find_one({"id": doc_id}, {"_id": 0})
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable")
    chunks = await db.chunks.find({"document_id": doc_id}, {"_id": 0}).sort("chunk_index", 1).to_list(10000)
    doc["chunks"] = chunks
    return doc


@api_router.post("/documents/upload")
async def upload_document(file: UploadFile = File(...), user: dict = Depends(current_user)):
    data = await file.read()
    filename = file.filename or "document"
    ext = filename.rsplit(".", 1)[-1].lower() if "." in filename else ""
    try:
        if ext == "pdf":
            text = extract_pdf_text(data)
        else:
            text = data.decode("utf-8", errors="ignore")
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Impossible de lire le fichier : {e}")
    if not text.strip():
        raise HTTPException(status_code=400, detail="Aucun texte exploitable trouvé dans le document.")
    doc = await ingest_document(db, title=filename, source_type="upload",
                                source_ref=filename, text=text, user_id=user["id"])
    return doc


@api_router.post("/documents/web")
async def ingest_web(payload: WebIngestInput, user: dict = Depends(current_user)):
    url = payload.url.strip()
    if not url.startswith("http"):
        raise HTTPException(status_code=400, detail="URL invalide.")
    try:
        title, text = fetch_url_text(url)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Échec de la récupération : {e}")
    if not text.strip():
        raise HTTPException(status_code=400, detail="Aucun contenu textuel récupéré depuis cette page.")
    doc = await ingest_document(db, title=title, source_type="web",
                                source_ref=url, text=text, user_id=user["id"])
    return doc


@api_router.delete("/documents/{doc_id}")
async def remove_document(doc_id: str, user: dict = Depends(current_user)):
    doc = await db.documents.find_one({"id": doc_id})
    if not doc:
        raise HTTPException(status_code=404, detail="Document introuvable")
    if doc.get("source_type") == "seed" and user.get("role") != "admin":
        raise HTTPException(status_code=403, detail="Les documents officiels de référence ne peuvent pas être supprimés.")
    await delete_document(db, doc_id)
    return {"ok": True}


# ---------------- Conversations ----------------
@api_router.get("/conversations")
async def list_conversations(user: dict = Depends(current_user)):
    convs = await db.conversations.find({"user_id": user["id"]}, {"_id": 0}).sort("updated_at", -1).to_list(1000)
    return convs


@api_router.get("/conversations/{conv_id}")
async def get_conversation(conv_id: str, user: dict = Depends(current_user)):
    conv = await db.conversations.find_one({"id": conv_id, "user_id": user["id"]}, {"_id": 0})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable")
    msgs = await db.messages.find({"conversation_id": conv_id}, {"_id": 0}).sort("created_at", 1).to_list(10000)
    conv["messages"] = msgs
    return conv


@api_router.delete("/conversations/{conv_id}")
async def delete_conversation(conv_id: str, user: dict = Depends(current_user)):
    conv = await db.conversations.find_one({"id": conv_id, "user_id": user["id"]})
    if not conv:
        raise HTTPException(status_code=404, detail="Conversation introuvable")
    await db.messages.delete_many({"conversation_id": conv_id})
    await db.conversations.delete_one({"id": conv_id})
    return {"ok": True}


@api_router.post("/chat/stream")
async def chat_stream(payload: ChatInput, user: dict = Depends(current_user)):
    question = payload.message.strip()
    if not question:
        raise HTTPException(status_code=400, detail="Message vide.")
    now = datetime.now(timezone.utc).isoformat()

    conv_id = payload.conversation_id
    if conv_id:
        conv = await db.conversations.find_one({"id": conv_id, "user_id": user["id"]})
        if not conv:
            raise HTTPException(status_code=404, detail="Conversation introuvable")
    else:
        conv_id = str(uuid.uuid4())
        title = (question[:60] + "…") if len(question) > 60 else question
        await db.conversations.insert_one({
            "id": conv_id, "user_id": user["id"], "title": title,
            "created_at": now, "updated_at": now,
        })

    # store user message
    await db.messages.insert_one({
        "id": str(uuid.uuid4()), "conversation_id": conv_id, "role": "user",
        "content": question, "sources": [], "created_at": now,
    })

    # retrieve
    results = await rag_index.search(question, k=5)
    sources = [{
        "n": i + 1,
        "document_id": r["document_id"],
        "doc_title": r["doc_title"],
        "source_type": r["source_type"],
        "source_ref": r["source_ref"],
        "official_ref": r.get("official_ref"),
        "snippet": r["text"][:320],
        "score": round(r["score"], 3),
    } for i, r in enumerate(results)]

    history = await db.messages.find({"conversation_id": conv_id}, {"_id": 0}).sort("created_at", 1).to_list(50)

    async def event_generator():
        yield f"data: {json.dumps({'type': 'meta', 'conversation_id': conv_id, 'sources': sources})}\n\n"
        full = ""
        try:
            async for delta in stream_answer(question, results, history):
                full += delta
                yield f"data: {json.dumps({'type': 'delta', 'content': delta})}\n\n"
        except Exception as e:
            logger.error(f"LLM error: {e}")
            yield f"data: {json.dumps({'type': 'error', 'message': 'Erreur lors de la génération de la réponse.'})}\n\n"
        finished = datetime.now(timezone.utc).isoformat()
        await db.messages.insert_one({
            "id": str(uuid.uuid4()), "conversation_id": conv_id, "role": "assistant",
            "content": full, "sources": sources, "created_at": finished,
        })
        await db.conversations.update_one({"id": conv_id}, {"$set": {"updated_at": finished}})
        yield f"data: {json.dumps({'type': 'done'})}\n\n"

    return StreamingResponse(event_generator(), media_type="text/event-stream",
                             headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no",
                                      "Connection": "keep-alive"})


@api_router.get("/")
async def root():
    return {"message": "WorkLaw AI API"}


app.include_router(api_router)

app.add_middleware(
    CORSMiddleware,
    allow_origins=os.environ.get("CORS_ORIGINS", "*").split(","),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
async def startup():
    await db.users.create_index("email", unique=True)
    await db.login_attempts.create_index("identifier")
    await db.conversations.create_index("user_id")
    await db.messages.create_index("conversation_id")
    await db.chunks.create_index("document_id")
    await auth_mod.seed_admin(db)
    # seed official reference documents once
    for sd in SEED_DOCUMENTS:
        exists = await db.documents.find_one({"title": sd["title"], "source_type": "seed"})
        if not exists:
            await ingest_document(db, title=sd["title"], source_type="seed",
                                  source_ref=sd["source_ref"], text=sd["text"],
                                  user_id="system", official_ref=sd["official_ref"])
    await rag_index.sync(db)
    count = await rag_index.count()
    logger.info(f"WorkLaw AI ready. Vectors in ChromaDB: {count}")


@app.on_event("shutdown")
async def shutdown():
    client.close()
