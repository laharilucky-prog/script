# SCENEWISE – AI Script Continuity Analyzer

> *Every scene matters. Every detail connects.*

**SCENEWISE** is an AI-powered television and streaming script continuity analyzer built with **Streamlit**, **LlamaIndex**, **Qdrant**, **Hugging Face Embeddings (`BAAI/bge-small-en-v1.5`)**, **Google Gemini 2.5 Flash**, **Pydantic**, and **SQLite**.

It ingests multiple episodes of a series (`JSON`, `TXT`, `PDF`, `DOCX`), extracts structured scenes/characters/objects/timelines, indexes them into a persistent project-isolated vector database, and detects narrative contradictions with grounded scene citations.

---

## Key Features

- **12+ Connected Pages**: Landing Page, Dashboard, Upload Scripts, My Projects, Script Library, AI Consistency Analysis, Ask AI (RAG Chat), Contradiction Reports, Timeline Analysis, Character Tracker (with Plotly/NetworkX relationship graph), Object Tracker, About the Project, and Settings.
- **Strict Project Isolation**: SQLite queries and Qdrant payload filters enforce `project_id` boundaries so scripts from one series never leak into another.
- **Deduplication**: SHA-256 episode hashes and deterministic UUID5 Qdrant point IDs prevent duplicate indexing when scripts are re-uploaded.
- **Hybrid Multi-Episode Retrieval**: Combines semantic Qdrant similarity search with exact entity matching across *all* episodes of the active project.
- **Grounded AI Output**: Pydantic-validated Gemini 2.5 Flash responses distinguish:
  - **Confirmed Contradiction**
  - **Possible Inconsistency**
  - **Insufficient Evidence**
- **Honest Demo Mode**: If `GEMINI_API_KEY` is not set, SceneWise clearly labels its local rule-based preview and seeded sample series (*The Glass Meridian*) rather than pretending live AI analysis ran.
- **Multi-Format Exports**: Download reports in **JSON**, **CSV**, **Markdown**, and **Printable HTML**.

---

## Design System

| Role | Colour | Hex |
| --- | --- | --- |
| Primary Accent | Teal | `#6BB1AD` |
| Secondary | Muted Blue-Grey | `#A7BCBD` |
| Canvas Background | Warm Cream | `#EDECDB` |
| Medium Severity / Soft Accent | Soft Pink | `#E5A9A9` |
| High Severity / Alerts | Coral Pink | `#E6748E` |
| Low Severity / Info | Periwinkle Blue | `#A7B7E5` |
| AI Features / Analytics | Lavender | `#C9B4E6` |

Typography: **Playfair Display**, **Cormorant Garamond**, and **DM Sans**.

---

## Project Structure

```
.
├── app.py                           # Main Streamlit entrypoint & router
├── requirements.txt
├── .env.example
├── .streamlit/config.toml
├── assets/                          # Pastel cinematic editorial visuals
├── backend/
│   ├── config.py                    # Secure env loading & secret masking
│   ├── models.py                    # Pydantic v2 domain & AI schemas
│   ├── database.py                  # SQLite persistence & entity aggregation
│   ├── data_processor.py            # JSON/TXT/PDF/DOCX parsing & chunking
│   ├── embeddings.py                # BAAI/bge-small-en-v1.5 (FastEmbed/HF)
│   ├── vector_store.py              # Persistent Qdrant manager
│   ├── retrieval.py                 # Hybrid multi-episode RAG retriever
│   ├── contradiction_detector.py    # Gemini 2.5 Flash + Pydantic validation
│   ├── report_generator.py          # JSON / CSV / Markdown / HTML exports
│   ├── rag_service.py               # Orchestrator & Ask AI chat
│   └── sample_data.py               # Clearly labelled Demo Sample series
├── frontend/
│   ├── styles.py                    # Custom pastel editorial CSS
│   ├── components.py                # Reusable cards, badges, Plotly charts
│   └── pages/                       # All 13 application pages
└── data/
    └── sample_scripts/              # Downloadable JSON & TXT test scripts
```

---

## Installation & Setup

### 1. Create a Virtual Environment (Recommended)

```bash
python -m venv .venv
# Windows (PowerShell)
.venv\Scripts\Activate.ps1
# macOS / Linux
source .venv/bin/activate
```

### 2. Install Dependencies

```bash
pip install -r requirements.txt
```

### 3. Configure Environment Variables

Copy `.env.example` to `.env` and add your Gemini API key:

```bash
copy .env.example .env
```

```env
GEMINI_API_KEY=your_google_gemini_api_key_here
GEMINI_MODEL=gemini-2.5-flash
QDRANT_PATH=./data/qdrant_db
EMBEDDING_MODEL=BAAI/bge-small-en-v1.5
```

> You can also enter a session-only `GEMINI_API_KEY` inside the **Settings** page without editing `.env`.

### 4. Run SceneWise

```bash
streamlit run app.py
```

Open the URL printed in your terminal (typically `http://localhost:8501`).

---

## Security Notes

- API keys are loaded via environment variables or ephemeral session memory and never exposed in frontend code.
- Upload file extensions and maximum file sizes (`MAX_UPLOAD_MB`) are validated before parsing.
- Local workspace scripts stay in `data/scenewise.db` and `data/qdrant_db` (add `.env` and `data/` to `.gitignore` before pushing to a public repo).
