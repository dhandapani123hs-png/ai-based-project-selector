"""Flask Web Application for AI Final Year Project Selector.

1. What the module does:
   Serves the web interface (HTML templates + static CSS/JS) and provides RESTful
   JSON API endpoints for project retrieval, student profiling, NLP-based
   recommendations, filtering, analytics charts, and report generation/downloads.
2. What input it receives:
   HTTP GET/POST requests from the frontend Fetch API or external API clients.
3. How it processes the input:
   Validates JSON payloads, delegates business logic to the modular package
   (project_selector), and handles errors cleanly with descriptive JSON responses.
4. What output it returns:
   Rendered HTML pages for browser navigation and structured JSON/file responses for APIs.
5. How other modules use it:
   Entry point executed via `python app.py` and tested via Flask's test_client().
"""

import os
from typing import Any, Dict, List, Optional

from flask import Flask, Response, jsonify, render_template, request, send_file
import io

from project_selector.analytics import ProjectAnalytics
from project_selector.filters import ProjectFilter
from project_selector.nlp_processor import NLPProcessor
from project_selector.project_data import ProjectDataError, ProjectDatabase
from project_selector.recommendation import ProjectRecommender
from project_selector.report_generator import ReportGenerator
from project_selector.student_profile import (
    StudentProfile,
    StudentProfileError,
    StudentProfileManager,
)


def create_app(test_config: Optional[Dict[str, Any]] = None) -> Flask:
    """Application factory creating and configuring the Flask app."""
    app = Flask(__name__)
    app.config["JSON_SORT_KEYS"] = False

    if test_config:
        app.config.update(test_config)

    projects_json = app.config.get("PROJECTS_JSON_PATH")
    students_json = app.config.get("STUDENTS_JSON_PATH")
    reports_dir = app.config.get("REPORTS_DIR")

    project_db = ProjectDatabase(json_path=projects_json)
    student_mgr = StudentProfileManager(json_path=students_json)
    nlp_processor = NLPProcessor(auto_download=False)
    recommender = ProjectRecommender(project_db=project_db, nlp_processor=nlp_processor)
    report_gen = ReportGenerator(reports_dir=reports_dir)
    analytics = ProjectAnalytics(project_db=project_db)

    # Stores the most recent recommendation session in memory for dashboard/charts convenience.
    latest_session: Dict[str, Any] = {
        "student": None,
        "recommendations": [],
        "report_id": None,
    }

    def _error_response(message: str, status_code: int = 400):
        """Return a consistent JSON error payload."""
        return jsonify({"status": "error", "error": message}), status_code

    def _resolve_student_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
        """Resolve a student profile either from student_id lookup or inline fields."""
        if not isinstance(payload, dict) or not payload:
            raise StudentProfileError("Request body cannot be empty.")

        if isinstance(payload.get("student"), dict):
            return payload["student"]

        student_id = payload.get("student_id")
        has_inline_profile = any(
            key in payload
            for key in ("name", "department", "academic_year", "domain_interest", "technical_skills")
        )
        if student_id and not has_inline_profile:
            found = student_mgr.get_student_by_id(str(student_id))
            if found is None:
                raise StudentProfileError(f"Student profile not found for ID '{student_id}'.")
            return found

        return payload

    # ------------------------------------------------------------------
    # Web Page Routes
    # ------------------------------------------------------------------

    @app.route("/")
    def index():
        """Render the main AI Final Year Project Selector workspace."""
        return render_template(
            "index.html",
            domains=project_db.get_domains(),
            difficulties=project_db.get_difficulties(),
            total_projects=len(project_db.get_all_projects()),
            sample_students=student_mgr.get_all_students(),
        )

    @app.route("/dashboard")
    def dashboard():
        """Render the Analytics & Trend Visualization Dashboard."""
        summary = analytics.get_summary()
        latest_recs = latest_session.get("recommendations", [])
        highest_match = latest_recs[0] if latest_recs else None
        return render_template(
            "dashboard.html",
            summary=summary,
            student=latest_session.get("student"),
            recommendations=latest_recs,
            highest_match=highest_match,
        )

    @app.route("/recommendations")
    def recommendations_page():
        """Render the dedicated Recommendations & Comparison page."""
        return render_template(
            "recommendations.html",
            domains=project_db.get_domains(),
            difficulties=project_db.get_difficulties(),
            student=latest_session.get("student"),
            recommendations=latest_session.get("recommendations", []),
        )

    @app.route("/project/<project_id>")
    def project_details_page(project_id: str):
        """Render detailed information for a specific project."""
        student_id = request.args.get("student_id")
        active_student = latest_session.get("student")
        if student_id:
            found = student_mgr.get_student_by_id(student_id)
            if found:
                active_student = found

        project = recommender.score_single_project(project_id, student_profile=active_student)
        if project is None:
            return render_template(
                "project_details.html",
                project=None,
                error=f"Project '{project_id}' was not found.",
            ), 404

        return render_template("project_details.html", project=project, error=None)

    # ------------------------------------------------------------------
    # REST API Endpoints
    # ------------------------------------------------------------------

    @app.route("/api/health", methods=["GET"])
    def api_health():
        """Health check endpoint confirming application readiness."""
        return jsonify(
            {
                "status": "ok",
                "application": "AI Final Year Project Selector",
                "task_id": "AI-PR-001",
                "total_projects": len(project_db.projects),
            }
        )

    @app.route("/api/projects", methods=["GET", "POST"])
    def api_projects():
        """GET all projects (with optional filters) or POST to add a new project."""
        if request.method == "GET":
            domain = request.args.get("domain")
            difficulty = request.args.get("difficulty")
            projects = project_db.get_all_projects()
            try:
                filtered = ProjectFilter.apply_filters(
                    projects, domain=domain, difficulty=difficulty
                )
            except ValueError as exc:
                return _error_response(str(exc), 400)
            return jsonify(
                {
                    "status": "success",
                    "count": len(filtered),
                    "projects": filtered,
                }
            )

        payload = request.get_json(silent=True)
        if not payload:
            return _error_response("Invalid or empty JSON payload.", 400)
        try:
            created = project_db.add_project(payload, save=True)
            recommender.fit()
            return jsonify({"status": "success", "project": created}), 201
        except ProjectDataError as exc:
            return _error_response(str(exc), 400)

    @app.route("/api/domains", methods=["GET"])
    def api_domains():
        """Return available project domains and difficulty levels."""
        summary = analytics.get_summary()
        return jsonify(
            {
                "status": "success",
                "domains": project_db.get_domains(),
                "domain_counts": summary["domain_counts"],
                "difficulties": project_db.get_difficulties(),
            }
        )

    @app.route("/api/students", methods=["GET"])
    def api_students():
        """Return all saved student profiles."""
        students = student_mgr.get_all_students()
        return jsonify(
            {
                "status": "success",
                "count": len(students),
                "students": students,
            }
        )

    @app.route("/api/student/<student_id>", methods=["GET"])
    def api_get_student(student_id: str):
        """Return a single student profile by student_id."""
        student = student_mgr.get_student_by_id(student_id)
        if student is None:
            return _error_response(f"Student ID '{student_id}' not found.", 404)
        return jsonify({"status": "success", "student": student})

    @app.route("/api/student", methods=["POST"])
    def api_save_student():
        """Validate and store a student profile."""
        payload = request.get_json(silent=True)
        if not payload:
            return _error_response("Request body must contain valid JSON.", 400)

        persist = bool(payload.get("save", True))
        try:
            profile = student_mgr.save_profile(payload, persist=persist)
            profile_dict = profile.to_dict()
            latest_session["student"] = profile_dict
            return jsonify({"status": "success", "student": profile_dict}), 201
        except StudentProfileError as exc:
            return _error_response(str(exc), 400)

    @app.route("/api/recommend", methods=["POST"])
    def api_recommend():
        """Generate personalized TF-IDF + cosine similarity recommendations."""
        payload = request.get_json(silent=True)
        if not payload:
            return _error_response("Request body must contain valid JSON.", 400)

        try:
            raw_student = _resolve_student_payload(payload)
            # Validate and normalize student profile; generate ID if omitted on ad-hoc form.
            if not str(raw_student.get("student_id") or "").strip():
                raw_student = dict(raw_student)
                raw_student["student_id"] = "DAS015103"

            student_obj = StudentProfile.from_dict(raw_student)
            if payload.get("save_profile"):
                student_mgr.save_profile(student_obj.to_dict(), persist=True)

            top_n = payload.get("top_n", 5)
            domain = payload.get("domain")
            difficulty = payload.get("difficulty")

            recommendations = recommender.recommend(
                student_obj,
                top_n=top_n,
                domain=domain,
                difficulty=difficulty,
            )

            student_dict = student_obj.to_dict()
            latest_session["student"] = student_dict
            latest_session["recommendations"] = recommendations

            return jsonify(
                {
                    "status": "success",
                    "student": student_dict,
                    "total_available_projects": len(project_db.projects),
                    "count": len(recommendations),
                    "recommendations": recommendations,
                }
            )
        except StudentProfileError as exc:
            status = 404 if "not found" in str(exc).lower() else 400
            return _error_response(str(exc), status)
        except ValueError as exc:
            return _error_response(str(exc), 400)

    @app.route("/api/filter", methods=["POST"])
    def api_filter():
        """Filter supplied recommendations or all projects by domain and difficulty."""
        payload = request.get_json(silent=True) or {}
        domain = payload.get("domain")
        difficulty = payload.get("difficulty")
        source_items: Optional[List[Dict[str, Any]]] = payload.get("recommendations")

        if source_items is None:
            # If student profile is supplied, score first, then filter!
            if any(k in payload for k in ("student", "student_id", "technical_skills", "domain_interest")):
                try:
                    raw_student = _resolve_student_payload(payload)
                    if not str(raw_student.get("student_id") or "").strip():
                        raw_student = dict(raw_student)
                        raw_student["student_id"] = "DAS015103"
                    top_n = payload.get("top_n", len(project_db.projects))
                    filtered = recommender.recommend(
                        raw_student,
                        top_n=top_n,
                        domain=domain,
                        difficulty=difficulty,
                    )
                    return jsonify(
                        {
                            "status": "success",
                            "count": len(filtered),
                            "projects": filtered,
                        }
                    )
                except (StudentProfileError, ValueError) as exc:
                    return _error_response(str(exc), 400)

            source_items = latest_session.get("recommendations") or project_db.get_all_projects()

        try:
            filtered = ProjectFilter.apply_filters(
                source_items, domain=domain, difficulty=difficulty
            )
            return jsonify(
                {
                    "status": "success",
                    "count": len(filtered),
                    "projects": filtered,
                }
            )
        except ValueError as exc:
            return _error_response(str(exc), 400)

    @app.route("/api/project/<project_id>", methods=["GET"])
    def api_project_details(project_id: str):
        """Return detailed metadata and optional similarity score for one project."""
        student_id = request.args.get("student_id")
        active_student = latest_session.get("student")
        if student_id:
            found = student_mgr.get_student_by_id(student_id)
            if found is None:
                return _error_response(f"Student ID '{student_id}' not found.", 404)
            active_student = found

        details = recommender.score_single_project(project_id, student_profile=active_student)
        if details is None:
            return _error_response(f"Project '{project_id}' not found.", 404)

        return jsonify({"status": "success", "project": details})

    @app.route("/api/report", methods=["POST"])
    def api_generate_report():
        """Generate and store a complete recommendation report."""
        payload = request.get_json(silent=True) or {}
        try:
            student_data = payload.get("student") or latest_session.get("student")
            if not student_data and payload.get("student_id"):
                student_data = _resolve_student_payload(payload)
            elif not student_data and any(
                k in payload for k in ("name", "technical_skills", "domain_interest")
            ):
                student_data = payload

            if not student_data:
                return _error_response(
                    "Student profile is required to generate a report.", 400
                )

            if not str(student_data.get("student_id") or "").strip():
                student_data = dict(student_data)
                student_data["student_id"] = "DAS015103"

            student_obj = StudentProfile.from_dict(student_data)
            student_dict = student_obj.to_dict()

            recommendations = payload.get("recommendations")
            if not recommendations:
                top_n = payload.get("top_n", 5)
                recommendations = recommender.recommend(
                    student_obj,
                    top_n=top_n,
                    domain=payload.get("domain"),
                    difficulty=payload.get("difficulty"),
                )

            report = report_gen.create_report(student_dict, recommendations, save_files=True)
            latest_session["student"] = student_dict
            latest_session["recommendations"] = recommendations
            latest_session["report_id"] = report["report_id"]

            return jsonify({"status": "success", "report": report}), 201
        except (StudentProfileError, ValueError) as exc:
            return _error_response(str(exc), 400)

    @app.route("/api/report/download", methods=["GET"])
    def api_download_report():
        """Download a generated report in PDF, CSV, JSON, or TXT format."""
        report_id = request.args.get("report_id") or latest_session.get("report_id")
        export_format = (request.args.get("format") or "pdf").strip().lower()

        if not report_id:
            return _error_response(
                "No report available yet. Generate a recommendation report first.", 400
            )

        report = report_gen.get_report(report_id)
        if report is None:
            return _error_response(f"Report '{report_id}' not found.", 404)

        if export_format == "pdf":
            data = report_gen.export_pdf_bytes(report)
            return send_file(
                io.BytesIO(data),
                mimetype="application/pdf",
                as_attachment=True,
                download_name=f"{report_id}.pdf",
            )
        if export_format == "csv":
            data = report_gen.export_csv_bytes(report)
            return send_file(
                io.BytesIO(data),
                mimetype="text/csv",
                as_attachment=True,
                download_name=f"{report_id}.csv",
            )
        if export_format == "json":
            data = report_gen.export_json_bytes(report)
            return send_file(
                io.BytesIO(data),
                mimetype="application/json",
                as_attachment=True,
                download_name=f"{report_id}.json",
            )
        if export_format == "txt":
            data = report_gen.format_as_text(report).encode("utf-8")
            return send_file(
                io.BytesIO(data),
                mimetype="text/plain",
                as_attachment=True,
                download_name=f"{report_id}.txt",
            )

        return _error_response(
            f"Unsupported export format '{export_format}'. Choose pdf, csv, json, or txt.",
            400,
        )

    @app.route("/api/analytics", methods=["GET"])
    def api_analytics():
        """Return project trend analysis and dashboard metrics."""
        summary = analytics.get_summary()
        latest_recs = latest_session.get("recommendations", [])
        return jsonify(
            {
                "status": "success",
                "summary": summary,
                "latest_student": latest_session.get("student"),
                "latest_recommendations": latest_recs,
            }
        )

    @app.route("/api/charts/<chart_name>.png", methods=["GET"])
    def api_chart_png(chart_name: str):
        """Serve dynamically rendered Matplotlib PNG charts."""
        try:
            png_bytes = analytics.render_chart_png(
                chart_name, recommendations=latest_session.get("recommendations", [])
            )
            return Response(png_bytes, mimetype="image/png")
        except ValueError as exc:
            return _error_response(str(exc), 404)

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", 5000))
    app.run(host="127.0.0.1", port=port, debug=True)
