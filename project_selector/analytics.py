"""Project Trend Analysis and Visualization Module.

1. What the module does:
   Aggregates project catalog statistics (domains, difficulties, popular technologies)
   and generates Matplotlib PNG charts for the visualization dashboard.
2. What input it receives:
   A ProjectDatabase instance and optional lists of scored recommendations.
3. How it processes the input:
   Uses Pandas value counts and Counter aggregations to compute trend summaries,
   and Matplotlib (Agg backend) to render crisp high-DPI charts into memory buffers.
4. What output it returns:
   JSON-serializable analytics summaries and PNG byte payloads for chart endpoints.
5. How other modules use it:
   Used by Flask routes (/api/analytics and /api/charts/<chart_name>).
"""

from collections import Counter
import io
from typing import Any, Dict, List, Optional

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.ticker import MaxNLocator

from project_selector.project_data import ProjectDatabase


class ProjectAnalytics:
    """Computes trend statistics and renders Matplotlib visualization charts."""

    def __init__(self, project_db: Optional[ProjectDatabase] = None) -> None:
        """Initialize analytics with the given ProjectDatabase."""
        self.project_db = project_db or ProjectDatabase()

    def get_summary(self) -> Dict[str, Any]:
        """Compute domain counts, difficulty counts, and technology distribution trends."""
        df = self.project_db.get_dataframe()
        if df.empty:
            return {
                "total_projects": 0,
                "total_domains": 0,
                "domains": [],
                "domain_counts": {},
                "difficulty_counts": {},
                "top_technologies": [],
                "most_popular_domain": None,
                "most_common_technology": None,
            }

        domain_series = df["domain"].value_counts()
        domain_counts = {str(k): int(v) for k, v in domain_series.items()}

        ordered_difficulties = ["Beginner", "Intermediate", "Advanced"]
        raw_diff = df["difficulty"].value_counts().to_dict()
        difficulty_counts = {
            level: int(raw_diff.get(level, 0)) for level in ordered_difficulties
        }

        tech_counter: Counter = Counter()
        for stack in df["technology_stack"]:
            for tech in stack:
                tech_counter[str(tech).strip()] += 1

        top_technologies = [
            {"technology": tech, "count": count}
            for tech, count in tech_counter.most_common(12)
        ]

        return {
            "total_projects": int(len(df)),
            "total_domains": len(domain_counts),
            "domains": sorted(domain_counts.keys()),
            "domain_counts": domain_counts,
            "difficulty_counts": difficulty_counts,
            "top_technologies": top_technologies,
            "most_popular_domain": next(iter(domain_counts.keys()), None),
            "most_common_technology": (
                top_technologies[0]["technology"] if top_technologies else None
            ),
        }

    def render_chart_png(
        self,
        chart_type: str,
        recommendations: Optional[List[Dict[str, Any]]] = None,
    ) -> bytes:
        """Render a Matplotlib chart ('domains', 'difficulty', 'technologies', 'similarity') as PNG bytes."""
        summary = self.get_summary()
        fig, ax = plt.subplots(figsize=(7.2, 4.2), dpi=140)
        fig.patch.set_facecolor("#ffffff")
        ax.set_facecolor("#f8fafc")

        if chart_type == "domains":
            items = list(summary["domain_counts"].items())
            labels = [item[0] for item in items][::-1]
            values = [item[1] for item in items][::-1]
            ax.barh(labels, values, color="#2563eb", height=0.62)
            ax.set_title("Projects by Domain", fontsize=12, fontweight="bold", pad=10)
            ax.set_xlabel("Number of Projects")
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))

        elif chart_type == "difficulty":
            labels = list(summary["difficulty_counts"].keys())
            values = list(summary["difficulty_counts"].values())
            colors = ["#10b981", "#f59e0b", "#ef4444"]
            bars = ax.bar(labels, values, color=colors, width=0.52)
            ax.set_title("Projects by Difficulty Level", fontsize=12, fontweight="bold", pad=10)
            ax.set_ylabel("Number of Projects")
            ax.yaxis.set_major_locator(MaxNLocator(integer=True))
            for bar in bars:
                height = bar.get_height()
                ax.text(
                    bar.get_x() + bar.get_width() / 2,
                    height + 0.1,
                    f"{int(height)}",
                    ha="center",
                    va="bottom",
                    fontsize=9,
                )

        elif chart_type == "technologies":
            top_tech = summary["top_technologies"][:10][::-1]
            labels = [item["technology"] for item in top_tech]
            values = [item["count"] for item in top_tech]
            ax.barh(labels, values, color="#0f766e", height=0.64)
            ax.set_title("Top 10 Technologies Across Projects", fontsize=12, fontweight="bold", pad=10)
            ax.set_xlabel("Project Count")
            ax.xaxis.set_major_locator(MaxNLocator(integer=True))

        elif chart_type == "similarity":
            recs = recommendations or []
            if not recs:
                ax.text(
                    0.5,
                    0.5,
                    "Generate recommendations to view similarity scores",
                    ha="center",
                    va="center",
                    fontsize=11,
                    color="#64748b",
                    transform=ax.transAxes,
                )
                ax.set_title("Recommended Project Similarity Scores", fontsize=12, fontweight="bold")
                ax.set_xticks([])
                ax.set_yticks([])
            else:
                ordered = recs[:8][::-1]
                labels = [
                    (r["title"][:28] + "...") if len(r["title"]) > 31 else r["title"]
                    for r in ordered
                ]
                values = [r.get("matching_percentage", 0.0) for r in ordered]
                ax.barh(labels, values, color="#4f46e5", height=0.62)
                ax.set_xlim(0, 100)
                ax.set_xlabel("Match Percentage (%)")
                ax.set_title("Recommended Project Similarity Scores", fontsize=12, fontweight="bold", pad=10)
                for idx, val in enumerate(values):
                    ax.text(val + 1.5, idx, f"{val:.1f}%", va="center", fontsize=8.5)
        else:
            plt.close(fig)
            raise ValueError(f"Unsupported chart type: {chart_type}")

        ax.spines["top"].set_visible(False)
        ax.spines["right"].set_visible(False)
        ax.grid(axis="x", linestyle="--", alpha=0.35)
        plt.tight_layout()

        buffer = io.BytesIO()
        fig.savefig(buffer, format="png", dpi=140)
        plt.close(fig)
        buffer.seek(0)
        return buffer.getvalue()
