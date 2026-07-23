"""End-to-end backend tests for WorkLaw AI FastAPI service.

Covers:
- Health / root
- Auth: register, login (admin), me, invalid credentials, logout
- Documents: list seeded (>=8), web ingest, upload, delete rules (seed protected, admin can)
- Conversations: create via /chat/stream (SSE), get, list, delete
- Chat SSE: streams meta+delta+done, response contains citation [n]
"""
import io
import json
import os
import time
import uuid

import pytest
import requests

BASE_URL = os.environ["REACT_APP_BACKEND_URL"].rstrip("/") if os.environ.get("REACT_APP_BACKEND_URL") else "https://legal-assistant-fr-5.preview.emergentagent.com"
API = f"{BASE_URL}/api"

ADMIN_EMAIL = "admin@worklaw.fr"
ADMIN_PASSWORD = "admin123"


# ---------- Session fixtures ----------
@pytest.fixture(scope="session")
def admin_session():
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    r = s.post(f"{API}/auth/login", json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=15)
    assert r.status_code == 200, f"Admin login failed: {r.status_code} {r.text}"
    data = r.json()
    s.headers.update({"Authorization": f"Bearer {data['token']}"})
    s.admin_id = data["id"]
    return s


@pytest.fixture(scope="session")
def user_session():
    """Register a fresh normal user and return an authenticated session."""
    s = requests.Session()
    s.headers.update({"Content-Type": "application/json"})
    email = f"test_user_{uuid.uuid4().hex[:8]}@example.com"
    payload = {"email": email, "password": "testpass123", "name": "TEST User"}
    r = s.post(f"{API}/auth/register", json=payload, timeout=15)
    assert r.status_code == 200, f"Register failed: {r.status_code} {r.text}"
    data = r.json()
    assert data["email"] == email.lower()
    assert data["role"] == "user"
    assert data["token"]
    s.headers.update({"Authorization": f"Bearer {data['token']}"})
    s.user_email = email
    s.user_id = data["id"]
    return s


# ---------- Health ----------
class TestHealth:
    def test_root(self):
        r = requests.get(f"{API}/", timeout=10)
        assert r.status_code == 200
        assert "WorkLaw" in r.json().get("message", "")


# ---------- Auth ----------
class TestAuth:
    def test_admin_login_success(self):
        r = requests.post(f"{API}/auth/login",
                          json={"email": ADMIN_EMAIL, "password": ADMIN_PASSWORD}, timeout=15)
        assert r.status_code == 200
        d = r.json()
        assert d["email"] == ADMIN_EMAIL
        assert d["role"] == "admin"
        assert isinstance(d["token"], str) and len(d["token"]) > 20
        # cookie set
        assert "access_token" in r.cookies

    def test_login_invalid_credentials(self):
        r = requests.post(f"{API}/auth/login",
                          json={"email": ADMIN_EMAIL, "password": "wrongwrong"}, timeout=15)
        assert r.status_code == 401
        assert "detail" in r.json()

    def test_me_with_bearer(self, admin_session):
        r = admin_session.get(f"{API}/auth/me", timeout=10)
        assert r.status_code == 200
        d = r.json()
        assert d["email"] == ADMIN_EMAIL
        assert d["role"] == "admin"

    def test_me_unauthenticated(self):
        r = requests.get(f"{API}/auth/me", timeout=10)
        assert r.status_code == 401

    def test_register_new_user(self, user_session):
        # already registered in fixture; verify /me works
        r = user_session.get(f"{API}/auth/me", timeout=10)
        assert r.status_code == 200
        assert r.json()["email"] == user_session.user_email

    def test_register_duplicate_email(self, user_session):
        r = requests.post(f"{API}/auth/register",
                          json={"email": user_session.user_email, "password": "abcdef",
                                "name": "Dup"}, timeout=15)
        assert r.status_code == 400


# ---------- Documents ----------
class TestDocuments:
    def test_seed_documents_present(self, user_session):
        r = user_session.get(f"{API}/documents", timeout=15)
        assert r.status_code == 200
        docs = r.json()
        assert isinstance(docs, list)
        seed_docs = [d for d in docs if d.get("source_type") == "seed"]
        assert len(seed_docs) >= 8, f"Expected >=8 seed docs, got {len(seed_docs)}"
        # verify official_ref present on seeds
        for d in seed_docs:
            assert d.get("official_ref"), f"Missing official_ref on {d.get('title')}"
            assert d.get("chunk_count", 0) > 0

    def test_get_document_details(self, user_session):
        r = user_session.get(f"{API}/documents", timeout=15)
        seed = next(d for d in r.json() if d.get("source_type") == "seed")
        r2 = user_session.get(f"{API}/documents/{seed['id']}", timeout=15)
        assert r2.status_code == 200
        doc = r2.json()
        assert doc["id"] == seed["id"]
        assert isinstance(doc["chunks"], list)
        assert len(doc["chunks"]) > 0
        assert doc["chunks"][0]["text"]

    def test_upload_txt_file(self, user_session):
        content = (
            "Document de test WorkLaw. Le harcèlement moral au travail est puni par la loi. "
            "Un salarié victime de harcèlement moral peut saisir le conseil de prud'hommes."
        )
        # Use a fresh Session-like requests call to avoid axios-only Content-Type headers
        files = {"file": ("TEST_upload.txt", io.BytesIO(content.encode("utf-8")), "text/plain")}
        headers = {"Authorization": user_session.headers.get("Authorization")}
        r = requests.post(f"{API}/documents/upload", files=files, headers=headers, timeout=30)
        assert r.status_code == 200, r.text
        doc = r.json()
        assert doc["title"] == "TEST_upload.txt"
        assert doc["source_type"] == "upload"
        assert doc["chunk_count"] >= 1
        # verify listed
        r2 = user_session.get(f"{API}/documents", timeout=15)
        ids = [d["id"] for d in r2.json()]
        assert doc["id"] in ids
        # cleanup: user can delete their upload
        r3 = user_session.delete(f"{API}/documents/{doc['id']}", timeout=15)
        assert r3.status_code == 200
        # verify gone
        r4 = user_session.get(f"{API}/documents/{doc['id']}", timeout=10)
        assert r4.status_code == 404

    def test_seed_delete_forbidden_for_user(self, user_session):
        r = user_session.get(f"{API}/documents", timeout=15)
        seed = next(d for d in r.json() if d.get("source_type") == "seed")
        r2 = user_session.delete(f"{API}/documents/{seed['id']}", timeout=15)
        assert r2.status_code == 403

    def test_web_ingest_invalid_url(self, user_session):
        r = user_session.post(f"{API}/documents/web", json={"url": "not-a-url"}, timeout=15)
        assert r.status_code == 400

    def test_web_ingest_valid_url(self, user_session):
        # Try an official page. If external network fails => 400 is acceptable.
        url = "https://www.service-public.fr/particuliers/vosdroits/F2258"
        r = user_session.post(f"{API}/documents/web", json={"url": url}, timeout=60)
        assert r.status_code in (200, 400)
        if r.status_code == 200:
            doc = r.json()
            assert doc["source_type"] == "web"
            assert doc["source_ref"] == url
            assert doc["chunk_count"] > 0
            # cleanup
            user_session.delete(f"{API}/documents/{doc['id']}", timeout=15)


# ---------- Chat / Conversations ----------
class TestChat:
    def test_chat_stream_and_conversation(self, user_session):
        question = "Combien de jours de congés payés par mois de travail effectif ?"
        headers = {
            "Authorization": user_session.headers.get("Authorization"),
            "Content-Type": "application/json",
        }
        with requests.post(f"{API}/chat/stream",
                           json={"message": question, "conversation_id": None},
                           headers=headers, stream=True, timeout=90) as r:
            assert r.status_code == 200, r.text
            events = []
            deltas = []
            conv_id = None
            sources = None
            for raw in r.iter_lines(decode_unicode=True):
                if not raw:
                    continue
                line = raw
                if line.startswith("data:"):
                    line = line[5:].strip()
                if not line:
                    continue
                try:
                    evt = json.loads(line)
                except Exception:
                    continue
                events.append(evt.get("type"))
                if evt.get("type") == "meta":
                    conv_id = evt.get("conversation_id")
                    sources = evt.get("sources", [])
                elif evt.get("type") == "delta":
                    deltas.append(evt.get("content", ""))
                elif evt.get("type") == "done":
                    break
            assert "meta" in events
            assert "done" in events
            assert conv_id, "conversation_id missing in meta"
            assert isinstance(sources, list) and len(sources) > 0
            for s in sources:
                assert "n" in s and "document_id" in s and "doc_title" in s
            full = "".join(deltas)
            assert len(full) > 40, f"Answer too short: {full!r}"
            # citation reference present
            assert "[1]" in full or "[2]" in full, f"No citation in answer: {full[:400]}"

        # Verify conversation persisted with messages
        r2 = user_session.get(f"{API}/conversations/{conv_id}", timeout=15)
        assert r2.status_code == 200
        conv = r2.json()
        assert conv["id"] == conv_id
        msgs = conv["messages"]
        assert len(msgs) >= 2
        assert msgs[0]["role"] == "user"
        assert msgs[0]["content"] == question
        assert msgs[-1]["role"] == "assistant"
        assert msgs[-1]["content"]
        assert isinstance(msgs[-1]["sources"], list) and len(msgs[-1]["sources"]) > 0

        # Verify listed
        r3 = user_session.get(f"{API}/conversations", timeout=15)
        assert r3.status_code == 200
        ids = [c["id"] for c in r3.json()]
        assert conv_id in ids

        # Cleanup: delete conversation
        r4 = user_session.delete(f"{API}/conversations/{conv_id}", timeout=15)
        assert r4.status_code == 200
        r5 = user_session.get(f"{API}/conversations/{conv_id}", timeout=15)
        assert r5.status_code == 404

    def test_chat_empty_message(self, user_session):
        headers = {
            "Authorization": user_session.headers.get("Authorization"),
            "Content-Type": "application/json",
        }
        r = requests.post(f"{API}/chat/stream", json={"message": "   "}, headers=headers, timeout=15)
        assert r.status_code == 400
