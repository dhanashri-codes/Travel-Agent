/* ════════════════════════════════════════════════
   WanderAI — Main JS
   Dark mode toggle + API status check
   ════════════════════════════════════════════════ */

(function () {
  'use strict';

  // ── Dark Mode ──────────────────────────────────
  const html      = document.documentElement;
  const toggle    = document.getElementById('themeToggle');
  const icon      = document.getElementById('themeIcon');
  const THEME_KEY = 'wanderai-theme';

  function applyTheme(theme) {
    html.setAttribute('data-bs-theme', theme);
    if (icon) {
      icon.className = theme === 'dark' ? 'bi bi-sun-fill' : 'bi bi-moon-fill';
    }
    localStorage.setItem(THEME_KEY, theme);
  }

  // Load saved preference
  const saved = localStorage.getItem(THEME_KEY)
    || (window.matchMedia('(prefers-color-scheme: dark)').matches ? 'dark' : 'light');
  applyTheme(saved);

  if (toggle) {
    toggle.addEventListener('click', () => {
      const next = html.getAttribute('data-bs-theme') === 'dark' ? 'light' : 'dark';
      applyTheme(next);
    });
  }

  // ── API Status check ───────────────────────────
  const statusBar  = document.getElementById('apiStatusBar');
  const statusDot  = document.getElementById('apiStatusDot');
  const statusText = document.getElementById('apiStatusText');

  async function checkApiStatus() {
    try {
      const res  = await fetch('/api/status');
      const data = await res.json();
      if (statusBar) {
        statusBar.classList.remove('d-none');
        if (data.configured) {
          statusDot.className  = 'status-dot live';
          statusText.textContent = `✅ IBM Watsonx.ai connected — Model: ${data.model}`;
        } else {
          statusDot.className  = 'status-dot demo';
          statusText.textContent = '⚠️ Demo mode — Add IBM API key to .env for full AI responses';
        }
      }
    } catch (_) { /* silent fail */ }
  }

  checkApiStatus();

  // ── Smooth scroll for anchor links ────────────
  document.querySelectorAll('a[href^="#"]').forEach(a => {
    a.addEventListener('click', function (e) {
      const target = document.querySelector(this.getAttribute('href'));
      if (target) {
        e.preventDefault();
        target.scrollIntoView({ behavior: 'smooth' });
      }
    });
  });

  // ── Animate cards on scroll ───────────────────
  if ('IntersectionObserver' in window) {
    const observer = new IntersectionObserver(
      entries => {
        entries.forEach(e => {
          if (e.isIntersecting) {
            e.target.style.opacity    = '1';
            e.target.style.transform  = 'translateY(0)';
          }
        });
      },
      { threshold: 0.1 }
    );
    document.querySelectorAll('.animate-card').forEach(el => {
      el.style.opacity   = '0';
      el.style.transform = 'translateY(24px)';
      el.style.transition= 'opacity .5s ease, transform .5s ease';
      observer.observe(el);
    });
  }

  // ── Pre-fill chat from URL query ──────────────
  const chatInput = document.getElementById('chatInput');
  if (chatInput) {
    const q = new URLSearchParams(window.location.search).get('q');
    if (q) {
      chatInput.value = q;
      // Auto-send after a short delay
      setTimeout(() => {
        const sendBtn = document.getElementById('sendBtn');
        if (sendBtn) sendBtn.click();
      }, 600);
    }
  }

  // ── Pre-fill itinerary destination from URL ───
  const itinDest = document.getElementById('itinDest');
  if (itinDest) {
    const d = new URLSearchParams(window.location.search).get('dest');
    if (d) itinDest.value = d;
  }

})();
