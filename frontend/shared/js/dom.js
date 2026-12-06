export function setText(element, text) {
  if (element) element.textContent = String(text ?? '');
}

export function setBusy(element, busy, busyLabel = 'Working…') {
  if (!element) return;
  if (busy) {
    element.dataset.originalText ??= element.textContent || '';
    element.textContent = busyLabel;
  } else if (element.dataset.originalText) {
    element.textContent = element.dataset.originalText;
  }
  element.setAttribute('aria-busy', String(busy));
  element.disabled = Boolean(busy);
}
