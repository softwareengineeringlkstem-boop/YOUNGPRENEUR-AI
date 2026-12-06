# Phase 6 Prompt Management

Prompts are centralized in `backend/app/ai/mentor/system_prompts.py`. The learning mode, response-style and safety instructions are composed at request time. Prompt content is not returned to the browser.