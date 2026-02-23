# Inkdown

**The elegant way to read Markdown.**

Upload any `.md` file and get a beautifully rendered, reader-friendly view — instantly.
No bloat. No noise. Just clean typography.

---

## Features

- **Instant rendering** — Drag & drop any `.md` file; rendered in milliseconds
- **Syntax highlighting** — Pygments-powered, 50+ languages
- **Auto Table of Contents** — Generated from headings, tracks scroll position
- **Share & Export** — Export to PDF, copy as plain text or HTML
- **Dark / light mode** — Persisted via `localStorage`
- **Session auth** — Sign-up / login required to upload and view documents
- **Dual-database** — SQLite (default) or MongoDB via `DB_TYPE` env var
- **TTL cleanup** — Documents auto-expire after 24 hours (configurable)

## Stack

| Layer | Technology |
|-------|-----------|
| Backend | Python 3.12 · Flask 3 · Application Factory + Blueprints |
| Markdown | Mistune 3 (escape=True) + Pygments + nh3 sanitiser |
| Database | SQLite (WAL mode) · MongoDB (optional) |
| Auth | Session-based · werkzeug password hashing |
| Rate limiting | flask-limiter |
| Frontend | Vanilla CSS · Vanilla JS · Lucide icons |

## Quick Start

```bash
# 1. Clone & enter
git clone https://github.com/Venkateshvenki404224/inkdown.git
cd inkdown

# 2. Create virtual environment
python -m venv venv && source venv/bin/activate

# 3. Install dependencies
pip install -r requirements-dev.txt

# 4. Configure environment
cp .env.example .env
# Edit .env — set SECRET_KEY at minimum

# 5. Run dev server
flask run
# → http://127.0.0.1:5000
```

## Environment Variables

See [`.env.example`](.env.example) for all options. Key variables:

| Variable | Default | Description |
|----------|---------|-------------|
| `SECRET_KEY` | *(required)* | Flask session secret |
| `DB_TYPE` | `sqlite` | `sqlite` or `mongodb` |
| `SQLITE_PATH` | `./inkdown.db` | Path to SQLite database |
| `MONGO_URI` | — | MongoDB connection URI |
| `MAX_UPLOAD_MB` | `5` | Maximum upload size |
| `DOCUMENT_TTL_HOURS` | `24` | Document expiry time |
| `GITHUB_REPO_URL` | — | Shown on the About page |

## Running Tests

```bash
python -m pytest tests/ -v
```

All 79 tests cover security, markdown processing, routes, and database layers.

## Project Structure

```
inkdown/
├── app.py                  # Application factory
├── config.py               # Config classes (dev / prod / testing)
├── blueprints/
│   ├── pages/              # Landing, About, Terms, Privacy
│   ├── viewer/             # Upload, render, view documents
│   └── auth/               # Login, signup, logout
├── core/
│   ├── auth.py             # login_required decorator
│   ├── markdown_processor.py
│   └── security.py         # File validation + HTML sanitisation
├── database/
│   ├── base.py             # DocumentStore ABC
│   ├── sqlite_db.py
│   └── mongo_db.py
├── static/
│   ├── css/                # 4-layer CSS system
│   ├── js/                 # Per-page JS modules
│   └── examples/           # Bundled example .md files
└── templates/
    ├── base.html
    ├── pages/
    ├── viewer/
    └── auth/
```

## License

MIT — see [LICENSE](LICENSE) for details.
