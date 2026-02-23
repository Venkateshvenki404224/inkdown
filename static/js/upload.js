/**
 * upload.js — Empty state viewer only.
 *
 * Implements the UploadZone class:
 *  - Drag-and-drop support (dragover / drop)
 *  - File input change → preview selected filename
 *  - Client-side .md extension validation (before submit)
 *  - Auto-submit form after a valid file is selected via input
 */

class UploadZone {
  constructor() {
    this.zone       = document.getElementById('upload-zone');
    this.form       = document.getElementById('upload-form');
    this.fileInput  = document.getElementById('file-input');
    this.idleView   = document.getElementById('upload-idle');
    this.activeView = document.getElementById('upload-active');
    this.fileLabel  = document.getElementById('upload-filename');
    this.submitBtn  = document.getElementById('submit-btn');

    if (!this.zone || !this.form) return;

    this._bindEvents();
  }

  // ── Private helpers ──────────────────────────────────────────────

  _isValidFile(file) {
    if (!file) return false;
    const name = file.name.toLowerCase();
    return name.endsWith('.md') || name.endsWith('.markdown');
  }

  _showActiveState(filename) {
    this.idleView.hidden   = true;
    this.activeView.hidden = false;
    this.fileLabel.textContent = filename;
    this.zone.classList.add('upload-zone--active');
    // Disable the transparent overlay so the submit button is clickable
    this.fileInput.style.pointerEvents = 'none';
  }

  _showIdleState() {
    this.idleView.hidden   = false;
    this.activeView.hidden = true;
    this.zone.classList.remove('upload-zone--active');
    this.fileInput.value = '';
    // Restore overlay so clicking the zone opens the file picker
    this.fileInput.style.pointerEvents = '';
  }

  _flashError(msg) {
    // Insert an ephemeral error notice above the zone
    const existing = document.getElementById('upload-error');
    if (existing) existing.remove();

    const notice = document.createElement('p');
    notice.id = 'upload-error';
    notice.setAttribute('role', 'alert');
    notice.style.cssText = `
      color: #c0392b;
      font-size: 0.875rem;
      font-weight: 500;
      margin-top: 12px;
      text-align: center;
    `;
    notice.textContent = msg;
    this.zone.insertAdjacentElement('afterend', notice);
    setTimeout(() => notice.remove(), 4000);
  }

  _handleFile(file) {
    if (!file) return;

    if (!this._isValidFile(file)) {
      this._flashError('Only .md / .markdown files are supported.');
      this._showIdleState();
      return;
    }

    const MAX_MB = 5;
    if (file.size > MAX_MB * 1024 * 1024) {
      this._flashError(`File too large — maximum ${MAX_MB} MB.`);
      this._showIdleState();
      return;
    }

    this._showActiveState(file.name);
  }

  // ── Event binding ────────────────────────────────────────────────

  _bindEvents() {
    // File input change
    this.fileInput.addEventListener('change', (e) => {
      const file = e.target.files?.[0];
      this._handleFile(file);
    });

    // Drag-and-drop on zone
    this.zone.addEventListener('dragover', (e) => {
      e.preventDefault();
      this.zone.classList.add('upload-zone--drag');
    });

    this.zone.addEventListener('dragleave', (e) => {
      // Only remove class when leaving the zone itself (not a child)
      if (!this.zone.contains(e.relatedTarget)) {
        this.zone.classList.remove('upload-zone--drag');
      }
    });

    this.zone.addEventListener('drop', (e) => {
      e.preventDefault();
      this.zone.classList.remove('upload-zone--drag');

      const file = e.dataTransfer?.files?.[0];
      if (!file) return;

      // Populate the real file input so the form submission works
      const dt = new DataTransfer();
      dt.items.add(file);
      this.fileInput.files = dt.files;

      this._handleFile(file);
    });

    // Keyboard activation (Enter / Space on zone)
    this.zone.addEventListener('keydown', (e) => {
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        this.fileInput.click();
      }
    });

    // Form submit guard
    this.form.addEventListener('submit', (e) => {
      const file = this.fileInput.files?.[0];
      if (!file || !this._isValidFile(file)) {
        e.preventDefault();
        this._flashError('Please select a valid .md file before submitting.');
        return;
      }

      // Show loading state
      if (this.submitBtn) {
        this.submitBtn.disabled = true;
        this.submitBtn.textContent = 'Rendering…';
      }
    });
  }
}

document.addEventListener('DOMContentLoaded', () => {
  new UploadZone();
});
