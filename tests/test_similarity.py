"""Unit tests for Cosine Similarity calculation and percentage formatting."""

import unittest

import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer

from project_selector.similarity import SimilarityCalculator


class TestSimilarityCalculator(unittest.TestCase):
    """Tests cosine similarity bounds, zero vectors, and matching percentages."""

    def test_cosine_similarity_ranking(self) -> None:
        corpus = [
            "python nltk sentiment analysis social media",
            "blockchain solidity supply chain smart contract",
            "python deep learning medical image cnn",
        ]
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform(corpus)
        query = vectorizer.transform(["python nltk sentiment analysis"])

        scores = SimilarityCalculator.calculate_cosine_similarity(query, matrix)
        self.assertEqual(len(scores), 3)
        # The first document is the closest match and the second has zero overlap.
        self.assertGreater(scores[0], scores[2])
        self.assertGreater(scores[0], scores[1])
        self.assertAlmostEqual(float(scores[1]), 0.0, places=5)

    def test_zero_vector_handling(self) -> None:
        vectorizer = TfidfVectorizer()
        matrix = vectorizer.fit_transform(["python machine learning"])
        empty_query = vectorizer.transform(["unrelatedxyztoken"])

        scores = SimilarityCalculator.calculate_cosine_similarity(empty_query, matrix)
        self.assertFalse(np.isnan(scores).any())
        self.assertAlmostEqual(float(scores[0]), 0.0, places=5)

    def test_score_to_percentage(self) -> None:
        self.assertEqual(SimilarityCalculator.score_to_percentage(0.75321), 75.32)
        self.assertEqual(SimilarityCalculator.score_to_percentage(1.2), 100.0)
        self.assertEqual(SimilarityCalculator.score_to_percentage(-0.5), 0.0)


if __name__ == "__main__":
    unittest.main()
