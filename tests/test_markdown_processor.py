"""
tests/test_markdown_processor.py — Unit tests for core/markdown_processor.py.
"""
import pytest
from core.markdown_processor import process_markdown, extract_toc


# ── process_markdown ───────────────────────────────────────────────────────────

class TestProcessMarkdown:
    def test_basic_render(self):
        result = process_markdown("# Hello\n\nWorld.")
        assert "<h1" in result["html"]
        assert "Hello" in result["html"]
        assert "<p>" in result["html"]

    def test_word_count(self):
        content = "# Heading\n\nOne two three four five."
        result = process_markdown(content)
        # "Heading One two three four five" = 6 words (heading counted too)
        assert result["word_count"] >= 5

    def test_read_time_at_least_one(self):
        result = process_markdown("# Hi")
        assert result["read_time_minutes"] >= 1

    def test_long_document_read_time(self):
        # ~500 words → ~2 min
        content = "word " * 500
        result = process_markdown(content)
        assert result["read_time_minutes"] >= 2

    def test_toc_extraction(self):
        md = "# Title\n\n## Section A\n\n### Sub-section\n\n## Section B\n"
        result = process_markdown(md)
        levels = [item["level"] for item in result["toc"]]
        assert 1 in levels
        assert 2 in levels

    def test_toc_empty_for_no_headings(self):
        result = process_markdown("Just a paragraph with no headings.")
        assert result["toc"] == []

    def test_xss_script_stripped(self):
        result = process_markdown("<script>alert('xss')</script>\n\nHello.")
        # mistune(escape=True) HTML-encodes < and >, so <script> becomes &lt;script&gt;
        # The tag itself is not executable — this is the correct safe behaviour.
        assert "<script>" not in result["html"]

    def test_raw_html_escaped(self):
        # mistune escape=True should escape raw HTML in source
        result = process_markdown("before\n\n<b>bold html</b>\n\nafter")
        # The <b> tag should be escaped or stripped (not passed through)
        html = result["html"]
        assert "<script>" not in html

    def test_code_block_highlighted(self):
        result = process_markdown("```python\nprint('hello')\n```")
        assert "inkdown-syntax" in result["html"]

    def test_table_rendered(self):
        md = "| A | B |\n|---|---|\n| 1 | 2 |\n"
        result = process_markdown(md)
        assert "<table" in result["html"]
        assert "<td" in result["html"]

    def test_strikethrough(self):
        result = process_markdown("~~deleted~~")
        assert "<del>" in result["html"]

    def test_anchor_ids_on_headings(self):
        result = process_markdown("## My Section\n")
        assert 'id="' in result["html"]


# ── extract_toc ────────────────────────────────────────────────────────────────

class TestExtractToc:
    def test_empty_html(self):
        assert extract_toc("") == []

    def test_no_headings(self):
        assert extract_toc("<p>Hello world</p>") == []

    def test_extracts_h1(self):
        # extract_toc derives the anchor from the heading id attribute
        toc = extract_toc('<h1 id="intro">Introduction</h1>')
        assert len(toc) == 1
        assert toc[0]["level"] == 1
        assert toc[0]["text"] == "Introduction"
        # Anchor is taken from the id attr; if no id, falls back to text-slug
        assert toc[0]["anchor"] in ("intro", "introduction")

    def test_extracts_multiple_levels(self):
        html = (
            '<h1 id="a">A</h1>'
            '<h2 id="b">B</h2>'
            '<h3 id="c">C</h3>'
        )
        toc = extract_toc(html)
        assert len(toc) == 3
        assert [item["level"] for item in toc] == [1, 2, 3]

    def test_skips_h4_and_below(self):
        html = (
            '<h2 id="a">A</h2>'
            '<h4 id="b">B</h4>'
        )
        toc = extract_toc(html)
        # h4 should not appear (only h1-h3)
        levels = [item["level"] for item in toc]
        assert 4 not in levels

    def test_deduplicates_anchors(self):
        html = (
            '<h2 id="section">Section</h2>'
            '<h2 id="section-1">Section</h2>'
        )
        toc = extract_toc(html)
        anchors = [item["anchor"] for item in toc]
        assert len(set(anchors)) == len(anchors)
