from unittest import TestCase
from unittest.mock import patch
from types import SimpleNamespace

from fastapi.testclient import TestClient

from app.config import LOCAL_ORIGINS, RuntimeSettings
from app.main import app


class RuntimeConfigTests(TestCase):
    def test_local_defaults_and_database_override(self):
        self.assertEqual(RuntimeSettings.from_env({}).database_url, "sqlite:///./infinity_erp.db")
        self.assertEqual(RuntimeSettings.from_env({}).cors_origins, LOCAL_ORIGINS)
        legacy = {"INFINITY_DATABASE_URL": "sqlite:///legacy.db"}
        self.assertEqual(RuntimeSettings.from_env(legacy).database_url, "sqlite:///legacy.db")
        current = RuntimeSettings.from_env({**legacy, "DATABASE_URL": "sqlite:///current.db"})
        self.assertEqual(current.database_url, "sqlite:///current.db")

    def test_production_validation(self):
        env = {
            "OVELAH_ENV": "production",
            "DATABASE_URL": "postgresql://qa:synthetic-secret@database/ovelah",
            "CORS_ORIGINS": "https://portal.example.com/, https://erp.example.com",
            "OVELAH_STORAGE_DIR": "/tmp/ovelah",
        }
        result = RuntimeSettings.from_env(env)
        self.assertEqual(result.database_url, "postgresql+psycopg://qa:synthetic-secret@database/ovelah")
        self.assertNotIn("synthetic-secret", repr(result))
        self.assertEqual(result.cors_origins, ("https://portal.example.com", "https://erp.example.com"))
        for field, bad in [
            ("DATABASE_URL", ""), ("DATABASE_URL", "sqlite:///production.db"),
            ("CORS_ORIGINS", "*"), ("CORS_ORIGINS", "http://portal.example.com"),
            ("CORS_ORIGINS", "https://user:secret@portal.example.com"),
            ("CORS_ORIGINS", "https://portal.example.com/path"), ("OVELAH_STORAGE_DIR", ""),
        ]:
            with self.subTest(field=field):
                with self.assertRaises(RuntimeError):
                    RuntimeSettings.from_env({**env, field: bad})

    def test_browser_preflight_enforces_origin(self):
        with TestClient(app) as client:
            headers = {"Access-Control-Request-Method": "POST",
                       "Access-Control-Request-Headers": "Content-Type"}
            allowed = client.options("/auth/login", headers={**headers, "Origin": LOCAL_ORIGINS[0]})
            self.assertEqual(allowed.status_code, 200)
            self.assertEqual(allowed.headers["access-control-allow-origin"], LOCAL_ORIGINS[0])
            denied = client.options("/auth/login", headers={**headers, "Origin": "https://unlisted.example"})
            self.assertEqual(denied.status_code, 400)
            self.assertNotIn("access-control-allow-origin", denied.headers)

    def test_production_requires_named_sessions(self):
        production = SimpleNamespace(production=True)
        with patch("app.auth.settings", production), TestClient(app) as client:
            with patch("app.routes.auth.throttle"):
                login = client.post("/auth/login", json={"company": "IES", "password": "sample"})
            self.assertEqual(login.status_code, 404)
            self.assertEqual(client.get("/customers/", headers={"Authorization": "Bearer sample"}).status_code, 401)
            self.assertEqual(client.get("/customers/?token=sample").status_code, 401)
