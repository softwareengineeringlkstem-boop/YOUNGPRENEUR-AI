"""Owner-scoped AI conversation operations."""

import uuid

from ...extensions import db
from .models import AIConversation, AIMessage


class ConversationService:
    def list_for_user(self, user_id):
        return db.session.query(AIConversation).filter_by(user_id=user_id).filter(AIConversation.status != "deleted").order_by(AIConversation.updated_at.desc()).all()

    def get_for_user(self, conversation_id, user_id):
        try:
            cid = uuid.UUID(str(conversation_id))
        except (TypeError, ValueError):
            return None
        return db.session.query(AIConversation).filter_by(id=cid, user_id=user_id).first()

    def create(self, user_id, learning_mode="beginner", title="New conversation", organization_id=None, business_id=None):
        conversation = AIConversation(user_id=user_id, learning_mode=learning_mode, title=title,
                                      organization_id=organization_id, business_id=business_id,
                                      selected_provider="mock")
        db.session.add(conversation)
        db.session.commit()
        return conversation

    def messages(self, conversation):
        return db.session.query(AIMessage).filter_by(conversation_id=conversation.id).order_by(AIMessage.created_at.asc()).all()
