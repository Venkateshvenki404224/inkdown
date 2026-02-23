# The Case for Server-Side Markdown Rendering

*February 2025 · 8 min read*

---

There's a quiet war happening in every developer tool that handles Markdown.
On one side: rich client-side editors with live previews, plugin ecosystems,
and collaborative cursors. On the other: simple, fast server-side renderers
that turn plain text into beautiful HTML before a single byte reaches the browser.

I've spent the last year building Inkdown — a server-side Markdown viewer —
and I want to make the case that for *reading* documents, the server wins
almost every time.

## Why Client-Side Rendering Dominates (And Why That's Okay)

Client-side Markdown rendering makes perfect sense for editors. When someone
is actively writing, they need instant feedback. The delay of a round-trip to
the server is unacceptable. Libraries like [CodeMirror](https://codemirror.net/)
and [ProseMirror](https://prosemirror.net/) exist precisely because editing is
a fundamentally interactive, latency-sensitive operation.

But **viewing** is different.

When you share a document with a colleague, they don't need to see a spinner
while JavaScript parses your Markdown. They don't need three frameworks and
a bundler to see your headings render correctly. They need the content, fast,
correctly formatted, and safe.

## The Security Argument

This is where server-side rendering truly shines.

Consider what happens when you render Markdown client-side from an untrusted
source:

```javascript
// ❌ Dangerous: raw HTML passthrough
marked.parse(userContent);  // <script>alert(1)</script> passes through
```

Now consider the server-side pipeline:

```python
# ✅ Safe: two-layer defence
raw_html = mistune.create_markdown(
    renderer=mistune.HTMLRenderer(escape=True)  # Layer 1: escape < and >
)(content)

safe_html = nh3.clean(
    raw_html,
    tags=ALLOWED_TAGS,        # Layer 2: allowlist-only tags
    attributes=ALLOWED_ATTRS, # Strip all event handlers, javascript: hrefs
)
```

The `escape=True` flag in mistune means that raw HTML *inside* the Markdown
source is escaped — treated as text, not markup. Even if a malicious actor
uploads a file containing `<script>alert('xss')</script>`, it renders as
literal text on screen.

Then `nh3` — backed by the Rust `ammonia` crate — strips anything that
slipped through, using a strict allowlist. Only the tags and attributes we
explicitly permit survive.

## Performance: The Underappreciated Benefit

> "Measure twice, cut once."

The first time I profiled Inkdown, I expected the bottleneck to be Pygments
— syntax highlighting is notoriously slow in Python. I was wrong.

| Step                        | Time (p95) |
|----------------------------|:----------:|
| File read + UTF-8 decode   |  `< 1 ms`  |
| mistune parse + render     |  `~12 ms`  |
| nh3 sanitisation           |  `~3 ms`   |
| Pygments (per code block)  |  `~8 ms`   |
| SQLite write               |  `~4 ms`   |
| **Total (1 000-word doc)** | **~28 ms** |

The browser receives pre-rendered, syntax-highlighted HTML. Zero JavaScript
needed to display the document. Time-to-content is the raw network latency,
nothing more.

Compare that to a client-side approach: download the JS bundle, parse it,
fetch the raw Markdown source, run the renderer, apply the syntax highlighter.
On a slow connection, that's 2–5 seconds before the user sees text.

## The API Surface Is Simpler Too

Because Inkdown renders on the server, the "API" for a client to consume a
document is just... HTTP:

```bash
# Upload a document, get JSON back
curl -X POST /upload \
     -H "Accept: application/json" \
     -F "file=@notes.md"

# → { "id": "uuid-here", "url": "https://...", "word_count": 312 }

# Retrieve it as JSON (metadata only, no HTML)
curl /viewer/uuid-here \
     -H "Accept: application/json"
```

The same routes serve both humans (HTML) and machines (JSON) without
any duplication. Flask's `request.accept_mimetypes` handles the negotiation.

## What You Give Up

I want to be honest about the trade-offs.

**No live preview.** If you want to see changes as you type, you'll need a
different tool. Inkdown is a *viewer*, not an editor.

**No collaboration.** Real-time collaborative editing requires WebSockets and
operational transforms. That's a different problem entirely.

**Server dependency.** Client-side rendering works offline. Server-side
rendering requires... a server. For a documentation tool, that's a
reasonable constraint. For a note-taking app, it might not be.

## Conclusion

The choice between client-side and server-side Markdown rendering isn't about
which approach is *better* — it's about which approach is right for your use case.

For interactive editing: client-side wins.

For reading, sharing, and displaying untrusted content: server-side wins,
and it's not particularly close. You get better security, faster first-paint,
simpler client code, and a cleaner separation of concerns.

Inkdown is opinionated about this. Upload your document, get a clean URL,
share it with confidence. The server does the heavy lifting so your readers
don't have to.

---

*Written by the Inkdown team. Built with [Flask](https://flask.palletsprojects.com/),
[mistune](https://github.com/lepture/mistune), and [Pygments](https://pygments.org/).*
