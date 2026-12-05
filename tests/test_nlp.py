"""Unit tests for the NLTK-based NLP preprocessing pipeline."""

import unittest

from project_selector.nlp_processor import NLPProcessor


class TestNLPProcessor(unittest.TestCase):
    """Tests text cleaning, tokenization, stop-word removal, lemmatization, and edge cases."""

    def setUp(self) -> None:
        self.nlp = NLPProcessor(auto_download=False)

    def test_empty_and_none_input(self) -> None:
        self.assertEqual(self.nlp.preprocess(""), "")
        self.assertEqual(self.nlp.preprocess("   "), "")
        self.assertEqual(self.nlp.preprocess(None), "")
        self.assertEqual(self.nlp.extract_keywords(""), [])

    def test_lowercase_and_special_characters(self) -> None:
        raw = "AI-Powered!! Chatbot??? Using @NLTK & #Python 2026!!!"
        cleaned = self.nlp.clean_text(raw)
        self.assertEqual(cleaned, cleaned.lower())
        self.assertNotIn("!", cleaned)
        self.assertNotIn("@", cleaned)
        self.assertNotIn("#", cleaned)
        processed = self.nlp.preprocess(raw)
        self.assertIn("chatbot", processed)
        self.assertIn("python", processed)

    def test_tokenization_and_stopword_removal(self) -> None:
        tokens = self.nlp.tokenize("the model is for predicting traffic in a smart city")
        filtered = self.nlp.remove_stopwords(tokens)
        self.assertNotIn("the", filtered)
        self.assertNotIn("is", filtered)
        self.assertNotIn("for", filtered)
        self.assertIn("traffic", filtered)
        self.assertIn("smart", filtered)
        self.assertIn("city", filtered)

    def test_repeated_words_are_capped(self) -> None:
        tokens = self.nlp.preprocess_tokens("python python python python python flask", max_repeats=2)
        self.assertLessEqual(tokens.count("python"), 2)
        self.assertIn("flask", tokens)

    def test_multiword_topics_and_keywords(self) -> None:
        text = "Fake News Detection using Natural Language Processing and Sentiment Analysis"
        keywords = self.nlp.extract_keywords(text, top_k=6)
        self.assertTrue(len(keywords) >= 3)
        self.assertIn("fake", keywords)
        self.assertIn("news", keywords)


if __name__ == "__main__":
    unittest.main()
