import io
import os
import random
import tempfile
from unittest.mock import patch

from django.core.files.uploadedfile import SimpleUploadedFile
from django.core.cache import cache
from django.test import SimpleTestCase, TestCase
from docx import Document
from rest_framework.test import APIClient

from jobs import db
from jobs.management.commands.seed_jobs import make_rows
from rag import embeddings, knowledge, uploads, vector_store
from rag.ingestion import loaders
from rag.intent import wants_jobs
from rag.pipeline import redact

SID = "test-session-0000000001"


def fake_embed(texts):
    """Offline stand-in for the model: tests the pipeline, not the model quality."""
    words = ["backend", "server", "android", "mobile", "dashboards", "zebra"]
    return [[1.0 if w in t.lower() else 0.0 for w in words]
            + [random.Random(f"{t}{i}").random() * 0.1 for i in range(8)] for t in texts]


class IntentTests(SimpleTestCase):
    def test_jobs_only_when_asked(self):
        for text in ["Java fresher jobs in Noida", "any vacancy for data analyst?", "python internship in Pune",
                     "I am looking for server side work", "show me react openings", "mujhe naukri chahiye"]:
            self.assertTrue(wants_jobs(text), text)
        for text in ["hi", "thank you", "what is Java?", "DSA roadmap notes", "how to get a job in AI?",
                     "interview tips for freshers", "explain REST API", "resume tips"]:
            self.assertFalse(wants_jobs(text), text)
        self.assertTrue(wants_jobs("Pune me?", had_jobs_before=True))
        self.assertFalse(wants_jobs("Pune me?"))

    def test_safety_helpers(self):
        for url in ["http://127.0.0.1:8000", "http://localhost/x", "http://169.254.169.254/", "file:///etc/passwd",
                    "http://192.168.1.1"]:
            with self.assertRaises(ValueError):
                loaders.check_public_url(url)
        self.assertEqual(redact("a.b@mail.com 9876543210"), "[email] [phone]")


class ApiTests(TestCase):
    @classmethod
    def setUpClass(cls):
        super().setUpClass()
        cls.folder = tempfile.TemporaryDirectory(ignore_cleanup_errors=True)
        cls.patches = [patch.object(db, "db_path", lambda: os.path.join(cls.folder.name, "t.sqlite3")),
                       patch.object(vector_store, "index_dir", lambda: os.path.join(cls.folder.name, "chroma")),
                       patch.object(embeddings, "embed", fake_embed),
                       patch.dict(os.environ, {"GROQ_API_KEY": "", "VECTOR_SEARCH": "on"})]
        for p in cls.patches:
            p.start()
        vector_store._client.cache_clear()
        db.rebuild(make_rows(3000))
        knowledge.build()

    @classmethod
    def tearDownClass(cls):
        for p in cls.patches:
            p.stop()
        vector_store._client.cache_clear()
        cls.folder.cleanup()
        super().tearDownClass()

    def setUp(self):
        cache.clear()
        self.client = self.signed_in("asha")

    def signed_in(self, username):
        client = APIClient()
        token = client.post("/api/auth/signup/", {"username": username, "password": "Str0ng-pass-99"},
                            format="json").json()["token"]
        client.credentials(HTTP_AUTHORIZATION=f"Token {token}")
        return client

    def chat(self, message, **extra):
        cache.clear()
        return self.client.post("/api/chat/", {"message": message, "session_id": SID, **extra},
                                format="json").json()

    def upload(self, name, content):
        cache.clear()
        return self.client.post("/api/files/", {"session_id": SID, "file": SimpleUploadedFile(name, content)})

    def key(self):
        from django.contrib.auth.models import User
        return f"{User.objects.get(username='asha').pk}:{SID}"

    def tearDown(self):
        uploads.clear(self.key())

    def test_chat_without_and_with_jobs(self):
        self.assertEqual(self.chat("hello")["jobs"], [])
        self.assertEqual(self.chat("SQL notes do")["jobs"], [])
        jobs = self.chat("python internship in Pune")["jobs"]
        self.assertTrue(jobs)
        self.assertTrue(all((j["city"], j["type"]) == ("Pune", "Internship") for j in jobs))
        self.assertEqual(self.chat("python internship in Pune", plugins={"jobs": False})["jobs"], [])

    def test_meaning_based_job_search(self):
        jobs = self.chat("I am looking for mobile work")["jobs"]
        self.assertTrue(jobs)
        self.assertTrue(all(j["title"].startswith("Android Developer") for j in jobs))

    def test_document_rag(self):
        text = ("Company handbook. " * 150 + "The zebra policy allows 12 leaves. " + "Other rules. " * 150).encode()
        info = self.upload("handbook.txt", text).json()
        self.assertGreater(info["chunks"], 5)
        data = self.chat("what does the zebra policy say", files=[info["id"]])
        self.assertEqual(data["sources"][0], "handbook.txt")
        self.assertEqual(data["jobs"], [])
        hit = uploads.retrieve(self.key(), uploads.files(self.key(), [info["id"]]), "zebra policy")
        self.assertIn("zebra", " ".join(chunk for _, chunk in hit))

    def test_resume_upload_gives_jobs_with_reasons(self):
        doc, buffer = Document(), io.BytesIO()
        doc.add_paragraph("Education: B.Tech. Skills: Java, Spring Boot, SQL, Git, REST API, DSA. Lives in Noida.")
        doc.save(buffer)
        info = self.upload("cv.docx", buffer.getvalue()).json()
        self.assertTrue(info["is_resume"])
        data = self.chat("", files=[info["id"]], new_files=[info["id"]])
        self.assertTrue(data["jobs"][0]["reasons"])
        self.assertEqual(self.chat("summarize my resume", files=[info["id"]])["jobs"], [])

    def test_bad_inputs_and_expiry(self):
        self.assertEqual(self.upload("cv.pdf", b"not a pdf").status_code, 400)
        self.assertEqual(self.upload("a.exe", b"x" * 100).status_code, 400)
        self.assertEqual(self.upload("a.png", b"x" * 100).status_code, 400)
        self.assertEqual(self.chat("").get("jobs"), None)
        self.assertIn("expired", self.chat("hi", files=["gone"])["reply"])

    def test_history_is_saved_per_user(self):
        first = self.chat("java jobs in Pune")
        chat_id = first["conversation"]["id"]
        self.chat("Noida me?", conversation_id=chat_id)
        saved = self.client.get(f"/api/conversations/{chat_id}/").json()
        self.assertEqual([m["role"] for m in saved["messages"]], ["user", "bot", "user", "bot"])
        self.assertTrue(saved["messages"][1]["jobs"])
        self.assertTrue(all(j["city"] == "Noida" for j in saved["messages"][3]["jobs"]))
        self.assertEqual(len(self.client.get("/api/conversations/").json()), 1)

        other = self.signed_in("ravi")
        self.assertEqual(other.get("/api/conversations/").json(), [])
        for response in (other.get(f"/api/conversations/{chat_id}/"), other.delete(f"/api/conversations/{chat_id}/"),
                         other.post("/api/chat/", {"message": "hi", "conversation_id": chat_id}, format="json")):
            self.assertEqual(response.status_code, 404)

        renamed = self.client.patch(f"/api/conversations/{chat_id}/", {"title": "My search"}, format="json")
        self.assertEqual(renamed.json()["title"], "My search")
        self.assertEqual(self.client.delete(f"/api/conversations/{chat_id}/").status_code, 204)
        self.assertEqual(self.client.get("/api/conversations/").json(), [])

    def test_login_and_logout(self):
        anonymous = APIClient()
        self.assertEqual(anonymous.get("/api/conversations/").status_code, 401)
        self.assertEqual(anonymous.post("/api/chat/", {"message": "hi"}, format="json").status_code, 401)
        bad = anonymous.post("/api/auth/signup/", {"username": "meena", "password": "123"}, format="json")
        self.assertEqual(bad.status_code, 400)
        wrong = anonymous.post("/api/auth/login/", {"username": "asha", "password": "nope"}, format="json")
        self.assertEqual(wrong.status_code, 400)
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 204)
        self.assertEqual(self.client.get("/api/auth/me/").status_code, 401)

    def test_mock_interview_is_saved(self):
        setup = {"role": "Java Developer", "level": "Fresher"}
        from django.core.files.uploadedfile import SimpleUploadedFile
        resume = SimpleUploadedFile("cv.txt", b"Skills: Java, Spring Boot, SQL. Projects: shop app. B.Tech. a@b.com")
        screened = self.client.post("/api/screening/", {"role": "Java Developer", "file": resume}, format="multipart").json()
        self.assertTrue(screened["passed"])
        setup["screening"] = screened["token"]
        first = self.client.post("/api/interview/question/", {**setup, "asked": []}, format="json").json()["question"]
        second = self.client.post("/api/interview/question/", {**setup, "asked": [first]}, format="json").json()
        self.assertNotEqual(first, second["question"])
        result = self.client.post("/api/interview/answer/", {**setup, "question": first, "answer": "My project"},
                                  format="json").json()
        self.assertIsNone(result["score"])
        saved = self.client.post("/api/interview/finish/", {**setup, "items": [
            {"question": first, "answer": "My project", "score": 4, "feedback": "Add detail."}]}, format="json").json()
        messages = self.client.get(f"/api/conversations/{saved['id']}/").json()["messages"]
        self.assertIn("Overall score: 4.0 / 10", messages[-1]["text"])
        bad = self.client.post("/api/interview/question/", {"role": ["x"], "level": "Fresher"}, format="json")
        self.assertEqual(bad.status_code, 400)
        self.assertEqual(APIClient().get("/api/interview/").status_code, 401)
