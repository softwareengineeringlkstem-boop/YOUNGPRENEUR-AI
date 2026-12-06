export function resolveTheme(preference = 'system') {
  if (preference === 'dark' || preference === 'light') return preference;
  return window.matchMedia('(prefers-color-scheme: light)').matches ? 'light' : 'dark';
}

export function applyTheme(preference = 'system') {
  const theme = resolveTheme(preference);
  document.documentElement.dataset.theme = theme;
  document.querySelector('meta[name="theme-color"]')?.setAttribute('content', theme === 'dark' ? '#100B24' : '#F6F3FF');
  return theme;
}

export function loadThemeFallback() {
  try { return localStorage.getItem('ypai-theme') || 'system'; } catch { return 'system'; }
}

export function saveThemeFallback(preference) {
  try { localStorage.setItem('ypai-theme', preference); } catch { /* preference remains session-only */ }
}
