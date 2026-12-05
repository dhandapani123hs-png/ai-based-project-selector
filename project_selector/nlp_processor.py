"""Natural Language Processing (NLP) Pipeline Module.

1. What the module does:
   Cleans, normalizes, tokenizes, removes stop words, lemmatizes, and extracts
   meaningful keywords from project descriptions and student profiles using NLTK.
2. What input it receives:
   Raw text strings, project dictionaries, or student profile dictionaries.
3. How it processes the input:
   Applies lowercase conversion, regular-expression cleaning, NLTK tokenization,
   stop-word filtering, WordNet lemmatization, and repeated-word deduplication.
   Includes safe offline fallbacks if NLTK corpus downloads are unavailable.
4. What output it returns:
   Preprocessed strings, token lists, and ranked keyword lists.
5. How other modules use it:
   Used by ProjectRecommender before TF-IDF vectorization and similarity matching.
"""

from collections import Counter
import re
from typing import Any, Dict, List

import nltk
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize


# Built-in fallback English stop words used only if NLTK's stopwords corpus is unavailable.
FALLBACK_STOPWORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by", "can",
    "could", "did", "do", "does", "doing", "for", "from", "had", "has", "have",
    "having", "he", "her", "here", "hers", "herself", "him", "himself", "his",
    "how", "i", "if", "in", "into", "is", "it", "its", "itself", "just", "me",
    "more", "most", "my", "myself", "no", "nor", "not", "of", "on", "or",
    "other", "our", "ours", "ourselves", "out", "over", "own", "same", "she",
    "should", "so", "some", "such", "than", "that", "the", "their", "theirs",
    "them", "themselves", "then", "there", "these", "they", "this", "those",
    "through", "to", "too", "under", "until", "up", "very", "was", "we", "were",
    "what", "when", "where", "which", "while", "who", "whom", "why", "will",
    "with", "would", "you", "your", "yours", "yourself", "yourselves", "using",
    "use", "used", "build", "create", "develop", "system", "project",
}

# Domain-specific synonyms/expansions for common abbreviations so short queries match well.
TECH_ALIASES = {
    "ai": "artificial intelligence",
    "ml": "machine learning",
    "dl": "deep learning",
    "nlp": "natural language processing",
    "cv": "computer vision",
    "cnn": "convolutional neural network",
    "iot": "internet of things",
    "js": "javascript",
    "sklearn": "scikit learn",
    "scikit-learn": "scikit learn",
    "e-commerce": "ecommerce",
    "tf-idf": "tfidf",
    "real-time": "realtime",
}


def download_nltk_data(quiet: bool = True) -> bool:
    """Download required NLTK datasets if they are not already installed."""
    resources = ("punkt", "punkt_tab", "stopwords", "wordnet", "omw-1.4")
    all_ok = True
    for resource in resources:
        try:
            nltk.download(resource, quiet=quiet)
        except Exception:
            all_ok = False
    return all_ok


class NLPProcessor:
    """NLTK-powered text preprocessing and keyword extraction pipeline."""

    def __init__(self, auto_download: bool = False) -> None:
        """Initialize stop words, lemmatizer, and tokenizer with safe fallbacks."""
        if auto_download:
            download_nltk_data(quiet=True)

        self._use_nltk_tokenize = self._check_punkt_available()
        self._use_nltk_lemmatizer = self._check_wordnet_available()
        self.lemmatizer = WordNetLemmatizer() if self._use_nltk_lemmatizer else None
        self.stop_words = self._load_stopwords()

    @staticmethod
    def _check_punkt_available() -> bool:
        """Verify whether NLTK punkt tokenizer resources exist locally."""
        try:
            nltk.data.find("tokenizers/punkt_tab")
            return True
        except LookupError:
            try:
                nltk.data.find("tokenizers/punkt")
                return True
            except LookupError:
                return False

    @staticmethod
    def _check_wordnet_available() -> bool:
        """Verify whether NLTK WordNet corpus exists locally."""
        try:
            nltk.data.find("corpora/wordnet")
            return True
        except LookupError:
            return False

    @staticmethod
    def _load_stopwords() -> set:
        """Load English stop words from NLTK, falling back safely if missing."""
        try:
            words = set(stopwords.words("english"))
            # Add generic project filler words while preserving informative technical words.
            words.update({"using", "use", "used"})
            return words
        except LookupError:
            return set(FALLBACK_STOPWORDS)

    def normalize_text(self, text: Any) -> str:
        """Convert input to lowercase, normalize whitespace, and expand common abbreviations."""
        if text is None:
            return ""
        text_str = str(text).strip().lower()
        if not text_str:
            return ""

        # Expand well-known multi-word abbreviations cleanly while keeping original token too.
        tokens = text_str.split()
        expanded_parts: List[str] = []
        for token in tokens:
            cleaned_key = token.strip(".,;:!?()[]{}\"'")
            expanded_parts.append(token)
            if cleaned_key in TECH_ALIASES:
                expanded_parts.append(TECH_ALIASES[cleaned_key])

        normalized = " ".join(expanded_parts)
        return re.sub(r"\s+", " ", normalized).strip()

    def clean_text(self, text: Any) -> str:
        """Remove special characters and standalone digits while keeping meaningful terms."""
        normalized = self.normalize_text(text)
        if not normalized:
            return ""

        # Replace hyphens/slashes inside compound terms with spaces so multi-word topics split cleanly.
        cleaned = re.sub(r"[-_/]+", " ", normalized)
        # Keep only letters and spaces (preserving standard tech tokens like 'html5' -> 'html').
        cleaned = re.sub(r"[^a-z\s]", " ", cleaned)
        cleaned = re.sub(r"\s+", " ", cleaned).strip()
        return cleaned

    def tokenize(self, text: str) -> List[str]:
        """Tokenize cleaned text using NLTK word_tokenize or regex fallback."""
        if not text or not isinstance(text, str):
            return []

        if self._use_nltk_tokenize:
            try:
                return [tok for tok in word_tokenize(text) if tok.strip()]
            except LookupError:
                pass

        return re.findall(r"[a-z]+", text.lower())

    def remove_stopwords(self, tokens: List[str]) -> List[str]:
        """Filter out English stop words and single-character noise tokens."""
        return [
            token
            for token in tokens
            if token not in self.stop_words and len(token) > 1
        ]

    def _simple_lemmatize(self, token: str) -> str:
        """Lightweight rule-based lemmatization fallback when WordNet is absent."""
        if len(token) > 4 and token.endswith("ies"):
            return token[:-3] + "y"
        if len(token) > 5 and token.endswith("ing"):
            stem = token[:-3]
            if stem.endswith(("tt", "nn", "pp", "rr", "dd", "mm")):
                return stem[:-1]
            return stem
        if len(token) > 4 and token.endswith("ed"):
            return token[:-2]
        if len(token) > 4 and token.endswith("s") and not token.endswith("ss"):
            return token[:-1]
        return token

    def lemmatize_tokens(self, tokens: List[str]) -> List[str]:
        """Lemmatize tokens using NLTK WordNetLemmatizer or rule-based fallback."""
        if not tokens:
            return []

        lemmatized: List[str] = []
        for token in tokens:
            if self.lemmatizer is not None:
                try:
                    lemma = self.lemmatizer.lemmatize(token, pos="v")
                    lemma = self.lemmatizer.lemmatize(lemma, pos="n")
                    lemmatized.append(lemma)
                    continue
                except LookupError:
                    pass
            lemmatized.append(self._simple_lemmatize(token))
        return lemmatized

    def deduplicate_tokens(self, tokens: List[str], max_repeats: int = 2) -> List[str]:
        """Limit repeated words so spammy or duplicate input does not skew TF-IDF scores."""
        counts: Dict[str, int] = {}
        result: List[str] = []
        for token in tokens:
            current = counts.get(token, 0)
            if current < max_repeats:
                result.append(token)
                counts[token] = current + 1
        return result

    def preprocess_tokens(self, text: Any, max_repeats: int = 2) -> List[str]:
        """Run full NLP pipeline and return processed tokens."""
        cleaned = self.clean_text(text)
        if not cleaned:
            return []
        tokens = self.tokenize(cleaned)
        filtered = self.remove_stopwords(tokens)
        lemmatized = self.lemmatize_tokens(filtered)
        filtered_after = self.remove_stopwords(lemmatized)
        return self.deduplicate_tokens(filtered_after, max_repeats=max_repeats)

    def preprocess(self, text: Any, max_repeats: int = 2) -> str:
        """Run the full NLP pipeline and return a space-joined normalized string."""
        tokens = self.preprocess_tokens(text, max_repeats=max_repeats)
        return " ".join(tokens)

    def extract_keywords(self, text: Any, top_k: int = 12) -> List[str]:
        """Extract the most informative unique keywords from text."""
        tokens = self.preprocess_tokens(text, max_repeats=10)
        if not tokens:
            return []
        counts = Counter(tokens)
        # Preserve higher frequency first, breaking ties by first appearance order.
        first_index = {}
        for idx, tok in enumerate(tokens):
            if tok not in first_index:
                first_index[tok] = idx

        ranked = sorted(
            counts.keys(),
            key=lambda tok: (-counts[tok], first_index[tok]),
        )
        return ranked[: max(1, top_k)]

    def process_project(self, project: Dict[str, Any]) -> str:
        """Combine and preprocess a project's title, domain, stack, and description."""
        if not isinstance(project, dict):
            return ""
        title = str(project.get("title", ""))
        domain = str(project.get("domain", ""))
        tech = project.get("technology_stack", [])
        if isinstance(tech, list):
            tech_text = " ".join(str(item) for item in tech)
        else:
            tech_text = str(tech)
        description = str(project.get("description", ""))

        # Weight title, domain, and technology stack alongside the description.
        combined = f"{title} {title} {domain} {domain} {tech_text} {description}"
        return self.preprocess(combined, max_repeats=3)

    def process_student_profile(self, profile: Dict[str, Any]) -> str:
        """Combine and preprocess a student profile dictionary into NLP-ready text."""
        if not isinstance(profile, dict):
            return ""

        fields: List[str] = []
        for key in ("domain_interest", "technical_skills", "preferred_technologies"):
            val = profile.get(key, [])
            if isinstance(val, list):
                fields.append(" ".join(str(item) for item in val))
            elif val:
                fields.append(str(val))

        # Domain interest gets an extra gentle signal when present.
        domain_val = profile.get("domain_interest", [])
        if isinstance(domain_val, list) and domain_val:
            fields.append(" ".join(str(item) for item in domain_val))
        elif isinstance(domain_val, str) and domain_val.strip():
            fields.append(domain_val)

        if profile.get("personal_interests"):
            fields.append(str(profile["personal_interests"]))
        if profile.get("department"):
            fields.append(str(profile["department"]))

        combined = " ".join(fields)
        return self.preprocess(combined, max_repeats=3)
