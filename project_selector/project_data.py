"""Project Database Management Module.

1. What the module does:
   Loads, validates, stores, and queries final-year project topics from a JSON file
   and exposes them as Python dictionaries and Pandas DataFrames.
2. What input it receives:
   Path to the projects JSON file (default: data/projects.json), project IDs for lookup,
   or new project dictionaries when adding projects.
3. How it processes the input:
   Safely reads JSON data, validates required project fields, handles missing or corrupted
   JSON files with clear exceptions, and builds a Pandas DataFrame for downstream analysis.
4. What output it returns:
   Lists of project dictionaries, single project dictionaries, unique domain/difficulty lists,
   and Pandas DataFrames.
5. How other modules use it:
   Used by ProjectRecommender, ProjectFilter, ProjectAnalytics, and Flask API routes.
"""

import json
from pathlib import Path
from typing import Any, Dict, List, Optional

import pandas as pd


class ProjectDataError(Exception):
    """Raised when project data is missing, corrupted, or fails validation."""


REQUIRED_PROJECT_FIELDS = (
    "project_id",
    "title",
    "domain",
    "technology_stack",
    "difficulty",
    "estimated_duration",
    "description",
)

VALID_DIFFICULTIES = ("Beginner", "Intermediate", "Advanced")


class ProjectDatabase:
    """Manages final-year project topics backed by a JSON file and Pandas DataFrame."""

    def __init__(self, json_path: Optional[str] = None) -> None:
        """Initialize the project database from the given JSON path."""
        base_dir = Path(__file__).resolve().parent.parent
        self.json_path = Path(json_path) if json_path else base_dir / "data" / "projects.json"
        self.projects: List[Dict[str, Any]] = []
        self.dataframe: pd.DataFrame = pd.DataFrame()
        self.load_projects()

    def load_projects(self) -> List[Dict[str, Any]]:
        """Load and validate projects from the JSON file into memory and a DataFrame."""
        if not self.json_path.exists():
            raise ProjectDataError(f"Project database file not found: {self.json_path}")

        try:
            with self.json_path.open("r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except json.JSONDecodeError as exc:
            raise ProjectDataError(
                f"Corrupted JSON in project database ({self.json_path}): {exc}"
            ) from exc
        except OSError as exc:
            raise ProjectDataError(
                f"Unable to read project database ({self.json_path}): {exc}"
            ) from exc

        if not isinstance(raw_data, list):
            raise ProjectDataError("Project database JSON must contain a list of projects.")

        validated_projects: List[Dict[str, Any]] = []
        for index, item in enumerate(raw_data):
            validated_projects.append(self._validate_project_dict(item, index=index))

        self.projects = validated_projects
        self.dataframe = pd.DataFrame(self.projects)
        return self.projects

    def _validate_project_dict(
        self, project: Any, index: Optional[int] = None
    ) -> Dict[str, Any]:
        """Validate a single project record and normalize its fields."""
        location = f" at index {index}" if index is not None else ""
        if not isinstance(project, dict):
            raise ProjectDataError(f"Project entry{location} must be a JSON object.")

        for field in REQUIRED_PROJECT_FIELDS:
            if field not in project or project[field] in (None, "", []):
                raise ProjectDataError(
                    f"Project entry{location} is missing required field '{field}'."
                )

        tech_stack = project["technology_stack"]
        if isinstance(tech_stack, str):
            tech_stack = [item.strip() for item in tech_stack.split(",") if item.strip()]
        elif isinstance(tech_stack, list):
            tech_stack = [str(item).strip() for item in tech_stack if str(item).strip()]
        else:
            raise ProjectDataError(
                f"Project '{project['project_id']}' technology_stack must be a list or string."
            )

        if not tech_stack:
            raise ProjectDataError(
                f"Project '{project['project_id']}' must include at least one technology."
            )

        difficulty = str(project["difficulty"]).strip().title()
        if difficulty not in VALID_DIFFICULTIES:
            raise ProjectDataError(
                f"Project '{project['project_id']}' has invalid difficulty '{difficulty}'. "
                f"Allowed values: {', '.join(VALID_DIFFICULTIES)}."
            )

        return {
            "project_id": str(project["project_id"]).strip().upper(),
            "title": str(project["title"]).strip(),
            "domain": str(project["domain"]).strip(),
            "technology_stack": tech_stack,
            "difficulty": difficulty,
            "estimated_duration": str(project["estimated_duration"]).strip(),
            "description": str(project["description"]).strip(),
        }

    def get_all_projects(self) -> List[Dict[str, Any]]:
        """Return a copy of all available project dictionaries."""
        return [dict(project) for project in self.projects]

    def get_dataframe(self) -> pd.DataFrame:
        """Return a copy of the projects Pandas DataFrame."""
        return self.dataframe.copy()

    def get_project_by_id(self, project_id: str) -> Optional[Dict[str, Any]]:
        """Find and return a single project by its project_id, or None if not found."""
        if not project_id or not isinstance(project_id, str):
            return None
        target = project_id.strip().upper()
        for project in self.projects:
            if project["project_id"].upper() == target:
                return dict(project)
        return None

    def get_domains(self) -> List[str]:
        """Return a sorted list of unique project domains."""
        domains = {project["domain"] for project in self.projects}
        return sorted(domains)

    def get_difficulties(self) -> List[str]:
        """Return the ordered list of supported difficulty levels."""
        return list(VALID_DIFFICULTIES)

    def _generate_next_id(self) -> str:
        """Generate the next sequential PRJ### identifier."""
        max_num = 0
        for project in self.projects:
            pid = project["project_id"].upper()
            if pid.startswith("PRJ") and pid[3:].isdigit():
                max_num = max(max_num, int(pid[3:]))
        return f"PRJ{max_num + 1:03d}"

    def add_project(self, project_data: Dict[str, Any], save: bool = True) -> Dict[str, Any]:
        """Validate and add a new project topic to the database."""
        if not isinstance(project_data, dict):
            raise ProjectDataError("New project payload must be a JSON object.")

        candidate = dict(project_data)
        if not candidate.get("project_id"):
            candidate["project_id"] = self._generate_next_id()

        validated = self._validate_project_dict(candidate)

        if self.get_project_by_id(validated["project_id"]) is not None:
            raise ProjectDataError(
                f"Project ID '{validated['project_id']}' already exists."
            )

        self.projects.append(validated)
        self.dataframe = pd.DataFrame(self.projects)

        if save:
            self.save_projects()

        return dict(validated)

    def save_projects(self) -> None:
        """Persist the current project list to the JSON file safely."""
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        with self.json_path.open("w", encoding="utf-8") as file:
            json.dump(self.projects, file, indent=2, ensure_ascii=False)
