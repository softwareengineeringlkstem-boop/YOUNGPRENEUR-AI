# 18 AI Gateway Foundation

The foundation provides a `BaseAIProvider`, normalized request/response types, provider registry, model registry and `AIGateway`. It also provides an offline mock provider.

The gateway has no live SDK calls and performs no paid provider requests. Future agents must still pass backend authorization, retrieval filtering and approval policy; the gateway is not itself a permission engine.