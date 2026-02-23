# Inkdown

> A professional Markdown viewer built with Flask, mistune, and Pygments.

Inkdown renders your `.md` files into clean, shareable documents with syntax highlighting, a table of contents, and a 24-hour expiry link.

## Features

- **Two-layer XSS protection** — `mistune(escape=True)` + `nh3` allowlist sanitisation
- **Syntax highlighting** — Pygments server-side, 500+ languages, no client JS needed
- **Auto table of contents** — extracted from headings, deep-links included
- **Dual database support** — SQLite (zero config) or MongoDB (production scale)
- **24-hour TTL** — documents auto-expire, APScheduler cleans up SQLite hourly
- **Dual-response API** — same routes return JSON for `Accept: application/json` clients

## Quick Start

```bash
# Clone & install
git clone https://github.com/example/inkdown
cd inkdown
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# edit .env with your SECRET_KEY

# Run
flask run
```

Navigate to `http://localhost:5000` and upload any `.md` file.

## Project Structure

```
inkdown/
├── app.py                 ← create_app() factory
├── config.py              ← BaseConfig, DevelopmentConfig, …
├── extensions.py          ← flask-limiter, APScheduler
├── tasks.py               ← background cleanup job
├── blueprints/
│   ├── pages/             ← landing, health check
│   ├── viewer/            ← upload, render, view
│   └── auth/              ← login/signup stubs
├── core/
│   ├── exceptions.py      ← error hierarchy + handlers
│   ├── security.py        ← validate_upload, sanitize_html
│   └── markdown_processor.py
└── database/
    ├── base.py            ← DocumentStore ABC
    ├── sqlite_db.py
    └── mongo_db.py
```

## Security Model

| Threat | Mitigation |
|--------|------------|
| Oversized file DoS | `MAX_CONTENT_LENGTH` → 413 before route runs |
| Non-markdown upload | Extension check + `secure_filename()` |
| Path traversal | `werkzeug.utils.secure_filename()` |
| XSS via raw HTML | `mistune(escape=True)` escapes `<`/`>` |
| XSS via Markdown output | `nh3.clean()` strips all event attrs |
| `javascript:` links | nh3 strips from href automatically |
| ID enumeration | UUID v4 primary keys |
| Rate abuse | flask-limiter: 10/min per IP on `/upload` |

## Configuration

Copy `.env.example` to `.env` and edit:

```ini
FLASK_ENV=development
SECRET_KEY=your-secret-key-here
DB_TYPE=sqlite                  # or "mongodb"
SQLITE_PATH=./inkdown.db
DOCUMENT_TTL_HOURS=24
MAX_UPLOAD_MB=5
```

## API Usage

Inkdown supports JSON responses via the `Accept: application/json` header:

```bash
# Upload a file
curl -X POST http://localhost:5000/upload \
     -H "Accept: application/json" \
     -F "file=@README.md"

# Response:
# { "id": "...", "url": "...", "word_count": 423, "read_time_minutes": 2 }

# Retrieve metadata
curl http://localhost:5000/viewer/<uuid> \
     -H "Accept: application/json"
```

## Running Tests

```bash
pip install -r requirements-dev.txt
make test
# or
pytest tests/ -v
```

## License

MIT — see `LICENSE` for details.
