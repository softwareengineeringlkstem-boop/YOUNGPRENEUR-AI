export function notify(message, type = 'info') {
  const liveRegion = document.querySelector('[data-live-region]') || createLiveRegion();
  liveRegion.dataset.type = type;
  liveRegion.textContent = String(message);
}

function createLiveRegion() {
  const region = document.createElement('div');
  region.dataset.liveRegion = '';
  region.setAttribute('role', 'status');
  region.setAttribute('aria-live', 'polite');
  region.style.position = 'fixed';
  region.style.bottom = '18px';
  region.style.left = '50%';
  region.style.transform = 'translateX(-50%)';
  region.style.maxWidth = 'calc(100% - 32px)';
  region.style.zIndex = '100';
  document.body.append(region);
  return region;
}
