"""
core/exceptions.py — Inkdown application exception hierarchy and Flask error handlers.
"""
from flask import Flask, jsonify, render_template, request


class InkdownError(Exception):
    """Base for all application-level errors."""
    status_code: int = 500
    user_message: str = "An unexpected error occurred."


class ValidationError(InkdownError):
    """Raised when an uploaded file fails security validation."""
    status_code = 400
    user_message = "The uploaded file is invalid."

    def __init__(self, message: str = "") -> None:
        self.user_message = message or self.__class__.user_message
        super().__init__(self.user_message)


class DocumentNotFound(InkdownError):
    """Raised when a document UUID is not found or has expired."""
    status_code = 404
    user_message = "Document not found or has expired."


class FileTooLarge(InkdownError):
    """Raised when an upload exceeds MAX_CONTENT_LENGTH."""
    status_code = 413
    user_message = "File exceeds the upload size limit."


def _wants_json() -> bool:
    best = request.accept_mimetypes.best_match(["application/json", "text/html"])
    return best == "application/json"


def register_error_handlers(app: Flask) -> None:
    """Register all application error handlers on the Flask app."""

    @app.errorhandler(InkdownError)
    def handle_inkdown_error(e: InkdownError):
        if _wants_json():
            return jsonify({"error": e.user_message}), e.status_code
        return render_template(
            "errors/error.html", message=e.user_message, code=e.status_code
        ), e.status_code

    @app.errorhandler(400)
    def handle_400(e):
        if _wants_json():
            return jsonify({"error": "Bad request"}), 400
        return render_template("errors/error.html", message="Bad request.", code=400), 400

    @app.errorhandler(403)
    def handle_403(e):
        if _wants_json():
            return jsonify({"error": "Forbidden"}), 403
        return render_template("errors/error.html", message="Access denied.", code=403), 403

    @app.errorhandler(404)
    def handle_404(e):
        if _wants_json():
            return jsonify({"error": "Not found"}), 404
        return render_template("errors/404.html"), 404

    @app.errorhandler(413)
    def handle_413(e):
        from flask import current_app
        mb = current_app.config.get("MAX_CONTENT_LENGTH", 5 * 1024 * 1024) // (1024 * 1024)
        msg = f"File too large. Maximum upload size is {mb} MB."
        if _wants_json():
            return jsonify({"error": msg}), 413
        return render_template("errors/error.html", message=msg, code=413), 413

    @app.errorhandler(429)
    def handle_429(e):
        msg = "Too many uploads. Please wait a moment and try again."
        if _wants_json():
            return jsonify({"error": msg}), 429
        return render_template("errors/error.html", message=msg, code=429), 429

    @app.errorhandler(500)
    def handle_500(e):
        if _wants_json():
            return jsonify({"error": "Internal server error"}), 500
        return render_template("errors/500.html"), 500
