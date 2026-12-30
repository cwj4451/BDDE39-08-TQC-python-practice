import unittest
from unittest.mock import patch

from app import create_app, normalize
from app.models.catalog import Catalog
from app.services.runner import DockerRunner, RunnerUnavailable


class FakeRunner:
    def __init__(self, result):
        self.result = result
        self.calls = []

    def run(self, code, stdin, files, check_files=()):
        self.calls.append((code, stdin, files, check_files))
        return self.result


class AppTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = Catalog()

    def client(self, runner):
        return create_app(self.catalog, runner).test_client()

    def test_catalog_and_pages(self):
        self.assertEqual(len(self.catalog.list()), 90)
        self.assertTrue(all(self.catalog.get(p["id"])["cases"] for p in self.catalog.list()))
        client = self.client(FakeRunner({}))
        self.assertEqual(client.get("/").status_code, 200)
        self.assertEqual(len(client.get("/api/problems").json), 90)
        for problem in self.catalog.list():
            self.assertEqual(client.get("/problems/" + problem["id"]).status_code, 200)
        self.assertEqual(client.get("/problems/nope").status_code, 404)

    def test_run_and_validation(self):
        runner = FakeRunner({"status": "OK", "stdout": "hello\n", "stderr": ""})
        client = self.client(runner)
        response = client.post("/api/problems/1-01/run", json={"code": "print('hello')", "stdin": ""})
        self.assertEqual(response.json["stdout"], "hello\n")
        self.assertEqual(client.post("/api/problems/1-01/run", json={}).status_code, 400)
        self.assertEqual(client.post("/api/problems/nope/run", json={"code": ""}).status_code, 404)
        self.assertEqual(client.post("/api/problems/1-01/run", json={"code": "x" * 65537}).status_code, 400)

    def test_lazy_detail_and_public_fields(self):
        client = self.client(FakeRunner({}))
        index = client.get("/api/problems").json
        self.assertEqual(set(index[0]), {"id", "number", "title", "category", "category_name", "points"})
        shell = client.get("/problems/2-01").get_data(as_text=True)
        self.assertNotIn(self.catalog.get("2-01")["starter"], shell)
        detail = client.get("/api/problems/2-01").json
        self.assertIn("statement", detail)
        self.assertIn("starter", detail)
        self.assertNotIn("hidden_cases", detail)
        self.assertNotIn("files", detail)
        self.assertEqual(client.get("/api/problems/not-found").status_code, 404)

    def test_judge_hidden_cases(self):
        runner = FakeRunner({"status": "OK", "stdout": "8 is an even number.\n", "stderr": ""})
        response = self.client(runner).post("/api/problems/2-01/judge", json={"code": "pass"})
        self.assertEqual(response.json["status"], "Failed")
        problem = self.catalog.get("2-01")
        self.assertEqual(len(runner.calls), len(problem["cases"]) + len(problem["hidden_cases"]))
        self.assertNotIn("stdout", response.json["cases"][0])
        self.assertEqual(response.json["cases"][-1]["status"], "Wrong Answer")

    def test_file_judging(self):
        case = self.catalog.get("9-01")["cases"][0]
        runner = FakeRunner({"status": "OK", "stdout": "", "files": case["files"]})
        app = create_app(self.catalog, runner)
        app.config["CHECK_OUTPUT_FILES"] = True
        response = app.test_client().post("/api/problems/9-01/judge", json={"code": "pass"})
        self.assertEqual(response.json["status"], "Failed")
        self.assertEqual(runner.calls[0][3], ["write.txt"])

    def test_file_check_disabled_by_default(self):
        runner = FakeRunner({"status": "OK", "stdout": ""})
        response = self.client(runner).post("/api/problems/9-01/judge", json={"code": "pass"})
        self.assertEqual(response.json["status"], "Accepted")
        self.assertEqual(runner.calls[0][3], [])

    def test_unavailable(self):
        with patch("app.services.runner.shutil.which", return_value=None):
            with self.assertRaises(RunnerUnavailable):
                DockerRunner().run("pass", "", {})
        class Unavailable:
            def run(self, *args):
                raise RunnerUnavailable("Docker unavailable")
        response = self.client(Unavailable()).post("/api/problems/1-01/run", json={"code": "pass"})
        self.assertEqual(response.status_code, 503)

    def test_normalization_preserves_spaces(self):
        self.assertEqual(normalize("a\r\nb\r\n"), "a\nb")
        self.assertNotEqual(normalize("a \n"), normalize("a"))


if __name__ == "__main__":
    unittest.main()
