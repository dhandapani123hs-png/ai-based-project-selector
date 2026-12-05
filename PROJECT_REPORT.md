# Project Report: AI Final Year Project Selector

**Project Name:** AI Final Year Project Selector  
**Task ID:** AI-PR-001  
**Student Code:** DAS015103  
**Organization:** Data Alcott Systems  
**Domain:** Project & Research Assistance Recommendation

---

## 1. Executive Summary

Selecting a final-year engineering or computer science project is often overwhelming for students who must balance personal interests, existing technical skills, academic deadlines, and skill level. The **AI Final Year Project Selector** solves this challenge using an interpretable, local Natural Language Processing (NLP) and content-based Machine Learning pipeline built in Python and served through a responsive Flask web application.

---

## 2. Core Concepts Explained Simply

- **Natural Language Processing (NLP):** Teaching Python to clean and understand human-written text—removing punctuation, filtering out filler words like *"the"* and *"with"*, and normalizing words to their dictionary root form (lemmatization).
- **TF-IDF (Term Frequency–Inverse Document Frequency):** A numerical scoring technique that turns text into numbers. Words that appear often in one project (e.g., *"blockchain"* or *"radiology"*) but rarely across all other projects get higher importance weights.
- **Cosine Similarity:** A geometric measurement comparing the direction of two TF-IDF vectors (the student profile vector and a project vector). Scores range from `0.0` (no overlap) to `1.0` (exact alignment), expressed as `0%` to `100%`.
- **Content-Based Filtering:** Recommending items by comparing the **content features** of items (title, domain, technologies, description) directly against a user's **profile preferences**, without needing thousands of historical user ratings.

---

## 3. Module-by-Module Architecture

### 3.1 `project_selector/project_data.py` (`ProjectDatabase`)
1. **What it does:** Loads, validates, and manages the final-year project catalog stored in `data/projects.json`.
2. **Input:** Path to JSON file, project IDs, or new project payloads.
3. **Processing:** Parses JSON safely (catching missing or malformed files), validates required fields and difficulties, and creates a Pandas `DataFrame`.
4. **Output:** Lists of project dictionaries, unique domain lists, single project records, and `DataFrame` copies.
5. **Used by:** `ProjectRecommender`, `ProjectAnalytics`, and Flask routes in `app.py`.

### 3.2 `project_selector/student_profile.py` (`StudentProfile`, `StudentProfileManager`)
1. **What it does:** Validates, normalizes, and persists student profile records in `data/students.json`.
2. **Input:** Raw student form/JSON dictionaries or `student_id` strings.
3. **Processing:** Splits comma-separated skills/technologies into unique lists, checks required fields (`student_id`, `name`, `department`, `academic_year`, `experience_level`, and at least one preference field), and builds combined NLP text.
4. **Output:** Validated `StudentProfile` instances, JSON-safe dictionaries, and persisted JSON records.
5. **Used by:** `ProjectRecommender`, `ReportGenerator`, and `/api/student` & `/api/recommend`.

### 3.3 `project_selector/nlp_processor.py` (`NLPProcessor`)
1. **What it does:** Cleans, normalizes, tokenizes, removes stop words, lemmatizes, and extracts keywords using NLTK and regular expressions (`re`).
2. **Input:** Raw strings, project dictionaries, or student profile dictionaries.
3. **Processing:** Lowercases text, expands common tech abbreviations (`AI`, `NLP`, `CNN`, `IoT`), strips special characters, applies NLTK `word_tokenize`, filters English stop words, lemmatizes with `WordNetLemmatizer`, and caps repeated words. Includes built-in safe fallbacks if NLTK datasets are absent.
4. **Output:** Clean preprocessed strings, token lists, and ranked keywords.
5. **Used by:** `ProjectRecommender` during project indexing and student query transformation.

### 3.4 `project_selector/similarity.py` (`SimilarityCalculator`)
1. **What it does:** Computes cosine similarity between a student TF-IDF vector and all project TF-IDF vectors.
2. **Input:** A 1xM student sparse TF-IDF vector and an NxM project TF-IDF matrix.
3. **Processing:** Runs `sklearn.metrics.pairwise.cosine_similarity`, guards against empty matrices or `NaN` values, and clamps results to `[0.0, 1.0]`.
4. **Output:** NumPy 1D array of similarity floats and rounded matching percentages (`0.00`–`100.00`).
5. **Used by:** `ProjectRecommender`.

### 3.5 `project_selector/filters.py` (`ProjectFilter`)
1. **What it does:** Filters projects or recommendation lists by domain and difficulty level.
2. **Input:** List of project dictionaries plus optional `domain` and `difficulty` strings.
3. **Processing:** Performs case-insensitive matching, resolves domain aliases (`AI` → `Artificial Intelligence`), validates difficulty values, and supports `"All"`.
4. **Output:** Filtered list preserving rank order.
5. **Used by:** `ProjectRecommender` and Flask routes (`/api/projects`, `/api/filter`).

### 3.6 `project_selector/recommendation.py` (`ProjectRecommender`)
1. **What it does:** Orchestrates end-to-end content-based project recommendation.
2. **Input:** `ProjectDatabase`, `NLPProcessor`, a student profile, `top_n`, and optional filters.
3. **Processing:** Combines and preprocesses all project records, fits `TfidfVectorizer(ngram_range=(1, 2))`, transforms the student profile into the same vector space, computes cosine similarity, sorts descending, applies domain/difficulty filters, extracts matched keywords, and slices top-N.
4. **Output:** Ranked list of project dictionaries enriched with `rank`, `similarity_score`, `matching_percentage`, and `matched_keywords`.
5. **Used by:** Flask routes `/api/recommend`, `/api/filter`, and `/api/project/<id>`.

### 3.7 `project_selector/report_generator.py` (`ReportGenerator`)
1. **What it does:** Builds complete recommendation reports with selection advice and exports them to PDF, CSV, JSON, and TXT.
2. **Input:** Student profile dictionary, ranked recommendations list, and desired export format.
3. **Processing:** Generates tailored suggestions (e.g., comparing student experience level against project difficulty) and a 5-step execution plan, persists `.json` and `.txt` copies in `reports/`, and serializes to PDF (`fpdf2` with pure-Python PDF fallback), CSV, JSON, or TXT.
4. **Output:** Structured report dictionary and downloadable byte streams.
5. **Used by:** Flask routes `/api/report` and `/api/report/download`.

### 3.8 `project_selector/analytics.py` (`ProjectAnalytics`)
1. **What it does:** Generates catalog trend summaries and renders Matplotlib PNG charts.
2. **Input:** `ProjectDatabase` and active recommendation results.
3. **Processing:** Aggregates domain counts, difficulty counts, and top technologies via Pandas/`Counter`, and renders high-DPI PNG bar charts using Matplotlib's headless `Agg` backend.
4. **Output:** Analytics summary dictionary and PNG image bytes.
5. **Used by:** `/dashboard`, `/api/analytics`, and `/api/charts/<chart_name>.png`.

---

## 4. API Reference

| Method | Endpoint | Purpose |
| :--- | :--- | :--- |
| `GET` | `/api/projects` | Return all available projects (optional `?domain=&difficulty=`) |
| `POST` | `/api/projects` | Add a new project topic to `data/projects.json` |
| `GET` | `/api/domains` | Return unique project domains, counts, and difficulties |
| `GET` | `/api/students` | List saved student profiles |
| `GET` | `/api/student/<student_id>` | Retrieve a student profile by ID |
| `POST` | `/api/student` | Validate and save a student profile |
| `POST` | `/api/recommend` | Generate ranked Top-N TF-IDF recommendations |
| `POST` | `/api/filter` | Filter projects or recommendations by domain and difficulty |
| `GET` | `/api/project/<project_id>` | Retrieve project details (and optional score via `?student_id=`) |
| `POST` | `/api/report` | Generate and save a recommendation report |
| `GET` | `/api/report/download` | Download report (`?report_id=...&format=pdf\|csv\|json\|txt`) |
| `GET` | `/api/analytics` | Return catalog trends and dashboard statistics |
| `GET` | `/api/charts/<name>.png` | Serve Matplotlib PNG charts (`domains`, `difficulty`, `technologies`, `similarity`) |

---

## 5. Verification Checklist

Run the automated test suite locally after installing `requirements.txt`:

```powershell
python -m unittest discover -s tests -v
```

This verifies project/student JSON loading, corrupted JSON error handling, NLP preprocessing, TF-IDF vectorization, cosine similarity bounds, top-N sorting, domain/difficulty filtering, report export (PDF/CSV/JSON/TXT), and all Flask web & API routes.
