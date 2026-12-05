"""Content-Based Project Recommendation Engine.

1. What the module does:
   Implements TF-IDF vectorization and cosine-similarity content-based filtering
   to rank final-year projects for a given student profile.
2. What input it receives:
   A ProjectDatabase instance, an NLPProcessor instance, a validated student profile,
   optional top_n count, and optional domain/difficulty filters.
3. How it processes the input:
   Preprocesses combined project texts (title, domain, technology stack, description),
   fits a Scikit-learn TfidfVectorizer (unigrams + bigrams), transforms the preprocessed
   student profile into the same vector space, computes cosine similarity scores, ranks
   projects in descending order, applies filters, and returns top-N results.
4. What output it returns:
   Ranked list of recommended project dictionaries enriched with similarity_score,
   matching_percentage, and matched_keywords.
5. How other modules use it:
   Used by Flask routes (/api/recommend, /api/filter, /api/project/<id>) and ReportGenerator.
"""

from typing import Any, Dict, Iterable, List, Optional, Union

from sklearn.feature_extraction.text import TfidfVectorizer

from project_selector.filters import ProjectFilter
from project_selector.nlp_processor import NLPProcessor
from project_selector.project_data import ProjectDatabase
from project_selector.similarity import SimilarityCalculator
from project_selector.student_profile import StudentProfile, StudentProfileError


class ProjectRecommender:
    """Content-based recommendation engine powered by NLTK, TF-IDF, and cosine similarity."""

    def __init__(
        self,
        project_db: Optional[ProjectDatabase] = None,
        nlp_processor: Optional[NLPProcessor] = None,
    ) -> None:
        """Initialize the recommender and build the project TF-IDF index."""
        self.project_db = project_db or ProjectDatabase()
        self.nlp = nlp_processor or NLPProcessor()
        self.similarity_calc = SimilarityCalculator()
        self.vectorizer = TfidfVectorizer(ngram_range=(1, 2), max_features=3000)
        self.projects: List[Dict[str, Any]] = []
        self.processed_project_texts: List[str] = []
        self.project_tfidf_matrix = None
        self.fit()

    def fit(self) -> None:
        """Preprocess all project descriptions and fit the TF-IDF matrix."""
        self.projects = self.project_db.get_all_projects()
        self.processed_project_texts = [
            self.nlp.process_project(project) for project in self.projects
        ]
        if self.processed_project_texts and any(self.processed_project_texts):
            self.project_tfidf_matrix = self.vectorizer.fit_transform(
                self.processed_project_texts
            )
        else:
            self.project_tfidf_matrix = None

    def refresh(self) -> None:
        """Reload project records from the database and rebuild TF-IDF vectors."""
        self.project_db.load_projects()
        self.fit()

    def _validate_top_n(self, top_n: Optional[int]) -> int:
        """Validate requested recommendation count and clamp to available project count."""
        total = len(self.projects)
        if total == 0:
            return 0
        if top_n is None:
            return min(5, total)
        try:
            count = int(top_n)
        except (TypeError, ValueError) as exc:
            raise ValueError("top_n must be a positive integer.") from exc

        if count < 1:
            raise ValueError("top_n must be at least 1.")
        return min(count, total)

    def _find_matched_keywords(
        self, student_text: str, project_text: str, limit: int = 6
    ) -> List[str]:
        """Identify overlapping processed keywords between student profile and project."""
        student_tokens = set(student_text.split())
        project_tokens = project_text.split()
        seen = set()
        matches: List[str] = []
        for token in project_tokens:
            if token in student_tokens and token not in seen:
                seen.add(token)
                matches.append(token)
                if len(matches) >= limit:
                    break
        return matches

    def recommend(
        self,
        student_profile: Union[StudentProfile, Dict[str, Any]],
        top_n: int = 5,
        domain: Optional[Union[str, Iterable[str]]] = None,
        difficulty: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Generate ranked top-N project recommendations for the given student profile."""
        if isinstance(student_profile, StudentProfile):
            profile_dict = student_profile.to_dict()
        elif isinstance(student_profile, dict):
            validated = StudentProfile.from_dict(student_profile)
            profile_dict = validated.to_dict()
        else:
            raise StudentProfileError("Invalid student profile provided.")

        count = self._validate_top_n(top_n)
        if count == 0 or self.project_tfidf_matrix is None:
            return []

        processed_student_text = self.nlp.process_student_profile(profile_dict)
        if not processed_student_text:
            raise StudentProfileError(
                "Student profile contains no searchable keywords after preprocessing."
            )

        student_vector = self.vectorizer.transform([processed_student_text])
        raw_scores = self.similarity_calc.calculate_cosine_similarity(
            student_vector, self.project_tfidf_matrix
        )

        scored_projects: List[Dict[str, Any]] = []
        for idx, project in enumerate(self.projects):
            score = float(raw_scores[idx]) if idx < len(raw_scores) else 0.0
            enriched = dict(project)
            enriched["similarity_score"] = round(score, 4)
            enriched["matching_percentage"] = self.similarity_calc.score_to_percentage(score)
            enriched["matched_keywords"] = self._find_matched_keywords(
                processed_student_text, self.processed_project_texts[idx]
            )
            scored_projects.append(enriched)

        # Sort in descending order by similarity score, using project_id as deterministic tie-breaker.
        scored_projects.sort(
            key=lambda item: (-item["similarity_score"], item["project_id"])
        )

        # Apply optional domain and difficulty filters.
        filtered = ProjectFilter.apply_filters(
            scored_projects, domain=domain, difficulty=difficulty
        )

        results = filtered[:count]
        for rank, item in enumerate(results, start=1):
            item["rank"] = rank
        return results

    def score_single_project(
        self,
        project_id: str,
        student_profile: Optional[Union[StudentProfile, Dict[str, Any]]] = None,
    ) -> Optional[Dict[str, Any]]:
        """Return project details, optionally including similarity score for a student."""
        project = self.project_db.get_project_by_id(project_id)
        if project is None:
            return None

        enriched = dict(project)
        enriched["keywords"] = self.nlp.extract_keywords(
            self.nlp.process_project(project), top_k=10
        )

        if student_profile is not None:
            all_ranked = self.recommend(
                student_profile, top_n=len(self.projects)
            )
            for item in all_ranked:
                if item["project_id"] == enriched["project_id"]:
                    enriched["similarity_score"] = item["similarity_score"]
                    enriched["matching_percentage"] = item["matching_percentage"]
                    enriched["matched_keywords"] = item["matched_keywords"]
                    break
        return enriched
