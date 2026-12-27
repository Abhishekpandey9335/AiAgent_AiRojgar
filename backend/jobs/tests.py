import io
import os
import random
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from docx import Document

from . import db, rag, semantic
from .management.commands.seed_jobs import make_rows


class ApiTests(SimpleTestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.folder = tempfile.TemporaryDirectory()
        cls.patches = [patch.object(db, "db_path", lambda: os.path.join(cls.folder.name, "t.sqlite3")),
                       patch.dict(os.environ, {"GROQ_API_KEY": ""})]
        for p in cls.patches:
            p.start()
        db.rebuild(make_rows(3000))

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        cls.folder.cleanup()
        super().tearDownClass()

    def test_chat_filters_by_city_and_type(self):
        data = self.client.post("/api/chat/", {"message": "python internship in Pune"},
                                content_type="application/json").json()
        self.assertTrue(data["jobs"])
        for job in data["jobs"]:
            self.assertEqual((job["city"], job["type"]), ("Pune", "Internship"))

    def test_notes_answer(self):
        data = self.client.post("/api/chat/", {"message": "SQL notes do"}, content_type="application/json").json()
        self.assertIn("SQL", data["reply"])

    def test_resume_match(self):
        doc, buffer = Document(), io.BytesIO()
        doc.add_paragraph("Fresher. Skills: Java, Spring Boot, SQL, Git, REST API, DSA. Lives in Noida.")
        doc.save(buffer)
        data = self.client.post("/api/resume/", {"file": SimpleUploadedFile("cv.docx", buffer.getvalue())}).json()
        self.assertTrue(data["jobs"])
        self.assertTrue(data["jobs"][0]["reasons"])
        self.assertTrue(all(j["min_exp"] == 0 for j in data["jobs"]))

    def test_bad_inputs(self):
        bad = SimpleUploadedFile("cv.pdf", b"not a pdf")
        self.assertEqual(self.client.post("/api/resume/", {"file": bad}).status_code, 400)
        self.assertEqual(self.client.get("/api/jobs/?q=%22%27)(*&page=abc").status_code, 200)


def fake_embed(texts):
    """Offline stand-in for the model: tests the pipeline, not the model quality."""
    words = ["backend", "server", "android", "mobile", "dashboards", "resume"]
    # Small per-text noise: thousands of identical vectors would make the HNSW index unreliable.
    return [[1.0 if w in t.lower() else 0.0 for w in words]
            + [random.Random(f"{t}{i}").random() * 0.1 for i in range(8)] for t in texts]


class SemanticTests(SimpleTestCase):
    def test_meaning_based_match_uses_vector_db(self):
        folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        self.addCleanup(folder.cleanup)
        with patch.object(db, "db_path", lambda: os.path.join(folder.name, "t.sqlite3")), \
                patch.object(semantic, "index_dir", lambda: os.path.join(folder.name, "chroma")), \
                patch.object(semantic, "embed", fake_embed), \
                patch.dict(os.environ, {"GROQ_API_KEY": "", "VECTOR_SEARCH": "on"}):
            semantic._client.cache_clear()
            db.rebuild(make_rows(2000))
            semantic.build(db.query("SELECT DISTINCT title, skills FROM job"), rag.NOTES)
            jobs = rag.answer("I want to make mobile things")["jobs"]
            self.assertTrue(jobs)
            self.assertTrue(all(j["title"].startswith("Android Developer") for j in jobs))
            self.assertEqual(rag.answer("hello")["jobs"], [])
        semantic._client.cache_clear()
