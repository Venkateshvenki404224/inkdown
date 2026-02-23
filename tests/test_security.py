"""
tests/test_security.py — Unit tests for core/security.py.
"""
import io
import pytest
from werkzeug.datastructures import FileStorage

from core.security import validate_upload, validate_content, sanitize_html
from core.exceptions import ValidationError


def _make_storage(content: bytes = b"# Hello", filename: str = "test.md") -> FileStorage:
    return FileStorage(stream=io.BytesIO(content), filename=filename, content_type="text/plain")


# ── validate_upload ────────────────────────────────────────────────────────────

class TestValidateUpload:
    def test_accepts_md_extension(self):
        fs = _make_storage(filename="README.md")
        result = validate_upload(fs)
        assert result.endswith(".md")

    def test_accepts_markdown_extension(self):
        fs = _make_storage(filename="notes.markdown")
        result = validate_upload(fs)
        assert result.endswith(".markdown")

    def test_rejects_no_file(self):
        with pytest.raises(ValidationError):
            validate_upload(None)

    def test_rejects_empty_filename(self):
        fs = _make_storage(filename="")
        with pytest.raises(ValidationError):
            validate_upload(fs)

    def test_rejects_wrong_extension(self):
        fs = _make_storage(filename="malware.exe.md.txt")
        # .txt extension → rejected
        with pytest.raises(ValidationError):
            validate_upload(fs)

    def test_rejects_exe_renamed_to_md(self):
        # secure_filename strips path chars; extension check catches non-.md
        fs = _make_storage(filename="evil.exe")
        with pytest.raises(ValidationError):
            validate_upload(fs)

    def test_sanitises_filename(self):
        fs = _make_storage(filename="../../../etc/passwd.md")
        result = validate_upload(fs)
        # Path traversal stripped
        assert ".." not in result
        assert "/" not in result

    def test_sanitises_spaces_in_filename(self):
        fs = _make_storage(filename="my notes.md")
        result = validate_upload(fs)
        assert result  # secure_filename may convert spaces to underscores


# ── validate_content ───────────────────────────────────────────────────────────

class TestValidateContent:
    def test_accepts_valid_utf8(self):
        result = validate_content(b"# Hello\n\nWorld.")
        assert result == "# Hello\n\nWorld."

    def test_rejects_null_bytes(self):
        with pytest.raises(ValidationError):
            validate_content(b"# Hello\x00World")

    def test_rejects_non_utf8(self):
        with pytest.raises(ValidationError):
            validate_content(b"\xff\xfe garbage bytes")

    def test_accepts_unicode_content(self):
        content = "# Héllo Wörld\n\nEmoji: 🎉".encode("utf-8")
        result = validate_content(content)
        assert "🎉" in result


# ── sanitize_html ──────────────────────────────────────────────────────────────

class TestSanitizeHtml:
    def test_passes_safe_html(self):
        safe = "<p>Hello <strong>world</strong>.</p>"
        assert sanitize_html(safe) == safe

    def test_strips_script_tags(self):
        result = sanitize_html("<script>alert(1)</script><p>ok</p>")
        assert "<script>" not in result
        assert "alert" not in result
        assert "<p>ok</p>" in result

    def test_strips_event_handlers(self):
        result = sanitize_html('<a href="/" onclick="evil()">click</a>')
        assert "onclick" not in result

    def test_strips_javascript_href(self):
        result = sanitize_html('<a href="javascript:alert(1)">xss</a>')
        assert "javascript:" not in result

    def test_strips_iframe(self):
        result = sanitize_html('<iframe src="https://evil.com"></iframe>')
        assert "<iframe" not in result

    def test_allows_code_class(self):
        html = '<code class="language-python">pass</code>'
        result = sanitize_html(html)
        assert 'class="language-python"' in result

    def test_allows_a_href(self):
        html = '<a href="https://example.com">link</a>'
        result = sanitize_html(html)
        assert 'href="https://example.com"' in result

    def test_strips_style_attribute(self):
        result = sanitize_html('<p style="color:red">text</p>')
        assert "style=" not in result
