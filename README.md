# 🎯 PhishGuard AI — Plateforme de formation anti-phishing par IA générative

> Un agent autonome qui génère, envoie et **mesure** des campagnes de phishing
> *simulées* à but pédagogique — pour entraîner les collaborateurs à reconnaître
> les vraies attaques. Architecture **RAG agentique** (LLM + ChromaDB),
> tracking temps réel et **garde-fous éthiques intégrés**.
>
> ### 📺 Vidéo de présentation du projet

[![Regarder la vidéo](https://img.youtube.com/vi/EUIKB1t7308/maxresdefault.jpg)](https://www.youtube.com/watch?v=EUIKB1t7308)

*Cliquez sur l'image pour lancer la vidéo explicative sur YouTube.*

![CI](https://github.com/USERNAME/phishguard-ai/actions/workflows/ci.yml/badge.svg)
![Python](https://img.shields.io/badge/python-3.10%2B-blue)
![License](https://img.shields.io/badge/license-MIT-green)

<!-- 👉 Remplace USERNAME par ton pseudo GitHub une fois le repo créé. -->
<!-- 👉 Ajoute ici un GIF ou une capture du dashboard — c'est ce que le recruteur regarde en premier :
     ![Démo](docs/demo.gif) -->

---

## ⚠️ Cadre éthique (à lire en premier)

Ce projet est un outil **défensif et pédagogique**. Il ne sert qu'à la
sensibilisation interne, sous supervision. Les garde-fous sont codés *et testés* :

- **Disclaimer obligatoire** dans chaque email (vérifié automatiquement).
- **Liens restreints** à un domaine fictif (`training.local`) — jamais de site réel.
- **Aucune collecte d'identifiants** : les demandes de mot de passe / carte bancaire
  sont détectées et bloquées.
- **Mode *dry-run* par défaut** : aucun email réel n'est envoyé tant qu'il n'est pas
  explicitement désactivé.

Ces garanties sont couvertes par la suite de tests (`tests/test_security_validator.py`).

---

## ✨ Fonctionnalités

| | |
|---|---|
| 🤖 **Agent autonome** | Cycle *Plan → Execute → Log* ; transforme un objectif en langage naturel en plan d'étapes (raisonnement + appels d'outils). |
| 🧠 **RAG** | ChromaDB + Sentence-Transformers ancrent les générations du LLM (Gemini) sur une base de bonnes pratiques, pour limiter les hallucinations. |
| 🔌 **Orchestration d'outils** | Registre d'outils façon *tool calling* (génération, RAG, envoi, tracking). |
| 📊 **Tracking temps réel** | Pixel d'ouverture, liens tracés, signalement — agrégés dans un dashboard Plotly. |
| 🏷️ **Score de vigilance** | Chaque destinataire est noté *Excellent → À former* selon sa réaction. |
| 🖥️ **Interface Streamlit** | 3 modes : Manuel, Agent, Autopilote. |

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────┐
│              Interface Streamlit                 │
│   (Accueil · Campagne · Dashboard · Config)      │
└────────┬───────────────┬───────────────┬────────┘
         │               │               │
    ┌────▼────┐   ┌──────▼──────┐  ┌─────▼──────┐
    │  Agent  │   │ Email Sender│  │  Tracking  │
    │ Plan +  │   │ (SMTP/API)  │  │   Server   │
    │ Execute │   │ + validation│  │ (port 8502)│
    └────┬────┘   └─────────────┘  └────────────┘
         │
   ┌─────▼─────┐      ┌───────────┐
   │  Gemini   │◄─────│  ChromaDB │
   │   (LLM)   │ RAG  │  (vecteurs)│
   └───────────┘      └───────────┘
```

## 🧰 Stack technique

**Python 3.10+** · **Streamlit** · **Google Gemini** · **ChromaDB** ·
**Sentence-Transformers** · **Plotly** · **Docker** · **GitHub Actions (CI)**

## 🚀 Démarrage rapide

### Option A — local
```bash
git clone https://github.com/USERNAME/phishguard-ai.git
cd phishguard-ai
pip install -r requirements.txt

cp .env.example .env          # puis renseigne GEMINI_API_KEY
streamlit run streamlit_app.py
```

### Option B — Docker
```bash
docker build -t phishguard .
docker run -e GEMINI_API_KEY=$GEMINI_API_KEY -p 8501:8501 phishguard
```

L'application est ensuite accessible sur http://localhost:8501.

## ✅ Tests & qualité

Le dépôt est couvert par une **CI GitHub Actions** (matrice Python 3.10 → 3.12)
qui compile tous les modules et exécute la suite de tests à chaque push.

```bash
pytest -v
```

Les tests valident notamment les garde-fous de sécurité des emails et la
cohérence de la configuration (pondérations des *red flags*, seuils de détection).

## 📁 Structure

| Fichier | Rôle |
|---|---|
| `streamlit_app.py` | Interface (pages, formulaires, dashboard). |
| `agent.py` | Agent autonome : `ToolRegistry`, `PhishingAgent`, cycle plan/exécution. |
| `email_sender.py` | Envoi SMTP + `EmailSecurityValidator` (garde-fous). |
| `tracking_server.py` | Serveur HTTP de tracking (ouvertures, clics, signalements). |
| `config.py` | Constantes : thèmes, scoring, seuils, profils. |
| `tests/` | Tests unitaires (sécurité + intégrité config). |
| `Dockerfile` / `.github/workflows/ci.yml` | Conteneurisation + intégration continue. |

## 🗺️ Pistes d'amélioration

- Durcir la détection du disclaimer (mot isolé plutôt que sous-chaîne).
- Suivi d'expériences (MLflow) pour comparer les variantes de prompts.
- Déploiement continu (build + push de l'image Docker via la CI).

---

*Projet académique réalisé dans le cadre d'un cursus en IA générative.
Usage strictement pédagogique et défensif.*
