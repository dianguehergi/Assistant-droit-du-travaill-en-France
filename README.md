# WorkLaw AI ⚖️

**Assistant conversationnel RAG pour l'accès à l'information en droit du travail français.**

WorkLaw AI répond à des questions courantes de droit du travail en s'appuyant **exclusivement sur des documents juridiques officiels** (Code du travail, service-public.fr, sites gouvernementaux) et **cite précisément ses sources**. L'objectif n'est pas de remplacer un avocat ou un juriste, mais de faciliter la recherche d'informations dans des textes parfois longs et complexes.

> ⚠️ Outil d'information — ne constitue pas un conseil juridique professionnel.

---

## ✨ Fonctionnalités

- **Assistant conversationnel RAG** : réponses en streaming fondées uniquement sur la base documentaire, avec citations cliquables `[n]`.
- **Sources précises** : chaque réponse affiche les documents utilisés + les références d'articles du Code du travail.
- **Base documentaire** :
  - **Import de fichiers** (PDF, TXT, MD) — parsing et indexation automatiques.
  - **Récupération web** depuis les sites officiels (legifrance.gouv.fr, service-public.fr, travail-emploi.gouv.fr).
  - **8 documents officiels** pré-chargés au démarrage (congés payés, période d'essai, préavis, durée du travail, SMIC, rupture conventionnelle, licenciement, CDD).
- **Historique des conversations** par utilisateur.
- **Consultation des documents** dans une visionneuse dédiée.
- **Authentification** email / mot de passe (JWT).

---

## 🏗️ Architecture

| Couche | Technologie |
|--------|-------------|
| Frontend | React 19, React Router, Tailwind CSS, shadcn/ui, lucide-react |
| Backend | FastAPI (Python), Motor (MongoDB async) |
| Base de données | MongoDB |
| RAG — Récupération | **ChromaDB** (base vectorielle locale, persistante) + embeddings sémantiques |
| RAG — Embeddings | `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (local, multilingue, 384 dim) |
| RAG — Génération | Claude Sonnet 4.6 via `emergentintegrations` (streaming SSE) |
| Extraction | pypdf (PDF), BeautifulSoup (web) |
| Auth | JWT (PyJWT) + bcrypt, cookies httpOnly + Bearer |

### Pipeline RAG (recherche sémantique vectorielle)
1. Le document (upload ou web) est nettoyé, découpé en *chunks* (~1100 car., chevauchement 180) et stocké dans MongoDB.
2. Chaque *chunk* est transformé en **vecteur d'embedding** (modèle multilingue local) et indexé dans **ChromaDB** (persistance disque, distance cosinus).
3. À chaque question, la requête est encodée en vecteur ; ChromaDB retourne les *chunks* les plus proches sémantiquement (similarité cosinus), avec diversification (max 2 extraits par document).
4. Ils sont fournis à **Claude Sonnet 4.6** avec une consigne stricte : répondre uniquement à partir des sources et les citer `[n]`.
5. La réponse est diffusée en streaming (Server-Sent Events).

> MongoDB reste la source de vérité ; ChromaDB est resynchronisé depuis MongoDB au démarrage (ajout des vecteurs manquants, suppression des orphelins).

---

## 🚀 Démarrage local

### Prérequis
- Python 3.11+, Node.js 18+, Yarn, MongoDB

### Backend
```bash
cd backend
pip install -r requirements.txt
# Renseigner backend/.env (voir ci-dessous)
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

### Frontend
```bash
cd frontend
yarn install
yarn start
```

### Variables d'environnement

`backend/.env`
```
MONGO_URL="mongodb://localhost:27017"
DB_NAME="worklaw"
CORS_ORIGINS="http://localhost:3000"
FRONTEND_URL="http://localhost:3000"
EMERGENT_LLM_KEY="votre-cle"
JWT_SECRET="<hex-64-caracteres>"
ADMIN_EMAIL="admin@worklaw.fr"
ADMIN_PASSWORD="admin123"
```

`frontend/.env`
```
REACT_APP_BACKEND_URL=http://localhost:8001
```

### Compte administrateur par défaut
- **Email** : `admin@worklaw.fr`
- **Mot de passe** : `admin123`

---

## 📡 Principales routes API

| Méthode | Route | Description |
|--------|-------|-------------|
| POST | `/api/auth/register` | Créer un compte |
| POST | `/api/auth/login` | Connexion |
| GET | `/api/auth/me` | Profil courant |
| POST | `/api/chat/stream` | Chat RAG (SSE : `meta` → `delta` → `done`) |
| GET | `/api/conversations` | Historique |
| GET | `/api/documents` | Base documentaire |
| POST | `/api/documents/upload` | Importer un fichier |
| POST | `/api/documents/web` | Récupérer une page officielle |

---

## 📄 Licence
Projet fourni à titre éducatif et informatif.
