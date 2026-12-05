"""AI Final Year Project Selector core package.

This package contains modular components for:
- Project database management (project_data)
- Student profile validation and storage (student_profile)
- NLTK-based NLP preprocessing (nlp_processor)
- TF-IDF content-based recommendation engine (recommendation)
- Cosine similarity scoring (similarity)
- Domain and difficulty filtering (filters)
- Report generation and export (report_generator)
- Project trend analytics and Matplotlib charts (analytics)
"""

from project_selector.project_data import ProjectDatabase, ProjectDataError
from project_selector.student_profile import (
    StudentProfile,
    StudentProfileError,
    StudentProfileManager,
)
from project_selector.nlp_processor import NLPProcessor
from project_selector.similarity import SimilarityCalculator
from project_selector.filters import ProjectFilter
from project_selector.recommendation import ProjectRecommender
from project_selector.report_generator import ReportGenerator
from project_selector.analytics import ProjectAnalytics

__all__ = [
    "ProjectDatabase",
    "ProjectDataError",
    "StudentProfile",
    "StudentProfileError",
    "StudentProfileManager",
    "NLPProcessor",
    "SimilarityCalculator",
    "ProjectFilter",
    "ProjectRecommender",
    "ReportGenerator",
    "ProjectAnalytics",
]
