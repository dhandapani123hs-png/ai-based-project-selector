"""Cosine Similarity Calculation Module.

1. What the module does:
   Computes cosine similarity scores between a student's TF-IDF vector and the
   TF-IDF matrix of available final-year projects.
2. What input it receives:
   A 1xM query vector (student profile TF-IDF vector) and an NxM matrix (project TF-IDF vectors).
3. How it processes the input:
   Uses scikit-learn's cosine_similarity function to measure the cosine of the angle
   between vectors, guarding against empty or zero-norm vectors and clamping values to [0.0, 1.0].
4. What output it returns:
   A NumPy 1D array of similarity scores (floats in [0.0, 1.0]) and formatted percentages.
5. How other modules use it:
   Called by ProjectRecommender to score and rank candidate projects.
"""

from typing import Any, Union

import numpy as np
from sklearn.metrics.pairwise import cosine_similarity


class SimilarityCalculator:
    """Calculates cosine similarity scores and human-readable matching percentages."""

    @staticmethod
    def calculate_cosine_similarity(query_vector: Any, corpus_matrix: Any) -> np.ndarray:
        """Compute cosine similarity between a query vector and each row in corpus_matrix."""
        if query_vector is None or corpus_matrix is None:
            return np.array([], dtype=float)

        if getattr(corpus_matrix, "shape", (0,))[0] == 0:
            return np.array([], dtype=float)

        scores = cosine_similarity(query_vector, corpus_matrix).flatten()
        # Replace any potential NaN values with 0.0 and clamp to valid [0.0, 1.0] bounds.
        scores = np.nan_to_num(scores, nan=0.0, posinf=1.0, neginf=0.0)
        scores = np.clip(scores, 0.0, 1.0)
        return scores

    @staticmethod
    def score_to_percentage(score: Union[float, int, np.floating]) -> float:
        """Convert a [0.0, 1.0] cosine similarity score into a percentage [0.0, 100.0]."""
        numeric = float(score)
        clamped = max(0.0, min(1.0, numeric))
        return round(clamped * 100.0, 2)
