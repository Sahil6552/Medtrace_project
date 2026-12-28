"""Protect workspace selection and visible branding across releases."""
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest

from fastapi.testclient import TestClient
from app import app
from profiles import workspace


class LocalWorkspace(unittest.TestCase):
    def setUp(self):
        home = TemporaryDirectory()
        self.addCleanup(home.cleanup)
        self.home = Path(home.name)
        self.current = self.home / ".medtrace" / "workspace.db"
        self.old = self.home / ".scanplus-pro" / "workspace.db"

    def test_clean_install(self):
        self.assertEqual(workspace(self.home, {}), (self.current, "medtrace"))

    def test_existing_history_and_cookies(self):
        self.old.parent.mkdir()
        self.old.touch()
        self.assertEqual(workspace(self.home, {}), (self.old, "scanplus_pro"))
        self.assertFalse(self.current.exists())

    def test_current_database_has_priority(self):
        for location in (self.current, self.old):
            location.parent.mkdir()
            location.touch()
        self.assertEqual(workspace(self.home, {}), (self.current, "medtrace"))
        self.assertEqual(workspace(self.home, {"MEDTRACE_DB": str(self.old)})[0], self.old)

    def test_database_override(self):
        override = self.home / "samples.db"
        env = {"SCANPLUS_DB": str(override)}
        self.assertEqual(workspace(self.home, env), (override, "scanplus_pro"))
        env["MEDTRACE_DB"] = str(self.current)
        self.assertEqual(workspace(self.home, env), (self.current, "medtrace"))

    def test_rx_history_and_explicit_selection(self):
        rx_path = self.home / ".rxlens" / "workspace.db"
        for path in (rx_path, self.old):
            path.parent.mkdir()
            path.touch()
        self.assertEqual(workspace(self.home, {}), (rx_path, "rxlens"))
        self.assertEqual(workspace(self.home, {"MEDTRACE_DB": str(self.old)}), (self.old, "scanplus_pro"))
        self.current.parent.mkdir()
        self.current.touch()
        self.assertEqual(workspace(self.home, {}), (self.current, "medtrace"))
        self.assertEqual(workspace(self.home, {"MEDTRACE_DB": str(rx_path)}), (rx_path, "rxlens"))

    def test_legacy_custom_paths(self):
        alternate = self.home / "archive.db"
        env = {"RXLENS_DB": str(alternate)}
        self.assertEqual(workspace(self.home, env), (alternate, "rxlens"))
        env["MEDTRACE_DB"] = str(self.current)
        self.assertEqual(workspace(self.home, env), (self.current, "medtrace"))

    def test_product_name_and_pdf_download(self):
        with TestClient(app) as client:
            html = client.get("/").text
            self.assertIn("<title>MedTrace", html)
            self.assertIn("Med<b>Trace</b>", html)
            self.assertEqual(client.get("/web/mark.svg").status_code, 200)
            self.assertIn("MedTrace-example.pdf", client.get("/sample.pdf").headers["content-disposition"])


if __name__ == "__main__":
    unittest.main()
