"""Unit tests for the TF-IDF content-based recommendation engine."""

import unittest

from project_selector.project_data import ProjectDatabase
from project_selector.recommendation import ProjectRecommender
from project_selector.student_profile import StudentProfileError


class TestProjectRecommender(unittest.TestCase):
    """Tests TF-IDF fitting, top-N recommendations, sorting, and error handling."""

    def setUp(self) -> None:
        self.db = ProjectDatabase()
        self.recommender = ProjectRecommender(project_db=self.db)
        self.nlp_student = {
            "student_id": "DAS015103",
            "name": "Aarav Sharma",
            "department": "Computer Science",
            "academic_year": "Final Year",
            "domain_interest": ["Social Media", "Healthcare"],
            "technical_skills": ["Natural Language Processing", "Sentiment Analysis", "Chatbot"],
            "preferred_technologies": ["Python", "NLTK", "TF-IDF", "Flask"],
            "personal_interests": "Fake news detection and mental health chatbots",
            "experience_level": "Intermediate",
        }

    def test_tfidf_matrix_built(self) -> None:
        self.assertGreaterEqual(len(self.db.projects), 15)
        self.assertIsNotNone(self.recommender.project_tfidf_matrix)
        self.assertEqual(self.recommender.project_tfidf_matrix.shape[0], len(self.db.projects))

    def test_top_n_recommendations_and_descending_sort(self) -> None:
        for n in (3, 5, 10):
            recs = self.recommender.recommend(self.nlp_student, top_n=n)
            self.assertEqual(len(recs), n)
            scores = [item["similarity_score"] for item in recs]
            self.assertEqual(scores, sorted(scores, reverse=True))
            self.assertGreater(scores[0], 0.0)

    def test_relevant_projects_rank_high(self) -> None:
        recs = self.recommender.recommend(self.nlp_student, top_n=5)
        top_titles = [r["title"] for r in recs]
        self.assertTrue(
            any("Chatbot" in title or "Fake News" in title or "Sentiment" in title for title in top_titles)
        )

    def test_filtered_recommendations(self) -> None:
        recs = self.recommender.recommend(
            self.nlp_student, top_n=5, domain="Social Media", difficulty="Beginner"
        )
        self.assertTrue(len(recs) >= 1)
        for rec in recs:
            self.assertEqual(rec["domain"], "Social Media")
            self.assertEqual(rec["difficulty"], "Beginner")

    def test_empty_student_profile_raises(self) -> None:
        with self.assertRaises(StudentProfileError):
            self.recommender.recommend({})

    def test_project_details_with_score(self) -> None:
        details = self.recommender.score_single_project("PRJ001", student_profile=self.nlp_student)
        self.assertIsNotNone(details)
        self.assertEqual(details["project_id"], "PRJ001")
        self.assertIn("similarity_score", details)
        self.assertIn("keywords", details)


if __name__ == "__main__":
    unittest.main()
