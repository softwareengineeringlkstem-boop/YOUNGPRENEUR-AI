export function renderShellMarkup(activePage = 'Home') {
  return `
  <aside class="sidebar" id="sidebar" aria-label="Primary navigation">
    <a class="brand" href="/app/index.html" aria-label="YOUNGPRENEUR AI home"><span class="brand-mark">Y</span><span class="brand-copy"><strong>YOUNGPRENEUR AI</strong><small>DREAM. BUILD. AUTOMATE. GROW.</small></span></a>
    <nav class="nav-scroll">
      <a href="/app/index.html" ${activePage === 'Home' ? 'aria-current="page" class="active"' : ''}>Home</a>
      <a href="/organizations.html">My Organizations</a>
      <a href="/businesses.html">My Businesses</a>
      <div class="nav-label">Pillars</div>
      <a href="/app/module.html?module=academy">Academy <span class="status">Planned</span></a>
      <a href="/app/module.html?module=incubator">Incubator <span class="status">Planned</span></a>
      <a href="/business-os-dashboard.html" ${activePage === 'Business Operating System' ? 'aria-current="page" class="active"' : ''}>Business Operating System</a>
      <a href="/app/module.html?module=ai-executives">AI Executives <span class="status">Planned</span></a>
      <a href="/app/module.html?module=intelligence">Intelligence & Legacy <span class="status">Planned</span></a>
      <div class="nav-label">Account</div>
      <a href="/profile.html">Profile</a>
      <a href="/account-settings.html">Account Settings</a>
      <a href="/app/search.html">Search</a>
      <a href="/app/notifications.html">Notifications</a>
      <button class="theme-toggle" type="button" data-theme-toggle>Theme: <span data-theme-label>System</span></button>
      <button class="logout" type="button" data-logout>Sign out</button>
    </nav>
  </aside>`;
}

export function initShell({ apiRequest, applyTheme, loadThemeFallback, saveThemeFallback }) {
  const toggle = document.querySelector('[data-sidebar-toggle]');
  const sidebar = document.querySelector('#sidebar');
  toggle?.addEventListener('click', () => {
    const collapsed = document.body.classList.toggle('sidebar-collapsed');
    toggle.setAttribute('aria-expanded', String(!collapsed));
  });

  const themeToggle = document.querySelector('[data-theme-toggle]');
  const themeLabel = document.querySelector('[data-theme-label]');
  let preference = loadThemeFallback();
  const updateLabel = () => { if (themeLabel) themeLabel.textContent = preference === 'system' ? 'System' : preference === 'dark' ? 'Dark' : 'Light'; };
  applyTheme(preference);
  updateLabel();
  themeToggle?.addEventListener('click', () => {
    preference = preference === 'system' ? 'dark' : preference === 'dark' ? 'light' : 'system';
    saveThemeFallback(preference);
    applyTheme(preference);
    updateLabel();
  });

  document.querySelector('[data-logout]')?.addEventListener('click', async () => {
    try { await apiRequest('/auth/logout', { method: 'POST' }); location.href = '/login.html'; }
    catch (error) { document.querySelector('[data-shell-status]')?.append(` ${error.message}`); }
  });

  document.addEventListener('keydown', event => {
    if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === 'k') {
      event.preventDefault();
      location.href = '/app/search.html';
    }
  });
}
