"""
seeds.py — Seed the database with bundled example documents on first run.

Called from create_app() inside an app context. Safe to call multiple times
because INSERT OR IGNORE skips rows that already exist (same doc_id).
"""
import logging
import os

logger = logging.getLogger(__name__)

# Fixed deterministic UUIDs so examples are always at the same IDs.
EXAMPLE_SEEDS = [
    ("00000000-0000-0000-0000-000000000001", "README.md",  "readme"),
    ("00000000-0000-0000-0000-000000000002", "GUIDE.md",   "guide"),
    ("00000000-0000-0000-0000-000000000003", "BLOG.md",    "blog"),
]

# 10-year TTL — effectively permanent for demo content.
_SEED_TTL_HOURS = 24 * 365 * 10


def seed_examples(app) -> None:
    """
    Process each example .md file and persist it to the database if not
    already present. Runs inside the given app context.
    """
    with app.app_context():
        from core.markdown_processor import process_markdown
        from database import get_db

        db = get_db()
        seeded = 0

        for doc_id, filename, slug in EXAMPLE_SEEDS:
            # Skip if already seeded (get_document returns None only if expired
            # or missing; we use a huge TTL so "None" means missing).
            if db.get_document(doc_id) is not None:
                continue

            example_path = os.path.join(
                app.static_folder, "examples", f"{slug}.md"
            )
            try:
                with open(example_path, "r", encoding="utf-8") as fh:
                    content = fh.read()
            except FileNotFoundError:
                logger.warning("Seed file not found: %s", example_path)
                continue

            result = process_markdown(content)
            db.save_document(
                doc_id=doc_id,
                filename=filename,
                content_html=result["html"],
                toc=result["toc"],
                word_count=result["word_count"],
                ttl_hours=_SEED_TTL_HOURS,
            )
            seeded += 1
            logger.info("Seeded example: %s (%s)", filename, doc_id)

        if seeded:
            logger.info("Database seeding complete — %d example(s) added.", seeded)
