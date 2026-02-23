"""
core/security.py — Upload validation and HTML sanitisation for Inkdown.

Defence-in-depth approach:
  1. Flask MAX_CONTENT_LENGTH rejects oversized requests before this code runs
  2. validate_upload() checks extension, filename, content-type, null bytes, UTF-8
  3. sanitize_html() uses nh3 (Rust-backed allowlist) as a final XSS pass
"""
import os

import nh3
from werkzeug.datastructures import FileStorage
from werkzeug.utils import secure_filename

from core.exceptions import ValidationError

# ── Allowed file extensions ────────────────────────────────────────────────
ALLOWED_EXTENSIONS = {".md", ".markdown"}
MAX_FILENAME_LENGTH = 255

# ── nh3 HTML sanitisation config ───────────────────────────────────────────
# Only tags that Markdown legitimately produces are whitelisted.
_ALLOWED_TAGS = {
    "h1", "h2", "h3", "h4", "h5", "h6",
    "p", "br", "hr",
    "strong", "em", "del", "s",
    "ul", "ol", "li",
    "a", "img",
    "code", "pre",
    "blockquote",
    "table", "thead", "tbody", "tr", "th", "td",
    "div", "span",
}

# Pygments adds class= to code/span/div/pre; ToC needs id= on headings; links need href.
_ALLOWED_ATTRIBUTES: dict[str, set[str]] = {
    "a":   {"href", "title", "rel"},
    "img": {"src", "alt", "title"},
    "h1":  {"id"}, "h2": {"id"}, "h3": {"id"},
    "h4":  {"id"}, "h5": {"id"}, "h6": {"id"},
    "code":{"class"},
    "span":{"class"},
    "div": {"class"},
    "pre": {"class"},
    "td":  {"align"},
    "th":  {"align"},
}


def validate_upload(file: FileStorage) -> str:
    """
    Validates a FileStorage object received from a multipart upload.

    Checks (in order of increasing cost):
      1. File object is present and has a non-empty filename
      2. File extension is in ALLOWED_EXTENSIONS
      3. secure_filename() applied (strips path traversal / shell chars)
      4. Resulting filename is not empty and not too long

    Returns the sanitised filename string.
    Raises ValidationError on any failure.

    Note: file content is NOT read here. Content-level checks (null bytes,
    UTF-8) happen in the route after calling this function.
    """
    if file is None or not getattr(file, "filename", None):
        raise ValidationError("No file selected.")

    original = file.filename.strip()
    if not original:
        raise ValidationError("File has no name.")

    ext = os.path.splitext(original)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise ValidationError(
            f"Only {', '.join(sorted(ALLOWED_EXTENSIONS))} files are accepted. "
            f"Got: '{ext or 'no extension'}'."
        )

    safe = secure_filename(original)
    if not safe:
        raise ValidationError("Filename contains only invalid characters.")
    if len(safe) > MAX_FILENAME_LENGTH:
        raise ValidationError("Filename is too long.")

    # Ensure extension survived secure_filename()
    safe_ext = os.path.splitext(safe)[1].lower()
    if safe_ext not in ALLOWED_EXTENSIONS:
        safe = os.path.splitext(safe)[0] + ext  # restore original extension

    return safe


def validate_content(raw_bytes: bytes) -> str:
    """
    Validates raw bytes read from an upload.

    Checks:
      1. No null bytes (guards against binary files renamed to .md)
      2. Content is valid UTF-8

    Returns the decoded string.
    Raises ValidationError on failure.
    """
    if b"\x00" in raw_bytes:
        raise ValidationError(
            "File contains null bytes and cannot be a valid Markdown file."
        )
    try:
        return raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        raise ValidationError("File must be UTF-8 encoded text.")


def sanitize_html(raw_html: str) -> str:
    """
    Applies nh3 (Rust-backed) allowlist sanitisation to Mistune-rendered HTML.

    Strips:
      - All tags not in _ALLOWED_TAGS (script, style, iframe, object, form, input …)
      - All event handlers (onclick, onload, onerror …)
      - javascript: and data: href values (nh3 default behaviour)
      - HTML comments

    Preserves:
      - Pygments syntax-highlight class= attributes on code/span/div/pre
      - heading id= attributes for ToC anchor links
      - Safe links and images
    """
    return nh3.clean(
        raw_html,
        tags=_ALLOWED_TAGS,
        attributes=_ALLOWED_ATTRIBUTES,
        link_rel=None,
        strip_comments=True,
    )
