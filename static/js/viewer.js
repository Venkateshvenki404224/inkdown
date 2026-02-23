/**
 * viewer.js — Loaded viewer page only.
 *
 * Classes:
 *  - CopyDropdown : handles "Copy HTML" / "Copy plain text" actions
 *  - MobileDrawer : hamburger → ToC drawer, close on item click
 *  - ActiveTocLink: scrollspy highlighting of the active ToC link
 *
 * Functions:
 *  - bindPrint() : wires up the "Export PDF" button
 */

// ── CopyDropdown ─────────────────────────────────────────────────────────────

class CopyDropdown {
  constructor() {
    this.btn     = document.getElementById('copy-btn');
    this.menu    = document.getElementById('copy-menu');
    this.content = document.getElementById('inkdown-content');
    this.rawHtml = document.getElementById('raw-html');

    if (!this.btn || !this.menu) return;
    this._bind();
  }

  _toggle(open) {
    this.menu.hidden = !open;
    this.btn.setAttribute('aria-expanded', String(open));
  }

  async _copyToClipboard(text) {
    try {
      await navigator.clipboard.writeText(text);
      this._showFeedback('Copied!');
    } catch {
      // Fallback for browsers without Clipboard API
      const ta = document.createElement('textarea');
      ta.value = text;
      ta.style.position = 'fixed';
      ta.style.opacity  = '0';
      document.body.appendChild(ta);
      ta.select();
      document.execCommand('copy');
      ta.remove();
      this._showFeedback('Copied!');
    }
  }

  _showFeedback(msg) {
    const label = this.btn.querySelector('.toolbar-btn__label');
    const original = label?.textContent;
    if (label) label.textContent = msg;
    setTimeout(() => {
      if (label) label.textContent = original;
    }, 1800);
  }

  _bind() {
    // Toggle dropdown on button click
    this.btn.addEventListener('click', (e) => {
      e.stopPropagation();
      this._toggle(this.menu.hidden);
    });

    // Handle menu item clicks
    this.menu.addEventListener('click', async (e) => {
      const btn = e.target.closest('[data-copy]');
      if (!btn) return;

      const type = btn.dataset.copy;
      this._toggle(false);

      if (type === 'html' && this.rawHtml) {
        await this._copyToClipboard(this.rawHtml.value);
      } else if (type === 'text' && this.content) {
        await this._copyToClipboard(this.content.innerText);
      }
    });

    // Close when clicking outside
    document.addEventListener('click', () => {
      if (!this.menu.hidden) this._toggle(false);
    });

    // Close on Escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.menu.hidden) this._toggle(false);
    });
  }
}


// ── MobileDrawer ──────────────────────────────────────────────────────────────

class MobileDrawer {
  constructor() {
    this.toggle  = document.getElementById('drawer-toggle');
    this.drawer  = document.getElementById('mobile-drawer');
    this.closeBtn = document.getElementById('drawer-close');

    if (!this.toggle || !this.drawer) return;
    this._bind();
  }

  _open() {
    this.drawer.hidden = false;
    this.toggle.setAttribute('aria-expanded', 'true');
    document.body.style.overflow = 'hidden';
    this.closeBtn?.focus();
  }

  _close() {
    this.drawer.hidden = true;
    this.toggle.setAttribute('aria-expanded', 'false');
    document.body.style.overflow = '';
    this.toggle.focus();
  }

  _bind() {
    this.toggle.addEventListener('click', () => this._open());
    this.closeBtn?.addEventListener('click', () => this._close());

    // Close when a ToC link is tapped
    this.drawer.querySelectorAll('.toc-link').forEach((link) => {
      link.addEventListener('click', () => this._close());
    });

    // Close on Escape
    document.addEventListener('keydown', (e) => {
      if (e.key === 'Escape' && !this.drawer.hidden) this._close();
    });
  }
}


// ── ActiveTocLink (scroll spy) ────────────────────────────────────────────────

class ActiveTocLink {
  constructor() {
    this.links    = Array.from(document.querySelectorAll('.toc-link, .mobile-drawer__toc .toc-link'));
    this.headings = Array.from(document.querySelectorAll('.inkdown-prose h1, .inkdown-prose h2, .inkdown-prose h3'));

    if (!this.links.length || !this.headings.length) return;
    this._bind();
  }

  _setActive(id) {
    this.links.forEach((link) => {
      const isActive = link.getAttribute('href') === `#${id}`;
      link.classList.toggle('active', isActive);
    });
  }

  _bind() {
    const observer = new IntersectionObserver(
      (entries) => {
        entries.forEach((entry) => {
          if (entry.isIntersecting) {
            this._setActive(entry.target.id);
          }
        });
      },
      { rootMargin: '-20% 0px -75% 0px', threshold: 0 }
    );

    this.headings.forEach((h) => { if (h.id) observer.observe(h); });
  }
}


// ── bindPrint ─────────────────────────────────────────────────────────────────

function bindPrint() {
  const btn = document.getElementById('print-btn');
  if (!btn) return;
  btn.addEventListener('click', () => window.print());
}


// ── Init ──────────────────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {
  new CopyDropdown();
  new MobileDrawer();
  new ActiveTocLink();
  bindPrint();
});
