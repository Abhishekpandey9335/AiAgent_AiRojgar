import io
import os
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.test import SimpleTestCase, override_settings
from docx import Document

from . import db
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
