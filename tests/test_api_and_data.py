"""Integration tests for JSON storage, ReportGenerator, and Flask API endpoints."""

import json
from pathlib import Path
import tempfile
import unittest

from app import create_app
from project_selector.project_data import ProjectDataError, ProjectDatabase
from project_selector.report_generator import ReportGenerator
from project_selector.student_profile import StudentProfileManager


class TestDataAndFlaskAPI(unittest.TestCase):
    """Covers database loading, corrupted JSON handling, reports, and all Flask API routes."""

    def setUp(self) -> None:
        self.temp_dir = tempfile.TemporaryDirectory()
        base_path = Path(self.temp_dir.name)
        repo_data = Path(__file__).resolve().parent.parent / "data"

        self.projects_file = base_path / "projects.json"
        self.students_file = base_path / "students.json"
        self.reports_dir = base_path / "reports"

        self.projects_file.write_text(
            (repo_data / "projects.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )
        self.students_file.write_text(
            (repo_data / "students.json").read_text(encoding="utf-8"),
            encoding="utf-8",
        )

        self.app = create_app(
            {
                "TESTING": True,
                "PROJECTS_JSON_PATH": str(self.projects_file),
                "STUDENTS_JSON_PATH": str(self.students_file),
                "REPORTS_DIR": str(self.reports_dir),
            }
        )
        self.client = self.app.test_client()

    def tearDown(self) -> None:
        self.temp_dir.cleanup()

    def test_missing_or_corrupted_json_handling(self) -> None:
        missing = Path(self.temp_dir.name) / "nonexistent.json"
        with self.assertRaises(ProjectDataError):
            ProjectDatabase(json_path=str(missing))

        corrupted = Path(self.temp_dir.name) / "bad.json"
        corrupted.write_text("{not valid json", encoding="utf-8")
        with self.assertRaises(ProjectDataError):
            ProjectDatabase(json_path=str(corrupted))

    def test_student_profile_loading_and_invalid_id(self) -> None:
        mgr = StudentProfileManager(json_path=str(self.students_file))
        self.assertGreaterEqual(len(mgr.get_all_students()), 1)
        self.assertIsNotNone(mgr.get_student_by_id("DAS015103"))
        self.assertIsNone(mgr.get_student_by_id("INVALID_9999"))

    def test_api_projects_and_domains(self) -> None:
        res_projects = self.client.get("/api/projects")
        self.assertEqual(res_projects.status_code, 200)
        data = res_projects.get_json()
        self.assertGreaterEqual(data["count"], 15)

        res_domains = self.client.get("/api/domains")
        self.assertEqual(res_domains.status_code, 200)
        self.assertIn("Healthcare", res_domains.get_json()["domains"])

    def test_api_student_invalid_and_create(self) -> None:
        res_not_found = self.client.get("/api/student/DOES_NOT_EXIST")
        self.assertEqual(res_not_found.status_code, 404)

        res_empty = self.client.post("/api/student", json={})
        self.assertEqual(res_empty.status_code, 400)

        new_student = {
            "student_id": "DAS099001",
            "name": "Meera Kapoor",
            "department": "Computer Science",
            "academic_year": "Final Year",
            "domain_interest": ["Finance"],
            "technical_skills": ["Python", "Fraud Detection"],
            "preferred_technologies": ["Pandas", "Scikit-learn"],
            "experience_level": "Intermediate",
        }
        res_create = self.client.post("/api/student", json=new_student)
        self.assertEqual(res_create.status_code, 201)
        self.assertEqual(res_create.get_json()["student"]["student_id"], "DAS099001")

    def test_api_recommend_filter_project_and_report_download(self) -> None:
        # 1. Recommend by saved student ID
        res_rec = self.client.post(
            "/api/recommend",
            json={"student_id": "DAS015103", "top_n": 5},
        )
        self.assertEqual(res_rec.status_code, 200)
        rec_data = res_rec.get_json()
        self.assertEqual(rec_data["count"], 5)

        # 2. Filter endpoint
        res_filter = self.client.post(
            "/api/filter",
            json={
                "recommendations": rec_data["recommendations"],
                "difficulty": "Beginner",
            },
        )
        self.assertEqual(res_filter.status_code, 200)

        # 3. Single project details endpoint
        res_proj = self.client.get("/api/project/PRJ001?student_id=DAS015103")
        self.assertEqual(res_proj.status_code, 200)
        self.assertEqual(res_proj.get_json()["project"]["project_id"], "PRJ001")

        res_bad_proj = self.client.get("/api/project/PRJ999")
        self.assertEqual(res_bad_proj.status_code, 404)

        # 4. Report generation + downloads (PDF, CSV, JSON, TXT)
        res_rpt = self.client.post(
            "/api/report",
            json={
                "student": rec_data["student"],
                "recommendations": rec_data["recommendations"],
            },
        )
        self.assertEqual(res_rpt.status_code, 201)
        report_id = res_rpt.get_json()["report"]["report_id"]

        for fmt in ("pdf", "csv", "json", "txt"):
            res_dl = self.client.get(f"/api/report/download?report_id={report_id}&format={fmt}")
            self.assertEqual(res_dl.status_code, 200)
            self.assertGreater(len(res_dl.data), 10)

    def test_pages_and_charts_render(self) -> None:
        for route in ("/", "/dashboard", "/recommendations", "/project/PRJ001"):
            resp = self.client.get(route)
            self.assertEqual(resp.status_code, 200)

        for chart in ("domains", "difficulty", "technologies", "similarity"):
            resp = self.client.get(f"/api/charts/{chart}.png")
            self.assertEqual(resp.status_code, 200)
            self.assertEqual(resp.mimetype, "image/png")

    def test_report_generator_formats(self) -> None:
        gen = ReportGenerator(reports_dir=str(self.reports_dir))
        student = {
            "student_id": "DAS015103",
            "name": "Aarav Sharma",
            "department": "CSE",
            "academic_year": "Final Year",
            "experience_level": "Intermediate",
            "domain_interest": ["Healthcare"],
            "technical_skills": ["Python", "NLP"],
            "preferred_technologies": ["NLTK", "Flask"],
            "personal_interests": "Chatbots",
        }
        recs = [
            {
                "project_id": "PRJ001",
                "title": "AI-Powered Mental Health Chatbot",
                "domain": "Healthcare",
                "difficulty": "Intermediate",
                "estimated_duration": "12 weeks",
                "similarity_score": 0.65,
                "matching_percentage": 65.0,
                "technology_stack": ["Python", "NLTK", "Flask"],
                "description": "Empathetic mental health chatbot.",
            }
        ]
        report = gen.create_report(student, recs, save_files=True)
        self.assertIn("AI-Powered Mental Health Chatbot", report["text_summary"])
        parsed_json = json.loads(gen.export_json_bytes(report).decode("utf-8"))
        self.assertEqual(parsed_json["report_id"], report["report_id"])
        self.assertTrue(gen.export_pdf_bytes(report).startswith(b"%PDF"))


if __name__ == "__main__":
    unittest.main()
