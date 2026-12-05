"""Project Filtering Module.

1. What the module does:
   Filters lists of projects or recommendation results by domain and difficulty level.
2. What input it receives:
   A list of project/recommendation dictionaries along with optional domain and difficulty filters.
3. How it processes the input:
   Normalizes filter inputs (supporting 'All', case-insensitive matching, multiple domains,
   and common shorthand aliases like 'AI' for 'Artificial Intelligence').
4. What output it returns:
   Filtered list of project dictionaries preserving their relative order.
5. How other modules use it:
   Used by ProjectRecommender and Flask API endpoints (/api/filter, /api/recommend).
"""

from typing import Any, Dict, Iterable, List, Optional, Union


DOMAIN_ALIASES = {
    "ai": "artificial intelligence",
    "ml": "machine learning",
    "ds": "data science",
    "ecommerce": "e-commerce",
    "e commerce": "e-commerce",
    "genai": "generative ai",
    "gen ai": "generative ai",
}

VALID_DIFFICULTIES = {"beginner", "intermediate", "advanced"}


class ProjectFilter:
    """Provides domain-based and difficulty-based filtering for projects."""

    @staticmethod
    def _normalize_domain_value(domain: str) -> str:
        """Normalize a domain string and resolve common abbreviations."""
        cleaned = domain.strip().lower()
        return DOMAIN_ALIASES.get(cleaned, cleaned)

    @classmethod
    def filter_by_domain(
        cls,
        projects: List[Dict[str, Any]],
        domain: Optional[Union[str, Iterable[str]]],
    ) -> List[Dict[str, Any]]:
        """Filter projects matching the requested domain or list of domains."""
        if not projects:
            return []
        if domain is None:
            return list(projects)

        if isinstance(domain, str):
            trimmed = domain.strip()
            if not trimmed or trimmed.lower() in ("all", "any", "*"):
                return list(projects)
            requested = [cls._normalize_domain_value(d) for d in trimmed.split(",") if d.strip()]
        else:
            requested = [
                cls._normalize_domain_value(str(d))
                for d in domain
                if str(d).strip() and str(d).strip().lower() not in ("all", "any", "*")
            ]

        if not requested:
            return list(projects)

        filtered: List[Dict[str, Any]] = []
        for project in projects:
            project_domain = cls._normalize_domain_value(str(project.get("domain", "")))
            if project_domain in requested:
                filtered.append(project)
        return filtered

    @classmethod
    def filter_by_difficulty(
        cls,
        projects: List[Dict[str, Any]],
        difficulty: Optional[str],
    ) -> List[Dict[str, Any]]:
        """Filter projects matching the requested difficulty ('Beginner', 'Intermediate', 'Advanced')."""
        if not projects:
            return []
        if difficulty is None:
            return list(projects)

        trimmed = str(difficulty).strip().lower()
        if not trimmed or trimmed in ("all", "any", "*"):
            return list(projects)

        if trimmed not in VALID_DIFFICULTIES:
            raise ValueError(
                f"Invalid difficulty '{difficulty}'. Must be Beginner, Intermediate, Advanced, or All."
            )

        return [
            project
            for project in projects
            if str(project.get("difficulty", "")).strip().lower() == trimmed
        ]

    @classmethod
    def apply_filters(
        cls,
        projects: List[Dict[str, Any]],
        domain: Optional[Union[str, Iterable[str]]] = None,
        difficulty: Optional[str] = None,
    ) -> List[Dict[str, Any]]:
        """Apply both domain and difficulty filters sequentially."""
        result = cls.filter_by_domain(projects, domain)
        result = cls.filter_by_difficulty(result, difficulty)
        return result
