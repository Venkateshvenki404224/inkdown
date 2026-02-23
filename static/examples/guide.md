# User Guide

Welcome to Inkdown. This guide covers everything you need to get started
viewing and sharing Markdown documents.

## Getting Started

### Uploading a File

1. Navigate to the **Viewer** page at `/viewer`
2. Drag and drop a `.md` file onto the upload zone, or click **browse to upload**
3. Inkdown validates the file (extension, size, encoding, content safety)
4. You're redirected to a clean rendered view with a unique URL

### Sharing a Document

Copy the URL from your browser's address bar. Anyone with the link can view
the document for **24 hours** after upload. After that, it expires automatically.

### Using the API

Send `Accept: application/json` with any request to get a JSON response instead of HTML:

```http
POST /upload
Accept: application/json
Content-Type: multipart/form-data

file=@my-document.md
```

## Supported Markdown

### Headings

Use `#` through `######` for heading levels 1–6.

### Emphasis

- **Bold text** with `**double asterisks**`
- *Italic text* with `*single asterisks*`
- ~~Strikethrough~~ with `~~tildes~~`

### Lists

Unordered:

- Apples
- Bananas
  - Ripe
  - Overripe
- Cherries

Ordered:

1. First step
2. Second step
3. Third step

### Task Lists

- [x] Upload a Markdown file
- [x] View rendered output
- [ ] Share the link
- [ ] Export as PDF

### Code

Inline code: `const x = 42`

Fenced code block with syntax highlighting:

```python
from core.markdown_processor import process_markdown

content = open("README.md").read()
result  = process_markdown(content)

print(f"Words: {result['word_count']}")
print(f"Read time: {result['read_time_minutes']} min")
print(f"ToC entries: {len(result['toc'])}")
```

```javascript
// CopyDropdown: copy rendered HTML to clipboard
async function copyHTML() {
  const html = document.getElementById('raw-html').value;
  await navigator.clipboard.writeText(html);
}
```

### Tables

| Feature         | SQLite       | MongoDB              |
|----------------|:-------------|:---------------------|
| Setup          | Zero config  | Requires server      |
| TTL cleanup    | APScheduler  | Native TTL index     |
| Scale          | Single node  | Replica set ready    |
| Best for       | Development  | Production           |

### Blockquotes

> "The best markdown is the one people actually read."
>
> Nested quote:
> > Formatted beautifully, every time.

### Horizontal Rule

---

### Links & Images

Visit the [Inkdown homepage](/) for more information.

Images are supported too (though this example doesn't include one):

```markdown
![Alt text](https://example.com/image.png "Optional title")
```

## Keyboard Shortcuts

| Action       | Shortcut        |
|-------------|-----------------|
| Focus search | `Ctrl/Cmd + K`  |
| Print/PDF    | `Ctrl/Cmd + P`  |
| Close drawer | `Escape`        |

## Troubleshooting

### "File type not allowed"

Only `.md` and `.markdown` files are accepted. If your file has a different
extension, rename it before uploading.

### "File too large"

The maximum upload size is **5 MB**. Split large documents into smaller parts
or reduce embedded content.

### "Document not found"

Documents expire after **24 hours**. Upload the file again to get a new link.

## Footnotes

Footnotes are supported via the footnotes plugin.[^1]

[^1]: This is a footnote. It appears at the bottom of the document.
