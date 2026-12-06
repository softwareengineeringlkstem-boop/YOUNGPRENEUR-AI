"""Idempotent illustrative Phase 8 development seed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from app.extensions import db
from app.incubator.models import (IncubationIdea, IncubationProject, IncubationProjectMember,
                                  IncubationTask, IncubationProgramme)


def seed_incubator(app):
    with app.app_context():
        existing = db.session.query(IncubationIdea).filter_by(title="Illustrative: Kibanda inventory assistant").first()
        if existing:
            print({"seed": "already_present", "idea": str(existing.id)})
            return
        print({"seed": "no_owner_available", "message": "Use an authenticated user to create demonstration projects through the API."})


if __name__ == "__main__":
    app = create_app("development")
    seed_incubator(app)
