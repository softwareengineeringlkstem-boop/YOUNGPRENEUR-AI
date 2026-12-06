# 09 Frontend Development Guidelines

Every HTML page keeps semantic HTML, `<style>` and `<script type="module">` together. Shared utilities may be placed under `frontend/shared/js`.

Utility foundation:
- `api.js`: timeout, JSON parsing, normalized error and network handling.
- `dom.js`: safe text content and busy state helpers.
- `notifications.js`: accessible status announcements.
- `validation.js`: basic email/required checks.

Avoid untrusted `innerHTML`, inline handlers and frontend authorization decisions. A frontend control is only presentation; Flask remains authoritative.