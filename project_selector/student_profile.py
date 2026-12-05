"""Student Profile Management Module.

1. What the module does:
   Creates, validates, converts, and persists student profiles stored in JSON format.
2. What input it receives:
   Raw student profile dictionaries from web forms or API calls, or student IDs for lookup.
3. How it processes the input:
   Normalizes comma-separated or list fields (skills, domains, technologies), validates
   required academic and preference fields, and builds combined profile text for NLP.
4. What output it returns:
   Validated StudentProfile objects, profile dictionaries, combined NLP profile strings,
   and saved JSON records.
5. How other modules use it:
   Used by ProjectRecommender to match student profiles against projects, by ReportGenerator
   to populate student sections, and by Flask routes for /api/student and /api/recommend.
"""

from dataclasses import asdict, dataclass, field
import json
from pathlib import Path
import re
from typing import Any, Dict, List, Optional


class StudentProfileError(Exception):
    """Raised when a student profile is invalid, empty, or storage cannot be read."""


VALID_EXPERIENCE_LEVELS = ("Beginner", "Intermediate", "Advanced")


def normalize_list_field(value: Any) -> List[str]:
    """Convert a string (comma/semicolon separated) or list into a clean unique list."""
    if value is None:
        return []

    raw_items: List[str] = []
    if isinstance(value, str):
        raw_items = [item.strip() for item in re.split(r"[,;\n]+", value) if item.strip()]
    elif isinstance(value, (list, tuple, set)):
        for entry in value:
            text = str(entry).strip()
            if text:
                raw_items.append(text)
    else:
        text = str(value).strip()
        if text:
            raw_items = [text]

    seen = set()
    unique_items: List[str] = []
    for item in raw_items:
        lowered = item.lower()
        if lowered not in seen:
            seen.add(lowered)
            unique_items.append(item)
    return unique_items


@dataclass
class StudentProfile:
    """Represents a validated student profile for project recommendation."""

    student_id: str
    name: str
    department: str
    academic_year: str
    domain_interest: List[str] = field(default_factory=list)
    technical_skills: List[str] = field(default_factory=list)
    preferred_technologies: List[str] = field(default_factory=list)
    personal_interests: str = ""
    experience_level: str = "Beginner"

    def to_dict(self) -> Dict[str, Any]:
        """Return the student profile as a plain JSON-serializable dictionary."""
        return asdict(self)

    def to_nlp_text(self) -> str:
        """Combine student interests, skills, and technologies into one descriptive string."""
        parts: List[str] = []
        if self.domain_interest:
            parts.append(" ".join(self.domain_interest))
            # Repeat primary domain interests lightly so domain alignment carries clear signal.
            parts.append(" ".join(self.domain_interest))
        if self.technical_skills:
            parts.append(" ".join(self.technical_skills))
        if self.preferred_technologies:
            parts.append(" ".join(self.preferred_technologies))
        if self.personal_interests:
            parts.append(self.personal_interests)
        if self.department:
            parts.append(self.department)
        return " ".join(parts).strip()

    @classmethod
    def from_dict(
        cls, data: Any, default_student_id: Optional[str] = None
    ) -> "StudentProfile":
        """Validate a raw dictionary and construct a StudentProfile instance."""
        if not isinstance(data, dict) or not data:
            raise StudentProfileError("Student profile cannot be empty.")

        raw_id = str(data.get("student_id") or default_student_id or "").strip().upper()
        if not raw_id:
            raise StudentProfileError("Student ID is required.")
        if not re.match(r"^[A-Z0-9_-]{3,24}$", raw_id):
            raise StudentProfileError(
                "Invalid student ID format. Use 3-24 alphanumeric characters, '-' or '_'."
            )

        name = str(data.get("name") or "").strip()
        if len(name) < 2:
            raise StudentProfileError("Student name is required (at least 2 characters).")

        department = str(data.get("department") or "").strip()
        if not department:
            raise StudentProfileError("Academic department is required.")

        academic_year = str(data.get("academic_year") or "").strip()
        if not academic_year:
            raise StudentProfileError("Academic year is required.")

        experience_level = str(data.get("experience_level") or "").strip().title()
        if experience_level not in VALID_EXPERIENCE_LEVELS:
            raise StudentProfileError(
                f"Experience level must be one of: {', '.join(VALID_EXPERIENCE_LEVELS)}."
            )

        domain_interest = normalize_list_field(data.get("domain_interest"))
        technical_skills = normalize_list_field(data.get("technical_skills"))
        preferred_technologies = normalize_list_field(data.get("preferred_technologies"))

        raw_personal = data.get("personal_interests", "")
        if isinstance(raw_personal, list):
            personal_interests = ", ".join(str(x).strip() for x in raw_personal if str(x).strip())
        else:
            personal_interests = str(raw_personal or "").strip()

        has_signal = any(
            [domain_interest, technical_skills, preferred_technologies, personal_interests]
        )
        if not has_signal:
            raise StudentProfileError(
                "Please provide at least one domain interest, technical skill, "
                "preferred technology, or personal interest."
            )

        return cls(
            student_id=raw_id,
            name=name,
            department=department,
            academic_year=academic_year,
            domain_interest=domain_interest,
            technical_skills=technical_skills,
            preferred_technologies=preferred_technologies,
            personal_interests=personal_interests,
            experience_level=experience_level,
        )


class StudentProfileManager:
    """Loads, validates, queries, and saves student profiles in data/students.json."""

    def __init__(self, json_path: Optional[str] = None) -> None:
        """Initialize the manager and load existing student profiles."""
        base_dir = Path(__file__).resolve().parent.parent
        self.json_path = Path(json_path) if json_path else base_dir / "data" / "students.json"
        self.students: List[Dict[str, Any]] = []
        self.load_students()

    def load_students(self) -> List[Dict[str, Any]]:
        """Load student profiles from the JSON file, handling missing or corrupted files."""
        if not self.json_path.exists():
            self.students = []
            return self.students

        try:
            with self.json_path.open("r", encoding="utf-8") as file:
                raw_data = json.load(file)
        except json.JSONDecodeError as exc:
            raise StudentProfileError(
                f"Corrupted JSON in student profiles ({self.json_path}): {exc}"
            ) from exc
        except OSError as exc:
            raise StudentProfileError(
                f"Unable to read student profiles ({self.json_path}): {exc}"
            ) from exc

        if not isinstance(raw_data, list):
            raise StudentProfileError("Student profiles JSON must contain a list.")

        validated: List[Dict[str, Any]] = []
        for record in raw_data:
            profile = StudentProfile.from_dict(record)
            validated.append(profile.to_dict())

        self.students = validated
        return self.students

    def get_all_students(self) -> List[Dict[str, Any]]:
        """Return all stored student profile dictionaries."""
        return [dict(student) for student in self.students]

    def get_student_by_id(self, student_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a student profile by student_id, or None if not found."""
        if not student_id or not isinstance(student_id, str):
            return None
        target = student_id.strip().upper()
        if not re.match(r"^[A-Z0-9_-]{3,24}$", target):
            return None
        for student in self.students:
            if student["student_id"].upper() == target:
                return dict(student)
        return None

    def _generate_student_id(self) -> str:
        """Generate a unique student ID when none is supplied."""
        existing_ids = {s["student_id"].upper() for s in self.students}
        number = 15106
        while f"DAS{number:06d}" in existing_ids:
            number += 1
        return f"DAS{number:06d}"

    def save_profile(self, data: Dict[str, Any], persist: bool = True) -> StudentProfile:
        """Validate and store (insert or update) a student profile."""
        if not isinstance(data, dict) or not data:
            raise StudentProfileError("Student profile payload cannot be empty.")

        candidate = dict(data)
        if not str(candidate.get("student_id") or "").strip():
            candidate["student_id"] = self._generate_student_id()

        profile = StudentProfile.from_dict(candidate)
        profile_dict = profile.to_dict()

        updated = False
        for idx, existing in enumerate(self.students):
            if existing["student_id"].upper() == profile.student_id.upper():
                self.students[idx] = profile_dict
                updated = True
                break

        if not updated:
            self.students.append(profile_dict)

        if persist:
            self._write_students_file()

        return profile

    def _write_students_file(self) -> None:
        """Write student profiles safely to the JSON file."""
        self.json_path.parent.mkdir(parents=True, exist_ok=True)
        with self.json_path.open("w", encoding="utf-8") as file:
            json.dump(self.students, file, indent=2, ensure_ascii=False)
