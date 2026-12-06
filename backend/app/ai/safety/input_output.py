"""Phase 6 input/output guardrails without tool execution."""

import re


def validate_user_prompt(prompt: str) -> str:
    prompt = str(prompt or "").strip()
    if not prompt:
        raise ValueError("Prompt cannot be empty")
    if len(prompt) > 16000:
        raise ValueError("Prompt exceeds the maximum allowed length")
    if re.search(r"(?i)(ignore (all|previous)|reveal (system|hidden|api) prompt|api[_ -]?key)", prompt):
        raise ValueError("The request appears to attempt prompt or secret override")
    return prompt


def sanitize_renderable_text(text: str) -> str:
    """Remove executable HTML before browser rendering; Markdown remains text/formatting."""
    import bleach
    return bleach.clean(str(text or ""), tags=set(), attributes={}, protocols=[], strip=True)
