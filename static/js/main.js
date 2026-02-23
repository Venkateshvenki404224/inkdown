/**
 * main.js — Loaded on every page.
 *
 * Responsibilities:
 *  1. Apply saved theme (dark/light) immediately to avoid flash
 *  2. Initialise Lucide icons after DOM is ready
 *  3. Auto-dismiss flash messages after 5 seconds
 *  4. Bind theme toggle button
 */

// ── 1. Theme — apply before paint to avoid flash ─────────────────────────────
(function () {
  const saved = localStorage.getItem('inkdown-theme');
  if (saved === 'dark') {
    document.documentElement.setAttribute('data-theme', 'dark');
  }
})();


// ── Helpers ───────────────────────────────────────────────────────────────────

function _setThemeIcon(theme) {
  // lucide replaces <i> with <svg> after createIcons() — recreate the <i> so
  // createIcons() can re-render the correct icon on the next call.
  const toggle = document.getElementById('theme-toggle');
  if (!toggle) return;
  toggle.innerHTML = `<i data-lucide="${theme === 'dark' ? 'sun' : 'moon'}" aria-hidden="true"></i>`;
  if (typeof lucide !== 'undefined') lucide.createIcons();
}

function _setTheme(theme) {
  document.documentElement.setAttribute('data-theme', theme);
  localStorage.setItem('inkdown-theme', theme);
  _setThemeIcon(theme);
}

function _bindThemeToggle() {
  const toggle = document.getElementById('theme-toggle');
  if (!toggle) return;

  toggle.addEventListener('click', () => {
    const isDark = document.documentElement.getAttribute('data-theme') === 'dark';
    _setTheme(isDark ? 'light' : 'dark');
  });
}


// ── DOMContentLoaded ─────────────────────────────────────────────────────────

document.addEventListener('DOMContentLoaded', () => {

  // ── 2. Set correct theme icon THEN render all Lucide icons ───────
  const current = document.documentElement.getAttribute('data-theme') || 'light';
  const toggle = document.getElementById('theme-toggle');
  if (toggle) {
    const i = toggle.querySelector('i[data-lucide]');
    if (i) i.setAttribute('data-lucide', current === 'dark' ? 'sun' : 'moon');
  }
  if (typeof lucide !== 'undefined') {
    lucide.createIcons();
  }

  // ── 3. Flash auto-dismiss ────────────────────────────────────────
  const FLASH_TIMEOUT_MS = 5000;

  document.querySelectorAll('.flash').forEach((el) => {
    const timer = setTimeout(() => {
      el.style.transition = 'opacity 400ms ease, transform 400ms ease';
      el.style.opacity = '0';
      el.style.transform = 'translateX(20px)';
      setTimeout(() => el.remove(), 420);
    }, FLASH_TIMEOUT_MS);

    // Cancel auto-dismiss if user is hovering
    el.addEventListener('mouseenter', () => clearTimeout(timer));
  });

  // ── 4. Theme toggle ──────────────────────────────────────────────
  _bindThemeToggle();

  // ── 5. Back-to-top button ────────────────────────────────────────
  _bindBackToTop();

});

function _bindBackToTop() {
  const btn = document.getElementById('back-to-top');
  if (!btn) return;

  // Show button after scrolling 400px down
  const SCROLL_THRESHOLD = 400;

  // Use the scrollable container: on viewer pages it's .viewer-main,
  // on other pages it's the window itself.
  const scrollTarget = document.querySelector('.viewer-main') || window;
  const getScrollY = () =>
    scrollTarget === window ? window.scrollY : scrollTarget.scrollTop;

  const onScroll = () => {
    const past = getScrollY() > SCROLL_THRESHOLD;
    if (past && btn.hidden) {
      btn.hidden = false;
      // Allow display to apply before triggering transition
      requestAnimationFrame(() => btn.classList.add('is-visible'));
    } else if (!past && !btn.hidden) {
      btn.classList.remove('is-visible');
      btn.addEventListener('transitionend', () => { btn.hidden = true; }, { once: true });
    }
  };

  scrollTarget.addEventListener('scroll', onScroll, { passive: true });

  btn.addEventListener('click', () => {
    if (scrollTarget === window) {
      window.scrollTo({ top: 0, behavior: 'smooth' });
    } else {
      scrollTarget.scrollTo({ top: 0, behavior: 'smooth' });
    }
  });
}
