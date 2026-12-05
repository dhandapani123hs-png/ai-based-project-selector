"""Unit tests for domain-based and difficulty-based project filtering."""

import unittest

from project_selector.filters import ProjectFilter


class TestProjectFilter(unittest.TestCase):
    """Tests domain filtering, alias resolution, difficulty filtering, and validation."""

    def setUp(self) -> None:
        self.sample_projects = [
            {"project_id": "PRJ001", "domain": "Healthcare", "difficulty": "Intermediate"},
            {"project_id": "PRJ002", "domain": "Finance", "difficulty": "Beginner"},
            {"project_id": "PRJ003", "domain": "Artificial Intelligence", "difficulty": "Advanced"},
            {"project_id": "PRJ004", "domain": "Education", "difficulty": "Beginner"},
        ]

    def test_domain_filtering(self) -> None:
        healthcare = ProjectFilter.filter_by_domain(self.sample_projects, "Healthcare")
        self.assertEqual(len(healthcare), 1)
        self.assertEqual(healthcare[0]["project_id"], "PRJ001")

        # Alias 'AI' should match 'Artificial Intelligence'.
        ai = ProjectFilter.filter_by_domain(self.sample_projects, "AI")
        self.assertEqual(len(ai), 1)
        self.assertEqual(ai[0]["project_id"], "PRJ003")

        all_projects = ProjectFilter.filter_by_domain(self.sample_projects, "All")
        self.assertEqual(len(all_projects), 4)

    def test_difficulty_filtering(self) -> None:
        beginners = ProjectFilter.filter_by_difficulty(self.sample_projects, "Beginner")
        self.assertEqual(len(beginners), 2)

        advanced = ProjectFilter.filter_by_difficulty(self.sample_projects, "advanced")
        self.assertEqual(len(advanced), 1)
        self.assertEqual(advanced[0]["project_id"], "PRJ003")

        with self.assertRaises(ValueError):
            ProjectFilter.filter_by_difficulty(self.sample_projects, "Impossible")

    def test_combined_filters(self) -> None:
        results = ProjectFilter.apply_filters(
            self.sample_projects, domain="Finance", difficulty="Beginner"
        )
        self.assertEqual(len(results), 1)
        self.assertEqual(results[0]["project_id"], "PRJ002")


if __name__ == "__main__":
    unittest.main()
