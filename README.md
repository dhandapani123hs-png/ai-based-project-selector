# AI Final Year Project Selector

**Task ID:** `AI-PR-001`  
**Student Code:** `DAS015103`  
**Organization:** Data Alcott Systems  
**Domain:** Project & Research Assistance Recommendation

---

## 1. Project Introduction

The **AI Final Year Project Selector** is a beginner-friendly, full-stack Python web application built with **Flask**, **NLTK**, **Scikit-learn**, **Pandas**, and **NumPy**. It helps university students discover meaningful, practical final-year project topics matched to their academic background, technical skills, preferred technologies, experience level, and domain interests.

The system operates **100% locally** without paid APIs, API keys, or external AI services.

---

## 2. Project Objectives

- Collect and validate student academic and technical profiles.
- Store and manage a structured catalog of final-year project topics (18 curated projects across 12 domains, easily extensible).
- Preprocess unstructured project descriptions and student profiles using **NLTK** (cleaning, tokenization, stop-word removal, lemmatization).
- Recommend top-N projects using **content-based filtering**, **TF-IDF vectorization**, and **cosine similarity**.
- Provide domain and difficulty filters, side-by-side project comparison, trend visualization charts (Matplotlib), and downloadable reports (**PDF**, **CSV**, **JSON**, **TXT**).

---

## 3. Features

- **Student Profiling & Validation:** Enter student ID, name, department, academic year, domain interests, technical skills, preferred technologies, personal interests, and experience level (`Beginner`, `Intermediate`, `Advanced`), or load sample student profiles (`DAS015103`).
- **NLP Preprocessing Pipeline:** Lowercasing, punctuation/special-character cleaning via `re`, tokenization, stop-word removal, WordNet lemmatization, abbreviation expansion (`AI`, `NLP`, `CNN`, `IoT`, etc.), and duplicate-word capping.
- **Content-Based Recommendation Engine:** Computes real TF-IDF vectors (unigrams & bigrams) and cosine similarity scores (`0.0000`–`1.0000` and `0%`–`100%`).
- **Top-N & Custom Count:** Choose Top 3, Top 5, Top 10, or any custom number of recommendations.
- **Domain & Difficulty Filtering:** Filter recommendations by domain (`Healthcare`, `Finance`, `Education`, `Artificial Intelligence`, `Machine Learning`, `Data Science`, `Agriculture`, `E-Commerce`, `Social Media`, `Blockchain`, `Smart City`, `Generative AI`) and difficulty (`Beginner`, `Intermediate`, `Advanced`).
- **Project Details & Side-by-Side Comparison:** Inspect full project requirements or compare multiple recommended projects side by side.
- **Visualization Dashboard:** View project distribution by domain, difficulty, top technologies, and recommendation similarity scores rendered with Matplotlib.
- **Advisory Report & Multi-Format Export:** Generate a full recommendation report with tailored selection tips and next steps, downloadable as **PDF**, **CSV**, **JSON**, or **TXT**.
- **Extensible Catalog:** Add new project topics directly from the web UI or via `POST /api/projects`.

---

## 4. Technologies Used

- **Backend:** Python, Flask, Pandas, NumPy, NLTK, Scikit-learn, Matplotlib, fpdf2, `re`, `json`
- **Frontend:** HTML5, CSS3, Vanilla JavaScript (Fetch API)
- **Storage:** JSON files (`data/projects.json`, `data/students.json`) and generated report artifacts (`reports/`)
- **Testing:** `unittest` / `pytest`

---

## 5. System Requirements

- **Operating System:** Windows 10 / Windows 11 (works on macOS/Linux as well)
- **Python:** Python 3.10 or higher
- **Editor:** Visual Studio Code (recommended)
- **Browser:** Chrome, Edge, or Firefox

---

## 6. Project Structure

```text
project selector/
├── app.py                          # Flask web server & REST API endpoints
├── requirements.txt                # Python package dependencies
├── README.md                       # Setup, architecture, and usage documentation
├── PROJECT_REPORT.md               # Detailed technical & beginner-friendly report
├── project_selector/
│   ├── __init__.py                 # Package exports
│   ├── project_data.py             # ProjectDatabase (JSON + Pandas DataFrame)
│   ├── student_profile.py          # StudentProfile validation & storage
│   ├── nlp_processor.py            # NLTK text cleaning, lemmatization & keywords
│   ├── similarity.py               # Cosine similarity & percentage scoring
│   ├── filters.py                  # Domain & difficulty filtering
│   ├── recommendation.py           # TF-IDF content-based recommender
│   ├── report_generator.py         # Advisory report & PDF/CSV/JSON/TXT export
│   └── analytics.py                # Trend analysis & Matplotlib PNG charts
├── data/
│   ├── projects.json               # 18 final-year project topics
│   └── students.json               # Sample student profiles (including DAS015103)
├── templates/
│   ├── base.html                   # Shared layout & navigation
│   ├── index.html                  # Main selector workspace
│   ├── dashboard.html              # Analytics & visualization dashboard
│   ├── recommendations.html        # Recommendations summary table
│   └── project_details.html        # Full project detail view
├── static/
│   ├── css/style.css               # Responsive application styles
│   └── js/app.js                   # Frontend Fetch API & interactive controls
├── reports/                        # Saved recommendation reports
└── tests/
    ├── test_nlp.py
    ├── test_similarity.py
    ├── test_filters.py
    ├── test_recommendation.py
    └── test_api_and_data.py
```

---

## 7. Installation Steps (Windows & VS Code)

### Step 1: Install Required Software
1. Download and install **Python 3.10+** from https://www.python.org/downloads/  
   *(Important: Check **"Add python.exe to PATH"** during installation!)*
2. Install **Visual Studio Code** from https://code.visualstudio.com/ and add the official **Python** extension.

### Step 2: Open the Project in VS Code
1. Open VS Code.
2. Click **File → Open Folder...** and select the `project selector` folder.
3. Open the integrated terminal in VS Code (`Ctrl + ~` or **Terminal → New Terminal**, PowerShell).

### Step 3: Create and Activate a Virtual Environment (PowerShell)
```powershell
python -m venv venv
venv\Scripts\activate
```
*(If PowerShell blocks script execution, run once: `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser`)*

### Step 4: Install Dependencies
```powershell
pip install -r requirements.txt
```

### Step 5: Download Required NLTK Datasets
```powershell
python -c "import nltk; nltk.download('punkt'); nltk.download('punkt_tab'); nltk.download('stopwords'); nltk.download('wordnet'); nltk.download('omw-1.4')"
```
*(Note: The application also includes safe fallbacks if an offline environment lacks downloaded NLTK corpora.)*

---

## 8. Execution Instructions

### Start the Flask Application
```powershell
python app.py
```
Open your browser and visit:
- **Selector Workspace:** `http://127.0.0.1:5000/`
- **Dashboard & Charts:** `http://127.0.0.1:5000/dashboard`
- **Recommendations Table:** `http://127.0.0.1:5000/recommendations`

### Run Automated Tests
```powershell
python -m unittest discover -s tests -v
```
Or using pytest:
```powershell
pytest -v
```

### Troubleshooting Common Errors
- **`python` is not recognized:** Reinstall Python and check **"Add python.exe to PATH"**, then restart VS Code.
- **`venv\Scripts\activate` fails with execution policy error:** Run `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` in PowerShell.
- **Port 5000 already in use:** Run `$env:PORT=5050; python app.py` and open `http://127.0.0.1:5050/`.

---

## 9. Algorithm Explanation (Beginner-Friendly)

1. **NLP Preprocessing (`NLPProcessor`):** Raw text from each project (title, domain, technologies, description) and from the student profile is lowercased, cleaned of symbols, split into words (tokenized), stripped of common filler words ("the", "and", "is"), and reduced to root words (lemmatized, e.g., *"predicting"* → *"predict"*).
2. **TF-IDF Vectorization (`TfidfVectorizer`):** Converts each cleaned project text into a numeric vector where rare, descriptive words (like `"blockchain"`, `"ecg"`, or `"fraud"`) receive higher weights than words appearing everywhere.
3. **Cosine Similarity (`SimilarityCalculator`):** Measures the angle between the student's TF-IDF vector and every project's TF-IDF vector. A score near `1.0` (`100%`) indicates strong alignment; `0.0` (`0%`) indicates no keyword overlap.
4. **Content-Based Filtering & Ranking (`ProjectRecommender`):** Sorts all projects from highest similarity to lowest, applies optional domain/difficulty filters, and returns the requested Top-N projects.

---

## 10. Sample Output

When testing with student **`DAS015103` (Aarav Sharma)** (Interests: `Artificial Intelligence`, `Healthcare`, `Social Media`; Skills: `Python`, `Natural Language Processing`, `Machine Learning`; Preferred: `Python`, `NLTK`, `Scikit-learn`, `Flask`), the recommender prioritizes NLP and Healthcare/Social Media projects such as:
1. `PRJ001` — **AI-Powered Mental Health Chatbot** (`Healthcare`, `Intermediate`)
2. `PRJ004` — **Fake News Detection with NLP** (`Social Media`, `Beginner`)
3. `PRJ009` — **Sentiment Analysis on Social Media** (`Social Media`, `Beginner`)

*(Exact similarity scores and percentages are computed dynamically at runtime from TF-IDF cosine similarity.)*

---

## 11. Limitations

- **Keyword Dependency:** TF-IDF matches exact stemmed/lemmatized terms (plus configured tech aliases) rather than deep semantic synonyms across unrelated vocabulary.
- **Cold Catalog:** Recommendations are drawn strictly from `data/projects.json` until new projects are added.
- **Single-User Session State:** The `/dashboard` latest-recommendation snapshot is stored in server memory for simplicity without an external database.

---

## 12. Future Enhancements

- Add sentence-embedding models (e.g., local BERT / Sentence-Transformers) for deeper semantic matching.
- Support collaborative filtering using past student ratings and faculty feedback.
- Integrate dataset links (Kaggle / UCI) and GitHub starter-repo templates per project.
