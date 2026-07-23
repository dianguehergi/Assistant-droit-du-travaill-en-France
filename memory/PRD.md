# PRD — WorkLaw AI

## Problème (énoncé original)
Application munie d'un assistant conversationnel RAG pour l'accès à l'information en droit du travail français. Répondre à des questions courantes en s'appuyant EXCLUSIVEMENT sur des documents juridiques officiels, en indiquant précisément les sources. Faciliter la recherche dans des documents longs/complexes (ne remplace pas un avocat). Accès aux sites officiels du gouvernement. Livrable : zip du repository GitHub.

## Personas
- Salarié / particulier cherchant à comprendre ses droits.
- RH / manager voulant une réponse sourcée rapide.
- Étudiant / curieux en droit du travail.

## Choix utilisateur
- LLM : Claude Sonnet 4.6 (clé universelle Emergent).
- Sources : upload de fichiers + récupération web (sites gouvernementaux).
- Auth : email/mot de passe (JWT).
- Fonctionnalités : chat + citations sources + historique + consultation documents.
- Design : professionnel, sobre, institutionnel (navy/rouge, serif Cormorant + IBM Plex).

## Architecture
- Frontend React 19 + Tailwind + shadcn/ui. Backend FastAPI + MongoDB (Motor).
- RAG SÉMANTIQUE : **ChromaDB** (base vectorielle locale persistante) + embeddings **sentence-transformers multilingue** (`paraphrase-multilingual-MiniLM-L12-v2`, 384 dim, CPU) pour la récupération ; Claude Sonnet 4.6 via emergentintegrations pour la génération streaming (SSE).
- Recherche par similarité cosinus + diversification (max 2 extraits/document). MongoDB = source de vérité ; Chroma resynchronisé au démarrage.
- Extraction : pypdf (PDF), BeautifulSoup (web). Auth JWT (cookies httpOnly + Bearer).

## Implémenté (2026-07-23)
- Auth complète (register/login/logout/me/refresh, brute-force, admin seed).
- Ingestion documents : upload (PDF/TXT/MD) + scraping web officiel + suppression (seed protégés).
- 8 documents officiels de référence pré-chargés au démarrage.
- Chat RAG streaming avec citations [n] cliquables + panneau Sources + visionneuse document.
- Historique des conversations par utilisateur (liste, rechargement, suppression).
- UI institutionnelle FR, responsive, data-testid complets.
- Tests : backend 15/15 pytest, frontend E2E 100% (testing agent iteration_1).
- Archive livrée : /app/worklaw-ai.zip.

## Backlog (prochaines étapes)
- P1 : Récupération multi-pages / crawl automatique de sections entières de Légifrance.
- P1 : Embeddings sémantiques (hybride BM25 + vecteurs) pour améliorer le rappel.
- P2 : Export PDF d'une conversation avec sources.
- P2 : Filtrage par thème / recherche plein-texte dans la base documentaire.
- P2 : Mode sombre optionnel ; gestion des rôles (admin gère la base officielle).
- P2 : Persistance de l'index (au lieu de reconstruction mémoire) pour gros corpus.
