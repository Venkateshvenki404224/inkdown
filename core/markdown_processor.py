"""
core/markdown_processor.py — Safe Markdown rendering pipeline for Inkdown.

Pipeline:
  1. mistune (escape=True) renders Markdown → HTML, blocking raw HTML passthrough
  2. _InkdownHighlighter overrides block_code to add Pygments syntax highlighting
  3. Heading IDs are injected so ToC anchor links work
  4. nh3 (via sanitize_html) strips any remaining unsafe constructs
  5. extract_toc() scans rendered HTML for h1–h3 headings
"""
import math
import re

import mistune
from pygments import highlight
from pygments.formatters import HtmlFormatter
from pygments.lexers import TextLexer, get_lexer_by_name

from core.security import sanitize_html


# ── Helpers ────────────────────────────────────────────────────────────────

def _slugify(text: str) -> str:
    """Convert heading text to a URL-safe anchor slug."""
    # Strip any inner HTML tags first
    text = re.sub(r"<[^>]+>", "", text)
    text = text.lower()
    text = re.sub(r"[^\w\s-]", "", text)
    text = re.sub(r"[\s_]+", "-", text)
    return text.strip("-") or "section"


# ── Mistune custom renderer ────────────────────────────────────────────────

class _InkdownHighlighter(mistune.HTMLRenderer):
    """
    Custom Mistune HTMLRenderer that:
      - Syntax-highlights fenced code blocks via Pygments
      - Injects id= attributes on headings for ToC anchor navigation
    """

    def block_code(self, code: str, **attrs) -> str:
        info = (attrs.get("info") or "").strip()
        lang = info.split()[0] if info else ""
        try:
            lexer = get_lexer_by_name(lang) if lang else TextLexer()
        except Exception:
            lexer = TextLexer()
        formatter = HtmlFormatter(nowrap=True, cssclass="inkdown-code")
        highlighted = highlight(code, lexer, formatter)
        return (
            f'<pre class="inkdown-syntax">'
            f'<code class="inkdown-code language-{lang}">'
            f"{highlighted}"
            f"</code></pre>\n"
        )

    def heading(self, text: str, level: int, **attrs) -> str:
        anchor = _slugify(text)
        return f'<h{level} id="{anchor}">{text}</h{level}>\n'


# Module-level renderer instance (stateless, safe to reuse across requests)
_renderer = _InkdownHighlighter(escape=True)
_md = mistune.create_markdown(
    renderer=_renderer,
    plugins=["strikethrough", "table", "task_lists", "footnotes"],
)


# ── ToC extraction ─────────────────────────────────────────────────────────

def extract_toc(html: str) -> list[dict]:
    """
    Extract h1–h3 headings from rendered HTML and build a ToC list.

    Returns a list of dicts: {"level": int, "text": str, "anchor": str}.
    Anchor slugs are deduplicated to match heading id= attributes.
    """
    pattern = re.compile(r'<h([1-3])[^>]*>(.*?)</h\1>', re.IGNORECASE | re.DOTALL)
    toc: list[dict] = []
    seen: dict[str, int] = {}

    for match in pattern.finditer(html):
        level = int(match.group(1))
        raw_text = match.group(2)
        text = re.sub(r"<[^>]+>", "", raw_text).strip()

        base = _slugify(text)
        count = seen.get(base, 0)
        anchor = base if count == 0 else f"{base}-{count + 1}"
        seen[base] = count + 1

        toc.append({"level": level, "text": text, "anchor": anchor})

    return toc


# ── Word count ─────────────────────────────────────────────────────────────

def _count_words(source: str) -> int:
    # Remove fenced code blocks, inline code, and markdown syntax before counting
    text = re.sub(r"```[\s\S]*?```", " ", source)
    text = re.sub(r"`[^`]+`", " ", text)
    text = re.sub(r"[#*_~>\[\]()!|]", " ", text)
    return len(text.split())


# ── Main entry point ───────────────────────────────────────────────────────

def process_markdown(content: str) -> dict:
    """
    Render Markdown to sanitised HTML and extract document metadata.

    Args:
        content: Raw Markdown source string (already validated as UTF-8).

    Returns:
        {
            "html":              str,        # sanitised HTML, safe for Jinja2 | safe
            "toc":               list[dict], # [{level, text, anchor}]
            "word_count":        int,
            "read_time_minutes": int,        # ceil(words / 200), minimum 1
        }
    """
    # Step 1: Render with Mistune (escape=True blocks raw HTML passthrough)
    raw_html = _md(content)

    # Step 2: Final sanitisation pass via nh3 allowlist
    clean_html = sanitize_html(raw_html)

    # Step 3: Extract ToC from sanitised HTML
    toc = extract_toc(clean_html)

    word_count = _count_words(content)
    read_time = max(1, math.ceil(word_count / 200))

    return {
        "html": clean_html,
        "toc": toc,
        "word_count": word_count,
        "read_time_minutes": read_time,
    }
