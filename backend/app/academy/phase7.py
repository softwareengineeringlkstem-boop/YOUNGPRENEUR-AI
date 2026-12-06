"""Register all Phase 7 Academy models for SQLAlchemy migrations."""

from .models import AcademyCategory, AcademyCourse, AcademyCourseModule, AcademyEnrollment, AcademyLesson, AcademyLessonProgress
from .assessments import AcademyAssessment, AcademyAssessmentAttempt, AcademyQuestion
from .learning import (AcademyChallenge, AcademyChallengeSubmission, AcademyCaseStudy,
                       AcademyLearningPath, AcademyLearningPathCourse, AcademyLearningPathEnrollment,
                       AcademySimulation, AcademySimulationSession)
from .recognition import AcademyAchievement, AcademyCertificate, AcademyResource, AcademyUserAchievement
from .institution import AcademyCohort, AcademyInstitutionSettings

__all__ = [
    "AcademyCategory", "AcademyCourse", "AcademyCourseModule", "AcademyEnrollment", "AcademyLesson",
    "AcademyLessonProgress", "AcademyAssessment", "AcademyAssessmentAttempt", "AcademyQuestion",
    "AcademyChallenge", "AcademyChallengeSubmission", "AcademyCaseStudy", "AcademyLearningPath",
    "AcademyLearningPathCourse", "AcademyLearningPathEnrollment", "AcademySimulation",
    "AcademySimulationSession", "AcademyAchievement", "AcademyCertificate", "AcademyResource",
    "AcademyUserAchievement", "AcademyCohort", "AcademyInstitutionSettings",
]
