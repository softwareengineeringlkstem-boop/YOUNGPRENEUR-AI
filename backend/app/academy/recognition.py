"""Certificate, achievement and resource records."""

import uuid
from datetime import datetime, timezone

from sqlalchemy import DateTime, ForeignKey, Integer, String, Text, UniqueConstraint, UUID
from sqlalchemy.orm import Mapped, mapped_column

from ..extensions import db


def utcnow():
    return datetime.now(timezone.utc)


class AcademyCertificate(db.Model):
    __tablename__ = "academy_certificates"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    course_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("academy_courses.id", ondelete="SET NULL"), index=True)
    learning_path_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("academy_learning_paths.id", ondelete="SET NULL"), index=True)
    certificate_number: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    verification_code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    issuer: Mapped[str] = mapped_column(String(180), nullable=False)
    issue_status: Mapped[str] = mapped_column(String(32), nullable=False, default="issued")
    issued_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class AcademyAchievement(db.Model):
    __tablename__ = "academy_achievements"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    code: Mapped[str] = mapped_column(String(64), nullable=False, unique=True)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    criteria: Mapped[str | None] = mapped_column(Text)
    points: Mapped[int] = mapped_column(Integer, nullable=False, default=0)
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")


class AcademyUserAchievement(db.Model):
    __tablename__ = "academy_user_achievements"
    __table_args__ = (UniqueConstraint("user_id", "achievement_id", name="uq_academy_user_achievement"),)

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    achievement_id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), ForeignKey("academy_achievements.id", ondelete="CASCADE"), nullable=False, index=True)
    awarded_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
    evidence_reference: Mapped[str | None] = mapped_column(String(255))


class AcademyResource(db.Model):
    __tablename__ = "academy_resources"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    title: Mapped[str] = mapped_column(String(180), nullable=False)
    description: Mapped[str | None] = mapped_column(Text)
    resource_type: Mapped[str] = mapped_column(String(32), nullable=False)
    category_id: Mapped[uuid.UUID | None] = mapped_column(UUID(as_uuid=True), ForeignKey("academy_categories.id", ondelete="SET NULL"))
    source_url: Mapped[str | None] = mapped_column(String(255))
    file_reference: Mapped[str | None] = mapped_column(String(255))
    license_information: Mapped[str | None] = mapped_column(Text)
    visibility: Mapped[str] = mapped_column(String(32), nullable=False, default="public")
    status: Mapped[str] = mapped_column(String(32), nullable=False, default="active")
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False, default=utcnow)
