export function isValidEmail(value) {
  return /^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(String(value).trim());
}

export function validateRequired(value) {
  return String(value ?? '').trim().length > 0;
}
