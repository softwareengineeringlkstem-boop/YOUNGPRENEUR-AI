"""Configurable model metadata registry."""

OPENAI_MODELS = {}
XAI_MODELS = {}


def get_model_config(provider: str, model: str) -> dict:
    registries = {"openai": OPENAI_MODELS, "xai": XAI_MODELS}
    return registries.get(provider, {}).get(model, {"model": model, "verified": False})
