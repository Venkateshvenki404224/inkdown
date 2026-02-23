"""
blueprints/viewer/routes.py — Markdown viewer: upload, render, serve.

Security:
  - validate_upload()    → extension + filename sanitisation
  - validate_content()   → null-byte scan + UTF-8 decode
  - process_markdown()   → mistune(escape=True) + nh3 allowlist sanitisation
  - @login_required      → upload requires an authenticated session
  - @limiter.limit()     → rate limiting on /upload (10/min per IP)
  - UUID doc IDs         → no sequential enumeration

Dual-response pattern:
  Routes return JSON when the client sends Accept: application/json,
  enabling future SPA/API clients without changing backend routes.
"""
import logging
import os
import uuid as uuid_lib

from flask import (
    Blueprint, current_app, jsonify, redirect, render_template,
    request, url_for, flash
)
from markupsafe import Markup

from core.auth import login_required
from core.exceptions import DocumentNotFound, ValidationError
from core.markdown_processor import process_markdown
from core.security import validate_content, validate_upload
from database import get_db
from extensions import limiter

viewer_bp = Blueprint("viewer", __name__)
logger = logging.getLogger(__name__)


# ── Helpers ─────────────────────────────────────────────────────────────────

def _wants_json() -> bool:
    """True when the client explicitly prefers JSON over HTML."""
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "application/json"


def _doc_to_template(doc: dict) -> dict:
    """Wrap content_html in Markup so Jinja2 won't double-escape it."""
    doc = dict(doc)
    doc["content_html"] = Markup(doc["content_html"])
    return doc


# ── Empty viewer ─────────────────────────────────────────────────────────────

@viewer_bp.route("/viewer")
@login_required
def viewer():
    """Empty state — shows the upload zone."""
    return render_template("viewer/viewer.html", document=None)


# ── Upload ───────────────────────────────────────────────────────────────────

@viewer_bp.route("/upload", methods=["POST"])
@limiter.limit("10 per minute")
@login_required
def upload():
    """
    Accepts a multipart/form-data upload with a single `file` field.
    Processes the Markdown and stores the result in the DB.
    Redirects to /viewer/<uuid> (or returns JSON for API clients).
    """
    file = request.files.get("file")

    try:
        safe_name = validate_upload(file)
        raw_bytes = file.read()
        content = validate_content(raw_bytes)
    except ValidationError as exc:
        if _wants_json():
            return jsonify({"error": exc.user_message}), 400
        flash(exc.user_message, "error")
        return redirect(url_for("viewer.viewer"))

    result = process_markdown(content)
    doc_id = str(uuid_lib.uuid4())

    db = get_db()
    db.save_document(
        doc_id=doc_id,
        filename=safe_name,
        content_html=result["html"],
        toc=result["toc"],
        word_count=result["word_count"],
        ttl_hours=current_app.config["DOCUMENT_TTL_HOURS"],
    )

    logger.info("Uploaded: %s  id=%s  words=%d", safe_name, doc_id, result["word_count"])

    if _wants_json():
        return jsonify({
            "id": doc_id,
            "url": url_for("viewer.view_document", doc_id=doc_id, _external=True),
            "filename": safe_name,
            "word_count": result["word_count"],
            "read_time_minutes": result["read_time_minutes"],
        }), 201

    return redirect(url_for("viewer.view_document", doc_id=doc_id))


# ── Loaded viewer ────────────────────────────────────────────────────────────

@viewer_bp.route("/viewer/<string:doc_id>")
@login_required
def view_document(doc_id: str):
    """
    Loaded state — fetches a stored document and renders the viewer.
    Returns HTML for browsers, JSON metadata for API clients.
    """
    # Validate UUID format before hitting the database
    try:
        uuid_lib.UUID(doc_id)
    except ValueError:
        raise DocumentNotFound()

    db = get_db()
    doc = db.get_document(doc_id)
    if doc is None:
        raise DocumentNotFound()

    if _wants_json():
        return jsonify({
            "id": doc["id"],
            "filename": doc["filename"],
            "toc": doc["toc"],
            "word_count": doc["word_count"],
            "read_time_minutes": doc["read_time_minutes"],
            "created_at": doc.get("created_at"),
        })

    return render_template("viewer/viewer.html", document=_doc_to_template(doc))


# ── Example documents ────────────────────────────────────────────────────────

_EXAMPLE_SLUGS = {"readme", "guide", "blog"}


@viewer_bp.route("/examples/<string:slug>")
@login_required
def view_example(slug: str):
    """
    Loads a bundled example .md file from static/examples/ and renders it.
    Slug must be one of: readme, guide, blog.
    """
    if slug not in _EXAMPLE_SLUGS:
        raise DocumentNotFound()

    example_path = os.path.join(
        current_app.static_folder, "examples", f"{slug}.md"
    )
    try:
        with open(example_path, "r", encoding="utf-8") as fh:
            content = fh.read()
    except FileNotFoundError:
        raise DocumentNotFound()

    result = process_markdown(content)
    doc = {
        "id": f"example-{slug}",
        "filename": f"{slug.upper()}.md",
        "content_html": Markup(result["html"]),
        "toc": result["toc"],
        "word_count": result["word_count"],
        "read_time_minutes": result["read_time_minutes"],
        "is_example": True,
    }

    if _wants_json():
        return jsonify({k: v for k, v in doc.items() if k != "content_html"})

    return render_template("viewer/viewer.html", document=doc)
