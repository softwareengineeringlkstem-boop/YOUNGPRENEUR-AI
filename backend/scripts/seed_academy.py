"""Idempotent minimal Academy curriculum seed."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app import create_app
from app.extensions import db
from app.academy.models import AcademyCategory, AcademyCourse, AcademyCourseModule, AcademyLesson
from app.academy.learning import AcademyLearningPath, AcademyLearningPathCourse


def seed_academy(app):
    with app.app_context():
        categories = [
            ("Entrepreneurship Fundamentals", "entrepreneurship-fundamentals"),
            ("Business Education", "business-education"),
            ("Financial Literacy", "financial-literacy"),
            ("Marketing Education", "marketing-education"),
            ("Operations Education", "operations-education"),
            ("Leadership Education", "leadership-education"),
            ("Technology Entrepreneurship", "technology-entrepreneurship"),
        ]
        category_map = {}
        for name, slug in categories:
            category = db.session.query(AcademyCategory).filter_by(slug=slug).first()
            if not category:
                category = AcademyCategory(name=name, slug=slug)
                db.session.add(category)
                db.session.flush()
            category_map[slug] = category

        course_specs = [
            ("Entrepreneurship Fundamentals", "entrepreneurship-fundamentals", "Beginner", "Entrepreneurship Fundamentals", "Learn what entrepreneurship means, recognize opportunities and build an entrepreneurial mindset."),
            ("Starting a Small Business", "starting-a-small-business", "Beginner", "Business Education", "Understand business structures, planning and safe start-up decisions."),
            ("Financial Literacy for Founders", "financial-literacy-for-founders", "Beginner", "Financial Literacy", "Learn revenue, profit, cash flow, budgeting and pricing essentials."),
            ("Customer Discovery and Marketing", "customer-discovery-marketing", "Beginner", "Marketing Education", "Understand customers, personas, value propositions and marketing channels."),
            ("Business Operations Basics", "business-operations-basics", "Intermediate", "Operations Education", "Learn processes, quality, inventory fundamentals and continuity."),
            ("Entrepreneurial Leadership", "entrepreneurial-leadership", "Intermediate", "Leadership Education", "Develop leadership, communication and responsible decision-making."),
            ("Technology Entrepreneurship", "technology-entrepreneurship", "Intermediate", "Technology Entrepreneurship", "Explore SaaS, digital products, MVPs and technology commercialization."),
            ("Business Model Design", "business-model-design", "Beginner", "Business Education", "Explore value propositions, customer segments, channels and sustainable revenue models."),
            ("Responsible Entrepreneurship", "responsible-entrepreneurship", "Beginner", "Entrepreneurship Fundamentals", "Practice ethical decision-making, customer safety, inclusion and community impact."),
            ("Business Planning and Pitching", "business-planning-and-pitching", "Intermediate", "Business Education", "Organize business assumptions into a practical plan and communicate them clearly."),
        ]

        for title, slug, difficulty, category_name, description in course_specs:
            course = db.session.query(AcademyCourse).filter_by(slug=slug).first()
            if not course:
                category_slug = {
                    "Entrepreneurship Fundamentals": "entrepreneurship-fundamentals",
                    "Business Education": "business-education",
                    "Financial Literacy": "financial-literacy",
                    "Marketing Education": "marketing-education",
                    "Operations Education": "operations-education",
                    "Leadership Education": "leadership-education",
                    "Technology Entrepreneurship": "technology-entrepreneurship",
                }[category_name]
                course = AcademyCourse(title=title, slug=slug, short_description=description,
                                       description=description, category_id=category_map[category_slug].id,
                                       difficulty=difficulty.lower(), estimated_duration_minutes=120,
                                       learning_objectives=["Understand the topic", "Apply a practical exercise", "Reflect on business decisions"],
                                       status="published", visibility="public", version=1)
                db.session.add(course)
                db.session.flush()
                modules = [
                    AcademyCourseModule(course_id=course.id, title="Foundations", position=1,
                                        learning_objectives=["Explain core concepts"], status="published"),
                    AcademyCourseModule(course_id=course.id, title="Practical application", position=2,
                                        learning_objectives=["Apply the concepts"], status="published"),
                ]
                db.session.add_all(modules)
                db.session.flush()
                for module in modules:
                    db.session.add_all([
                        AcademyLesson(module_id=module.id, title=f"{module.title}: Introduction", description="Original educational content",
                                      content=[{"type": "text", "text": f"This lesson introduces key concepts for {title}."}],
                                      position=1, estimated_duration_minutes=20, lesson_type="text", status="published"),
                        AcademyLesson(module_id=module.id, title=f"{module.title}: Reflection", description="A practical reflection exercise",
                                      content=[{"type": "exercise", "prompt": "Write one practical application for a real or fictional business."}],
                                      position=2, estimated_duration_minutes=15, lesson_type="exercise", status="published"),
                    ])

        path = db.session.query(AcademyLearningPath).filter_by(title="Start Your Entrepreneurial Journey").first()
        if not path:
            path = AcademyLearningPath(title="Start Your Entrepreneurial Journey",
                                       description="A beginner path through entrepreneurial thinking, business foundations and founder finance.",
                                       target_audience="New and aspiring entrepreneurs", difficulty="beginner",
                                       estimated_duration_minutes=360, status="published")
            db.session.add(path)
            db.session.flush()
        for position, slug in enumerate(("entrepreneurship-fundamentals", "starting-a-small-business", "financial-literacy-for-founders"), start=1):
            course = db.session.query(AcademyCourse).filter_by(slug=slug).first()
            if course and not db.session.query(AcademyLearningPathCourse).filter_by(learning_path_id=path.id, course_id=course.id).first():
                db.session.add(AcademyLearningPathCourse(learning_path_id=path.id, course_id=course.id, position=position, required=True))
        db.session.commit()


if __name__ == "__main__":
    app = create_app("development")
    seed_academy(app)
