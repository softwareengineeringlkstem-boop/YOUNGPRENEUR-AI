"""Low-cost metadata retrieval abstraction; no vector infrastructure required."""

from .models import AIKnowledgeDocument


class KnowledgeRetrieval:
    def search(self, db_session, query: str, organization_id=None, limit: int = 10):
        query = str(query or "").strip()
        if len(query) < 2:
            return []
        statement = db_session.query(AIKnowledgeDocument).filter(
            AIKnowledgeDocument.verification_status == "verified",
            AIKnowledgeDocument.access_scope.in_(["public", "platform"]),
            AIKnowledgeDocument.title.ilike(f"%{query}%")
        )
        if organization_id:
            statement = statement.filter(AIKnowledgeDocument.organization_id.in_([None, organization_id]))
        return statement.limit(limit).all()
