"""Offline negative controls for scripts.check_dashboard. No npm or server needed."""

import json
import tempfile
import unittest
from pathlib import Path

from scripts import check_dashboard as dashboard


class DashboardChecks(unittest.TestCase):
    def setUp(self):
        temp = tempfile.TemporaryDirectory()
        self.addCleanup(temp.cleanup)
        self.frontend = Path(temp.name)
        self.dist = self.frontend / "dist"
        self.files = {
            "/": (b'<script type="module" src="/assets/app.js"></script>'
                  b'<link rel="stylesheet" href="/assets/app.css">'),
            "/assets/app.js": "\n".join(dashboard.LABELS).encode(),
            "/assets/app.css": b'@font-face{src:url("/assets/inter-latin.woff2")}',
            "/assets/inter-latin.woff2": b"test font bytes",
        }
        for url, body in self.files.items():
            self.write_asset(url, body)

    def write_asset(self, url, content):
        path = self.dist / (url[1:] or "index.html")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        self.files[url] = content

    def assets(self):
        dashboard.check_assets(self.dist, self.files.__getitem__)

    def setup_packages(self):
        package = {"dependencies": {"@example/font": "1.0.0"}, "devDependencies": {"tool": "^2"}}
        lock = {"": package}
        for name, version in (("@example/font", "1.0.0"), ("tool", "2.3.1")):
            key = "node_modules/" + name
            lock[key] = {"version": version}
            directory = self.frontend / key
            directory.mkdir(parents=True)
            (directory / "package.json").write_text(json.dumps(lock[key]), encoding="utf-8")
        (self.frontend / "package.json").write_text(json.dumps(package), encoding="utf-8")
        (self.frontend / "package-lock.json").write_text(
            json.dumps({"packages": lock}), encoding="utf-8")

    def test_matching_versions_and_assets(self):
        self.setup_packages()
        dashboard.check_dependencies(self.frontend)
        self.assets()

    def test_lockfile_disagreement(self):
        self.setup_packages()
        path = self.frontend / "package.json"
        path.write_text(path.read_text(encoding="utf-8").replace("^2", "^3"), encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "devDependencies differ"):
            dashboard.check_dependencies(self.frontend)

    def test_missing_font_and_wrong_tool_version(self):
        self.setup_packages()
        modules = self.frontend / "node_modules"
        (modules / "@example/font/package.json").unlink()
        (modules / "tool/package.json").write_text('{"version":"2.3.2"}', encoding="utf-8")
        with self.assertRaisesRegex(ValueError, "font expected 1.0.0, found missing.*found 2.3.2"):
            dashboard.check_dependencies(self.frontend)

    def test_old_bundle_on_disk_and_server(self):
        self.write_asset("/assets/app.js", b"Apply / No action baseline")
        with self.assertRaisesRegex(ValueError, "Missing Run analysis"):
            self.assets()

    def test_server_mismatch_for_each_asset(self):
        for url, body in self.files.copy().items():
            with self.subTest(url=url):
                self.files[url] = b"incorrect response"
                with self.assertRaisesRegex(ValueError, "mismatched dashboard asset"):
                    self.assets()
                self.files[url] = body

    def test_diagnostic_font_fallback(self):
        self.write_asset("/assets/app.css", b"body{font-family: system-ui}")
        with self.assertRaisesRegex(ValueError, "No local Inter"):
            self.assets()

    def test_excludes_nonlocal_scripts(self):
        entry = self.files["/"]
        for name in (b"//example.invalid/app.js", b"/assets/../app.js", b"/src/main.tsx"):
            with self.subTest(name=name):
                self.write_asset("/", entry.replace(b"/assets/app.js", name))
                with self.assertRaisesRegex(ValueError, "Expected local Vite"):
                    self.assets()

    def test_missing_attribution(self):
        js = self.files["/assets/app.js"]
        self.write_asset("/assets/app.js", js.replace(b"OpenStreetMap contributors", b""))
        with self.assertRaisesRegex(ValueError, "OpenStreetMap contributors"):
            self.assets()
