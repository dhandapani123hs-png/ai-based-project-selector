"""Recommendation Report Generator & Exporter Module.

1. What the module does:
   Generates structured recommendation reports containing student details, ranked
   recommendations, similarity scores, guidance, and next steps, and exports them
   as TXT, JSON, CSV, and PDF files.
2. What input it receives:
   A student profile dictionary, a list of recommended project dictionaries, and an
   optional output format ('txt', 'json', 'csv', 'pdf').
3. How it processes the input:
   Synthesizes tailored selection advice and step-by-step milestones based on the
   student's experience level and top project matches, saves report artifacts to reports/,
   and converts content into the requested export format.
4. What output it returns:
   Report metadata dictionaries, formatted plain-text reports, and file paths / byte buffers.
5. How other modules use it:
   Used by Flask routes /api/report and /api/report/download.
"""

import csv
from datetime import datetime
import io
import json
from pathlib import Path
from typing import Any, Dict, List, Optional
import uuid


class ReportGenerator:
    """Builds and exports AI Final Year Project Selector recommendation reports."""

    def __init__(self, reports_dir: Optional[str] = None) -> None:
        """Initialize the report generator with a directory for saved reports."""
        base_dir = Path(__file__).resolve().parent.parent
        self.reports_dir = Path(reports_dir) if reports_dir else base_dir / "reports"
        self.reports_dir.mkdir(parents=True, exist_ok=True)
        self._report_cache: Dict[str, Dict[str, Any]] = {}

    @staticmethod
    def _build_suggestions(
        student: Dict[str, Any], recommendations: List[Dict[str, Any]]
    ) -> List[str]:
        """Generate practical project-selection advice based on profile and scores."""
        suggestions: List[str] = []
        exp_level = str(student.get("experience_level", "Beginner")).strip().title()

        if recommendations:
            top = recommendations[0]
            suggestions.append(
                f"Top match '{top['title']}' ({top['matching_percentage']}% match) aligns "
                f"closely with your skills and domain focus in {top['domain']}."
            )
            if top.get("difficulty") == "Advanced" and exp_level == "Beginner":
                suggestions.append(
                    "Because your top match is marked Advanced and your current experience is "
                    "Beginner, consider starting with an Intermediate/Beginner project or scoping "
                    "a simplified prototype first."
                )
            elif top.get("difficulty") == exp_level:
                suggestions.append(
                    f"The difficulty level ({top['difficulty']}) matches your {exp_level} "
                    "experience level well for a final-year timeline."
                )

        if len(recommendations) >= 2:
            diff = abs(
                recommendations[0].get("matching_percentage", 0)
                - recommendations[1].get("matching_percentage", 0)
            )
            if diff < 5.0:
                suggestions.append(
                    "Your top two recommendations have very close similarity scores; use the "
                    "Project Comparison view to weigh estimated duration and required stack."
                )

        suggestions.append(
            "Verify dataset availability (e.g., Kaggle, UCI ML Repository, or synthetic telemetry) "
            "with your faculty advisor before locking in your final topic."
        )
        return suggestions

    @staticmethod
    def _build_next_steps(recommendations: List[Dict[str, Any]]) -> List[str]:
        """Provide an actionable final-year execution roadmap."""
        top_title = recommendations[0]["title"] if recommendations else "your selected project"
        top_stack = (
            ", ".join(recommendations[0].get("technology_stack", [])[:4])
            if recommendations
            else "Python and Scikit-learn"
        )
        return [
            f"1. Shortlist 2-3 candidate topics starting with '{top_title}' and review their scope.",
            "2. Perform a literature survey (5-8 recent papers or open-source benchmarks).",
            f"3. Set up your Python virtual environment and experiment with core tools ({top_stack}).",
            "4. Acquire and clean a public dataset, then build a baseline MVP within 2-3 weeks.",
            "5. Evaluate model metrics, add the web interface/API, document results, and prepare your demo.",
        ]

    def create_report(
        self,
        student: Dict[str, Any],
        recommendations: List[Dict[str, Any]],
        save_files: bool = True,
    ) -> Dict[str, Any]:
        """Build a complete structured recommendation report and optionally save JSON/TXT copies."""
        if not isinstance(student, dict) or not student:
            raise ValueError("Student profile is required to generate a report.")
        if not recommendations:
            raise ValueError("At least one recommended project is required to generate a report.")

        report_id = f"RPT-{datetime.now().strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:6].upper()}"
        generated_at = datetime.now().strftime("%Y-%m-%d %H:%M:%S")

        suggestions = self._build_suggestions(student, recommendations)
        next_steps = self._build_next_steps(recommendations)

        report_data: Dict[str, Any] = {
            "report_id": report_id,
            "generated_at": generated_at,
            "application": "AI Final Year Project Selector",
            "task_id": "AI-PR-001",
            "organization": "Data Alcott Systems",
            "student": {
                "student_id": student.get("student_id", "N/A"),
                "name": student.get("name", "N/A"),
                "department": student.get("department", "N/A"),
                "academic_year": student.get("academic_year", "N/A"),
                "experience_level": student.get("experience_level", "N/A"),
                "domain_interest": student.get("domain_interest", []),
                "technical_skills": student.get("technical_skills", []),
                "preferred_technologies": student.get("preferred_technologies", []),
                "personal_interests": student.get("personal_interests", ""),
            },
            "total_recommendations": len(recommendations),
            "recommendations": recommendations,
            "suggestions": suggestions,
            "recommended_next_steps": next_steps,
        }

        report_data["text_summary"] = self.format_as_text(report_data)
        self._report_cache[report_id] = report_data

        if save_files:
            json_file = self.reports_dir / f"{report_id}.json"
            txt_file = self.reports_dir / f"{report_id}.txt"
            with json_file.open("w", encoding="utf-8") as f:
                json.dump(report_data, f, indent=2, ensure_ascii=False)
            with txt_file.open("w", encoding="utf-8") as f:
                f.write(report_data["text_summary"])
            report_data["saved_json_path"] = str(json_file)
            report_data["saved_txt_path"] = str(txt_file)

        return report_data

    def get_report(self, report_id: str) -> Optional[Dict[str, Any]]:
        """Retrieve a generated report from cache or disk by report_id."""
        if not report_id:
            return None
        if report_id in self._report_cache:
            return self._report_cache[report_id]

        safe_name = "".join(ch for ch in report_id if ch.isalnum() or ch in ("-", "_"))
        json_path = self.reports_dir / f"{safe_name}.json"
        if json_path.exists():
            with json_path.open("r", encoding="utf-8") as file:
                data = json.load(file)
                self._report_cache[report_id] = data
                return data
        return None

    @staticmethod
    def format_as_text(report: Dict[str, Any]) -> str:
        """Render a structured report dictionary into a clean, readable plain-text document."""
        student = report["student"]
        lines = [
            "======================================================================",
            "              AI FINAL YEAR PROJECT SELECTOR - REPORT                 ",
            "        Data Alcott Systems | Task ID: AI-PR-001                      ",
            "======================================================================",
            f"Report ID    : {report['report_id']}",
            f"Generated At : {report['generated_at']}",
            "",
            "--- STUDENT PROFILE --------------------------------------------------",
            f"Student ID             : {student['student_id']}",
            f"Name                   : {student['name']}",
            f"Department             : {student['department']}",
            f"Academic Year          : {student['academic_year']}",
            f"Experience Level       : {student['experience_level']}",
            f"Domain Interests       : {', '.join(student['domain_interest']) or 'None specified'}",
            f"Technical Skills       : {', '.join(student['technical_skills']) or 'None specified'}",
            f"Preferred Technologies : {', '.join(student['preferred_technologies']) or 'None specified'}",
            f"Personal Interests     : {student['personal_interests'] or 'None specified'}",
            "",
            f"--- TOP {report['total_recommendations']} RECOMMENDED PROJECTS ---------------------------------",
        ]

        for idx, rec in enumerate(report["recommendations"], start=1):
            stack = ", ".join(rec.get("technology_stack", []))
            lines.extend(
                [
                    f"\n{idx}. [{rec['project_id']}] {rec['title']}",
                    f"   Domain              : {rec['domain']}",
                    f"   Difficulty          : {rec['difficulty']} | Duration: {rec['estimated_duration']}",
                    f"   Similarity Score    : {rec['similarity_score']:.4f} ({rec['matching_percentage']:.2f}%)",
                    f"   Technology Stack    : {stack}",
                    f"   Description         : {rec['description']}",
                ]
            )

        lines.append("\n--- SUGGESTIONS FOR CHOOSING A PROJECT -------------------------------")
        for suggestion in report["suggestions"]:
            lines.append(f"- {suggestion}")

        lines.append("\n--- RECOMMENDED NEXT STEPS -------------------------------------------")
        for step in report["recommended_next_steps"]:
            lines.append(step)

        lines.append("\n======================================================================")
        return "\n".join(lines)

    @staticmethod
    def export_csv_bytes(report: Dict[str, Any]) -> bytes:
        """Export recommendations from a report into UTF-8 CSV bytes."""
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(
            [
                "Rank",
                "Project ID",
                "Title",
                "Domain",
                "Difficulty",
                "Estimated Duration",
                "Similarity Score",
                "Matching Percentage (%)",
                "Technology Stack",
                "Description",
            ]
        )
        for idx, rec in enumerate(report["recommendations"], start=1):
            writer.writerow(
                [
                    idx,
                    rec.get("project_id", ""),
                    rec.get("title", ""),
                    rec.get("domain", ""),
                    rec.get("difficulty", ""),
                    rec.get("estimated_duration", ""),
                    rec.get("similarity_score", 0.0),
                    rec.get("matching_percentage", 0.0),
                    ", ".join(rec.get("technology_stack", [])),
                    rec.get("description", ""),
                ]
            )
        return buffer.getvalue().encode("utf-8")

    @staticmethod
    def export_json_bytes(report: Dict[str, Any]) -> bytes:
        """Export full report dictionary as formatted UTF-8 JSON bytes."""
        return json.dumps(report, indent=2, ensure_ascii=False).encode("utf-8")

    @staticmethod
    def _ascii_safe(text: str) -> str:
        """Normalize text for PDF Latin-1 compatibility."""
        return str(text).encode("latin-1", "replace").decode("latin-1")

    @classmethod
    def export_pdf_bytes(cls, report: Dict[str, Any]) -> bytes:
        """Export report to PDF bytes using fpdf2, with a built-in pure-Python fallback."""
        try:
            from fpdf import FPDF

            pdf = FPDF()
            pdf.set_auto_page_break(auto=True, margin=15)
            pdf.add_page()

            pdf.set_font("Helvetica", "B", 16)
            pdf.cell(0, 10, cls._ascii_safe("AI Final Year Project Selector - Report"), new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10)
            pdf.cell(
                0,
                6,
                cls._ascii_safe(
                    f"Report ID: {report['report_id']}  |  Generated: {report['generated_at']}  |  Data Alcott Systems"
                ),
                new_x="LMARGIN",
                new_y="NEXT",
            )
            pdf.ln(4)

            student = report["student"]
            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, "Student Profile", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 10)
            profile_lines = [
                f"Student: {student['name']} ({student['student_id']}) - {student['department']} ({student['academic_year']})",
                f"Experience Level: {student['experience_level']}",
                f"Domains: {', '.join(student['domain_interest']) or 'N/A'}",
                f"Skills: {', '.join(student['technical_skills']) or 'N/A'}",
                f"Preferred Tech: {', '.join(student['preferred_technologies']) or 'N/A'}",
            ]
            for line in profile_lines:
                pdf.multi_cell(0, 5.5, cls._ascii_safe(line))
            pdf.ln(3)

            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, f"Top {report['total_recommendations']} Recommended Projects", new_x="LMARGIN", new_y="NEXT")
            for idx, rec in enumerate(report["recommendations"], start=1):
                pdf.set_font("Helvetica", "B", 10.5)
                pdf.multi_cell(
                    0,
                    6,
                    cls._ascii_safe(
                        f"{idx}. [{rec['project_id']}] {rec['title']} - {rec['matching_percentage']:.2f}% match"
                    ),
                )
                pdf.set_font("Helvetica", "", 9.5)
                pdf.multi_cell(
                    0,
                    5,
                    cls._ascii_safe(
                        f"Domain: {rec['domain']} | Difficulty: {rec['difficulty']} | Duration: {rec['estimated_duration']} | Similarity: {rec['similarity_score']:.4f}"
                    ),
                )
                pdf.multi_cell(
                    0,
                    5,
                    cls._ascii_safe(f"Tech Stack: {', '.join(rec.get('technology_stack', []))}"),
                )
                pdf.multi_cell(0, 5, cls._ascii_safe(f"Description: {rec['description']}"))
                pdf.ln(2)

            pdf.set_font("Helvetica", "B", 12)
            pdf.cell(0, 8, "Suggestions & Recommended Next Steps", new_x="LMARGIN", new_y="NEXT")
            pdf.set_font("Helvetica", "", 9.5)
            for item in report["suggestions"] + report["recommended_next_steps"]:
                pdf.multi_cell(0, 5, cls._ascii_safe(f"- {item}"))

            raw = pdf.output()
            if isinstance(raw, (bytes, bytearray)):
                return bytes(raw)
            return str(raw).encode("latin-1")
        except Exception:
            return cls._minimal_pdf_fallback(cls.format_as_text(report))

    @staticmethod
    def _minimal_pdf_fallback(text: str) -> bytes:
        """Generate a valid minimal single/multi-line PDF if fpdf2 is unavailable."""
        lines = text.splitlines()[:55]
        escaped_lines = []
        for idx, line in enumerate(lines):
            safe = line.encode("latin-1", "replace").decode("latin-1")
            safe = safe.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
            y_pos = 760 - (idx * 13)
            if y_pos < 40:
                break
            escaped_lines.append(f"BT /F1 9 Tf 40 {y_pos} Td ({safe[:95]}) Tj ET")

        stream_content = "\n".join(escaped_lines).encode("latin-1")
        objects = [
            b"1 0 obj << /Type /Catalog /Pages 2 0 R >> endobj\n",
            b"2 0 obj << /Type /Pages /Kids [3 0 R] /Count 1 >> endobj\n",
            b"3 0 obj << /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >> endobj\n",
            f"4 0 obj << /Length {len(stream_content)} >> stream\n".encode("latin-1")
            + stream_content
            + b"\nendstream endobj\n",
            b"5 0 obj << /Type /Font /Subtype /Type1 /BaseFont /Courier >> endobj\n",
        ]

        output = bytearray(b"%PDF-1.4\n")
        offsets = [0]
        for obj in objects:
            offsets.append(len(output))
            output.extend(obj)

        xref_start = len(output)
        output.extend(f"xref\n0 {len(objects) + 1}\n".encode("latin-1"))
        output.extend(b"0000000000 65535 f \n")
        for off in offsets[1:]:
            output.extend(f"{off:010d} 00000 n \n".encode("latin-1"))

        output.extend(
            f"trailer << /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{xref_start}\n%%EOF\n".encode(
                "latin-1"
            )
        )
        return bytes(output)
