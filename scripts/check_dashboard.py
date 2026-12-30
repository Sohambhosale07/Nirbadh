"""Check a running Mumbai dashboard from the repo root with python -m scripts.check_dashboard.

The default verifies local direct dependencies, the served Vite assets and live HTTP
evidence. --api-only explicitly excludes the frontend. Neither mode verifies pixels.
"""

import argparse
import json
import re
import unittest
from html.parser import HTMLParser
from http.client import HTTPConnection
from pathlib import Path

from scripts.check_v1_reconciliation import REPO_ROOT, digest, verify_study_response
from tests import demo_evidence as demo

FRONTEND = REPO_ROOT / "frontend"
STUDY_PATH = REPO_ROOT / "data" / "studies" / "mumbai" / "study.json"
RESTORE = "ACT_BEST_212_DIR1"
LABELS = ("Run analysis", "Trip Explorer", "Detailed comparison", "Synthetic disruptions",
          "OpenStreetMap contributors", "BLRTransit Mumbai GTFS", "walking links only",
          "Failure severity", "Avoid mapped stairs", "Show mapped lighting", "Strengthen")


def read_json(path):
    return json.loads(path.read_text(encoding="utf-8"))


def check_dependencies(frontend):
    """Check installed direct versions separately from the presence of a dist folder."""
    package = read_json(frontend / "package.json")
    lock = read_json(frontend / "package-lock.json")["packages"]
    problems = []
    for group in ("dependencies", "devDependencies"):
        if package[group] != lock[""][group]:
            raise ValueError(f"{group} differ between package.json and package-lock.json")
        for name in package[group]:
            key = "node_modules/" + name
            expected = lock[key]["version"]
            path = frontend / key / "package.json"
            actual = read_json(path)["version"] if path.is_file() else "missing"
            if actual != expected:
                problems.append(f"{name} expected {expected}, found {actual}")
    if problems:
        raise ValueError("Run npm ci before building. " + ", ".join(problems))


class EntryPoints(HTMLParser):
    def __init__(self):
        super().__init__()
        self.scripts = []
        self.styles = []

    def handle_starttag(self, tag, attrs):
        attrs = dict(attrs)
        if tag == "script" and attrs.get("type") == "module":
            self.scripts.append(attrs.get("src"))
        if tag == "link" and attrs.get("rel") == "stylesheet":
            self.styles.append(attrs.get("href"))


def check_assets(dist, fetch):
    """Compare what FastAPI serves with local Vite output, including Inter fonts."""
    def compare(url, path):
        local = path.read_bytes()
        if not local or fetch(url) != local:
            raise ValueError(f"Empty or mismatched dashboard asset {url}")
        return local

    def asset(url, suffix):
        if (not url or not re.fullmatch(r"/assets/[\w.-]+", url)
                or not url.endswith(suffix)):
            raise ValueError(f"Expected local Vite {suffix} asset, got {url!r}")
        return compare(url, dist / url[1:])

    entry = EntryPoints()
    entry.feed(compare("/", dist / "index.html").decode("utf-8"))
    entry.close()
    if not entry.scripts or not entry.styles:
        raise ValueError("Expected Vite module and stylesheet in index.html")
    js = b"\n".join(asset(url, ".js") for url in entry.scripts)
    missing = [label for label in LABELS if label.encode() not in js]
    if missing:
        raise ValueError("Stale or changed dashboard. Missing " + ", ".join(missing))
    css = "\n".join(asset(url, ".css").decode("utf-8") for url in entry.styles)
    fonts = set(re.findall(r"""url\(\s*['"]?([^'")\s]+\.woff2)['"]?\s*\)""", css))
    if not any(url.startswith("/assets/inter-") for url in fonts):
        raise ValueError("No local Inter font found in built CSS")
    for url in sorted(fonts):
        asset(url, ".woff2")


class LiveEvidence(demo.DemoEvidence):
    """Include the existing BOTH run, matched means, residuals and pinned routes."""
    study_path = STUDY_PATH

    def test_served_study(self):
        study = read_json(self.study_path)
        self.assertEqual(digest(study), demo.V1_SHA256, "Wrong local Mumbai v1 bundle")
        verify_study_response(study, self.request("/study"))

    def test_usage_first_trip(self):
        # Establish the run independently of test order or a warm server cache.
        run = self.compare_one("BOTH")
        trip = self.request("/route", run_id=run["run_id"], set_id=demo.TATA,
                            origin_id="O_DADAR_E", facility_id="F_H_TATA",
                            request_id="dashboard-usage")
        self.assertEqual(trip["disrupted"]["status"], "no path")
        self.assertAlmostEqual(trip["recovered"]["minutes"], 17.9038)

    def compare_one(self, case):
        return self.request("/compare", case_id=case, slots=1, request_id="dashboard-" + case,
                            policy_version="V1.0", mode="standard", weight_profile="equal_locations")

    def test_transit_control(self):
        # Nearest categories can tie while a named journey becomes slower.
        run = self.compare_one("TRANSIT")
        self.assertEqual(run["maximum_cas"], 0)
        self.assertIsNone(run["blocked_reason"])
        for role in ("recommended", "usage_first"):
            self.assertCountEqual(run["roles"][role], [[], [RESTORE]])
        self.assertCountEqual([r["set_id"] for r in run["rows"]], ["none", RESTORE])
        for row in run["rows"]:
            plan = row["set_id"]
            with self.subTest(plan=plan):
                self.assertEqual((row["cas"], row["rb"], row["uses"]), (0, 0, 0))
                self.assertIsNone(row["retention"])
                self.assertEqual(row["retention_null_reason"], "no critical gain possible")
                bus = ["BEST_212_DIR1"]
                restored = plan == RESTORE
                self.check_trip(run, plan, "F_H_TB",
                                (29.7552, 34.9278, 29.7552 if restored else 34.9278),
                                (bus, [], bus if restored else []))
                self.check_trip(run, plan, "F_S_BARADEVI", (31.4313,) * 3,
                                (["BEST_C40_DIR1"],) * 3)

    def check_trip(self, run, plan, site, times, boardings):
        route = self.request("/route", run_id=run["run_id"], set_id=plan, origin_id="O_DADAR_W",
                             facility_id=site, request_id=f"dashboard-{plan}-{site}")
        for state, minutes, buses in zip(demo.STATES, times, boardings):
            trip = route[state]
            self.assertEqual(trip["status"], "reachable")
            self.assertAlmostEqual(trip["minutes"], minutes, msg=f"{site} {state}")
            self.assertEqual([e["asset"] for e in trip["edges"] if e["kind"] == "board"], buses)


class FrontendEvidence(unittest.TestCase):
    port = 8000

    def test_dependencies(self):
        check_dependencies(FRONTEND)

    def test_served_dashboard(self):
        def fetch(url):
            connection = HTTPConnection("127.0.0.1", self.port, timeout=30)
            try:
                connection.request("GET", url)
                response = connection.getresponse()
                self.assertEqual(response.status, 200, url)
                return response.read()
            finally:
                connection.close()

        check_assets(FRONTEND / "dist", fetch)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--port", type=int, default=8000, help="FastAPI port on 127.0.0.1")
    parser.add_argument("--study", type=Path, default=STUDY_PATH)
    parser.add_argument("--api-only", action="store_true", help="Exclude all frontend checks")
    args = parser.parse_args()
    if not 1 <= args.port <= 65535:
        parser.error("port must be between 1 and 65535")
    suite = unittest.defaultTestLoader.loadTestsFromTestCase(LiveEvidence)
    for test in suite:
        test.port = args.port
        test.study_path = args.study
    if args.api_only:
        print("API ONLY. Frontend dependencies and served assets are unverified.", flush=True)
    else:
        for test in unittest.defaultTestLoader.loadTestsFromTestCase(FrontendEvidence):
            test.port = args.port
            suite.addTest(test)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    return 0 if result.wasSuccessful() and not result.skipped else 1


if __name__ == "__main__":
    raise SystemExit(main())
