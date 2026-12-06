"""Central authorization-aware AI request orchestrator."""

import uuid

from ...auth.session_service import get_current_session
from ..gateway.ai_gateway import AIGateway
from ..gateway.base_provider import AIRequest


class AIOrchestrator:
    def __init__(self, gateway: AIGateway):
        self.gateway = gateway

    def generate(self, provider_name: str, model: str, prompt: str, system_prompt: str = "", history=(), timeout: float = 30.0):
        return self.gateway.generate(provider_name, AIRequest(
            prompt=prompt,
            model=model,
            timeout_seconds=timeout,
            system_prompt=system_prompt,
            history=tuple(history),
        ))
