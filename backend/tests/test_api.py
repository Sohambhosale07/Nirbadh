"""Tests for Soham's P0-T3 Contract C (Proposed) backend scaffold.

Verifies the 12 proposed Contract C decisions against the synthetic hand
fixture (data/fixtures/hand/study.json), including strict 503 vs 422 error
precedence, action filtering per case, leg aggregation, blocked coverage,
zero max CAS, caching, and restart behavior.
"""

from __future__ import annotations

import copy
import json
import tempfile
import unittest
from pathlib import Path

try:
    from fastapi.testclient import TestClient
    from backend import CONTRACT_C_STATUS, create_app
    from backend.app import DEFAULT_HAND_STUDY, REPO_ROOT
    from nirbadh.recovery import compare as engine_compare
    from scripts.validate_study import validate_contract_a
    _BACKEND_DEPS_OK = True
except ImportError:  # Allows stdlib-only `unittest discover` runs when backend deps are absent.
    TestClient = None  # type: ignore[assignment]
    CONTRACT_C_STATUS = "frozen"
    create_app = None  # type: ignore[assignment]
    DEFAULT_HAND_STUDY = Path("data/fixtures/hand/study.json")
    REPO_ROOT = Path(".")
    engine_compare = None  # type: ignore[assignment]
    validate_contract_a = None  # type: ignore[assignment]
    _BACKEND_DEPS_OK = False

MUMBAI_STUDY = REPO_ROOT / "data" / "derived" / "mumbai" / "study.json"
EXAMPLES_DIR = REPO_ROOT / "backend" / "examples"


def _load_hand_raw() -> dict:
    return json.loads(DEFAULT_HAND_STUDY.read_text(encoding="utf-8"))


@unittest.skipUnless(_BACKEND_DEPS_OK, "Install backend/requirements.txt to run Contract C API tests")
class ContractCScaffoldTests(unittest.TestCase):
    def setUp(self) -> None:
        self.app = create_app(study_path=DEFAULT_HAND_STUDY, frontend_dist=None)
        self.client = TestClient(self.app)

    def test_contract_is_frozen_after_pr8_approval(self) -> None:
        self.assertEqual(CONTRACT_C_STATUS, "frozen")
        self.assertIn("Frozen", self.app.title)

    def test_get_study_hand_fixture_and_gzip(self) -> None:
        resp = self.client.get("/study", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("content-encoding"), "gzip")
        body = resp.json()
        self.assertEqual(body["study_id"], "hand-case-synthetic")
        self.assertEqual(body["revision"], "v1")
        self.assertEqual(len(body["study_sha256"]), 64)
        self.assertEqual(len(body["origins"]), 3)
        self.assertEqual(len(body["facilities"]), 3)
        self.assertEqual(len(body["failures"]), 3)
        self.assertEqual([c["case_id"] for c in body["cases"]], ["STREET", "TRANSIT", "BOTH"])
        self.assertEqual([c["id"] for c in body["cases"]], ["STREET", "TRANSIT", "BOTH"])
        for case in body["cases"]:
            self.assertEqual(set(case.keys()), {"case_id", "id", "label", "level", "failure_ids", "failures"})
            self.assertEqual(case["id"], case["case_id"])
            self.assertEqual(case["failures"], case["failure_ids"])
        self.assertEqual(body["proof_trips"], [])
        self.assertEqual(len(body["edge_feature_map"]), 24)
        self.assertEqual(
            [(row["target"], row["label"]) for row in body["criticality"]],
            [("R", "R"), ("U", "Transit U"), ("G", "G"), ("T", "Transit T")],
        )
        for row in body["criticality"]:
            self.assertNotIn("closure", row["label"].lower())
            self.assertNotIn("suspension", row["label"].lower())
        self.assertEqual(body["gaps"], [])
        self.assertEqual(body["absent"], [])

    def test_compare_hand_both_slots_1_and_cache_echo(self) -> None:
        req = {
            "study_id": "hand-case-synthetic",
            "revision": "v1",
            "case_id": "BOTH",
            "level": "default",
            "slots": 1,
            "policy_version": "V1.0",
            "mode": "standard",
            "weight_profile": "equal_locations",
            "clock_ref": None,
            "request_id": "hand-001",
        }
        first = self.client.post("/compare", json=req)
        self.assertEqual(first.status_code, 200)
        data = first.json()
        self.assertEqual(data["request_id"], "hand-001")
        self.assertEqual(data["execution_mode"], "live")
        self.assertEqual(data["weight_profile"], "equal_locations")
        self.assertEqual(data["weight_profile_label"], "equal locations")
        self.assertEqual(data["maximum_cas"], 5.0)
        self.assertEqual(data["roles"]["recommended"], [["R"]])
        self.assertEqual(data["roles"]["raw"], [["R"]])
        self.assertEqual(data["roles"]["usage_first"], [["G"]])
        self.assertIsNone(data["blocked_reason"])
        self.assertEqual(data["baseline"]["reachable_pairs"], 9)
        self.assertEqual(data["disrupted"]["reachable_pairs"], 4)
        self.assertEqual(len(data["impact_from_baseline"]["lost_pairs"]), 5)

        rows_by_id = {row["set_id"]: row for row in data["rows"]}
        self.assertEqual(set(rows_by_id), {"none", "G", "R", "U"})
        row_r = rows_by_id["R"]
        self.assertEqual((row_r["cas"], row_r["esc"], row_r["ls"], row_r["rb"]), (5.0, 2.0, 0.0, 7.0))
        self.assertEqual(row_r["status"], "automatic")
        self.assertEqual(row_r["retention"], 1.0)
        self.assertIsNone(row_r["retention_null_reason"])
        self.assertEqual(row_r["beneficiaries"], ["C"])
        self.assertEqual(row_r["steps"][0]["action_id"], "R")
        self.assertEqual(
            row_r["change_from_disrupted"]["restored"],
            [
                {"origin_id": "C", "category": "hospital", "minutes": 17.0},
                {"origin_id": "C", "category": "market", "minutes": 8.0},
            ],
        )
        self.assertEqual(
            row_r["residual_from_baseline"]["lost_pairs"],
            [
                {"origin_id": "A", "category": "school"},
                {"origin_id": "B", "category": "school"},
                {"origin_id": "C", "category": "school"},
            ],
        )
        self.assertEqual(
            row_r["matched_means"],
            {"common_count": 4, "baseline": 4.5, "disrupted": 7.5, "recovered": 7.5},
        )
        row_g = rows_by_id["G"]
        self.assertEqual((row_g["uses"], row_g["rb"], row_g["status"]), (4, 0.075, "restricted"))

        # Second identical call hits cache while echoing new request_id
        second = self.client.post("/compare", json={**req, "request_id": "hand-002"})
        self.assertEqual(second.status_code, 200)
        cached = second.json()
        self.assertEqual(cached["run_id"], data["run_id"])
        self.assertEqual(cached["request_id"], "hand-002")
        self.assertEqual(cached["execution_mode"], "cached")

    def test_compare_filters_non_active_actions_for_single_cases_and_slots_0_2(self) -> None:
        # STREET has closed-G and closed-R active (not closed-U)
        street = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "STREET",
                "slots": 1,
                "request_id": "street-001",
            },
        )
        self.assertEqual(street.status_code, 200)
        self.assertEqual({r["set_id"] for r in street.json()["rows"]}, {"none", "G", "R"})

        # TRANSIT has only closed-U active -> maximum_cas == 0 -> null retention + reason
        transit = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "TRANSIT",
                "slots": 1,
                "request_id": "transit-001",
            },
        )
        self.assertEqual(transit.status_code, 200)
        tdata = transit.json()
        self.assertEqual(tdata["maximum_cas"], 0.0)
        self.assertEqual({r["set_id"] for r in tdata["rows"]}, {"none", "U"})
        for row in tdata["rows"]:
            self.assertIsNone(row["retention"])
            self.assertEqual(row["retention_null_reason"], "no critical gain possible")
            self.assertEqual(row["status"], "automatic")

        # First-load bootstrap: slots = 0 returns only set_id="none"
        zero = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 0,
                "request_id": "boot-001",
            },
        )
        self.assertEqual(zero.status_code, 200)
        zdata = zero.json()
        self.assertEqual([r["set_id"] for r in zdata["rows"]], ["none"])
        self.assertEqual(zdata["rows"][0]["recovered"], zdata["disrupted"])

        # slots = 2 verifies R+U joint restoration and usage-first ties
        two = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 2,
                "request_id": "two-001",
            },
        )
        self.assertEqual(two.status_code, 200)
        twodata = two.json()
        self.assertEqual(twodata["roles"]["recommended"], [["R", "U"]])
        self.assertEqual(twodata["roles"]["usage_first"], [["G", "R"], ["G", "U"]])
        ru = next(r for r in twodata["rows"] if r["set_id"] == "R+U")
        self.assertEqual(ru["rb"], 10.0)
        self.assertEqual(ru["joint_restorations"], [{"origin_id": "C", "category": "school"}])

    def test_route_hand_trips_legs_and_cache(self) -> None:
        comp = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 1,
                "request_id": "cmp-r1",
            },
        ).json()
        run_id = comp["run_id"]

        # C -> H under set_id="R": 11 -> no path -> 17
        ch = self.client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": run_id,
                "set_id": "R",
                "origin_id": "C",
                "facility_id": "H",
                "request_id": "rt-ch-1",
            },
        )
        self.assertEqual(ch.status_code, 200)
        ch_data = ch.json()
        self.assertEqual(ch_data["execution_mode"], "live")
        self.assertEqual(ch_data["baseline"]["minutes"], 11.0)
        self.assertEqual(ch_data["disrupted"]["status"], "no path")
        self.assertIsNone(ch_data["disrupted"]["minutes"])
        self.assertEqual(ch_data["disrupted"]["null_reason"], "no path")
        self.assertEqual(ch_data["disrupted"]["edges"], [])
        self.assertEqual(ch_data["disrupted"]["legs"], [])
        self.assertEqual(ch_data["recovered"]["minutes"], 17.0)
        self.assertIsNone(ch_data["alternative_reachable_facility"])

        # A -> M under set_id="R": 7 -> 13 (walk 1, wait 2, ride 6, walk 4) -> 13
        am = self.client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": run_id,
                "set_id": "R",
                "origin_id": "A",
                "facility_id": "M",
                "request_id": "rt-am-1",
            },
        )
        self.assertEqual(am.status_code, 200)
        am_data = am.json()
        self.assertEqual(am_data["baseline"]["minutes"], 7.0)
        d_trip = am_data["disrupted"]
        self.assertEqual(d_trip["minutes"], 13.0)
        self.assertEqual(d_trip["walk_minutes"], 5.0)
        self.assertEqual(d_trip["wait_minutes"], 2.0)
        self.assertEqual(d_trip["ride_minutes"], 6.0)
        self.assertEqual(d_trip["boardings"], 1)
        self.assertEqual(
            [(leg["kind"], leg["service_name"], leg["minutes"]) for leg in d_trip["legs"]],
            [
                ("walk", None, 1.0),
                ("wait", "Transit T", 2.0),
                ("ride", "Transit T", 6.0),
                ("walk", None, 4.0),
            ],
        )

        # Cached route hit echoes new request_id
        am_cached = self.client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": run_id,
                "set_id": "R",
                "origin_id": "A",
                "facility_id": "M",
                "request_id": "rt-am-2",
            },
        ).json()
        self.assertEqual(am_cached["request_id"], "rt-am-2")
        self.assertEqual(am_cached["execution_mode"], "cached")

    def test_blocked_coverage_allows_route_with_null_recovered(self) -> None:
        raw = _load_hand_raw()
        for fac in raw["facilities"]:
            if fac["id"] == "H":
                fac["available"] = None
        client = TestClient(create_app(raw_study=raw, frontend_dist=None))

        comp = client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 1,
                "request_id": "blk-1",
            },
        )
        self.assertEqual(comp.status_code, 200)
        cdata = comp.json()
        self.assertEqual(cdata["blocked_reason"], "Unknown coverage: hospital")
        self.assertIsNone(cdata["maximum_cas"])
        self.assertEqual(cdata["rows"], [])
        self.assertEqual(cdata["roles"], {"raw": [], "recommended": [], "review": [], "usage_first": []})

        # /route with set_id="none" returns B/D trips and recovered=null
        rt = client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": cdata["run_id"],
                "set_id": "none",
                "origin_id": "A",
                "facility_id": "M",
                "request_id": "blk-rt-1",
            },
        )
        self.assertEqual(rt.status_code, 200)
        rdata = rt.json()
        self.assertEqual(rdata["baseline"]["minutes"], 7.0)
        self.assertEqual(rdata["disrupted"]["minutes"], 13.0)
        self.assertIsNone(rdata["recovered"])

        # Non-"none" set_id on blocked comparison yields 404
        bad_set = client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": cdata["run_id"],
                "set_id": "R",
                "origin_id": "A",
                "facility_id": "M",
                "request_id": "blk-rt-2",
            },
        )
        self.assertEqual(bad_set.status_code, 404)
        self.assertEqual(bad_set.json()["field"], "set_id")

    def test_alternative_reachable_facility_populated_only_when_site_unreachable(self) -> None:
        raw = _load_hand_raw()
        # Add a second hospital H2 at node B (reachable from A in BOTH in 10 min via Transit T)
        raw["facilities"].append(
            {
                "id": "H2",
                "name": "Hospital H2",
                "category": "hospital",
                "entrances": ["B"],
                "available": True,
                "coords": [0.0075, 0.007],
            }
        )
        raw["manifest"]["counts"]["facilities"] = len(raw["facilities"])
        # Close H in a dedicated failure
        raw["failures"].append(
            {
                "id": "closed-H",
                "target": "H",
                "case_id": "BOTH",
                "level": "default",
                "persistent": False,
                "label": "Synthetic H site closure",
                "cause": "synthetic_closure",
            }
        )
        for case in raw["cases"]:
            if case["case_id"] == "BOTH":
                case["failure_ids"].append("closed-H")

        client = TestClient(create_app(raw_study=raw, frontend_dist=None))
        comp = client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 1,
                "request_id": "alt-cmp",
            },
        ).json()
        rt = client.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": comp["run_id"],
                "set_id": "none",
                "origin_id": "A",
                "facility_id": "H",
                "request_id": "alt-rt",
            },
        )
        self.assertEqual(rt.status_code, 200)
        rdata = rt.json()
        self.assertEqual(rdata["disrupted"]["status"], "site closed")
        self.assertEqual(
            rdata["alternative_reachable_facility"],
            {"facility_id": "H2", "name": "Hospital H2", "minutes_in_disrupted": 10.0},
        )

    def test_error_precedence_503_before_422_and_all_four_status_codes(self) -> None:
        # 1) 503 MUST beat 422 when study is missing/invalid, even on malformed JSON or bad slots
        missing_client = TestClient(create_app(study_path=Path("does/not/exist.json"), frontend_dist=None))
        self.assertEqual(missing_client.get("/study").status_code, 503)

        bad_json_503 = missing_client.post(
            "/compare",
            content="{not valid json",
            headers={"Content-Type": "application/json", "X-Request-Id": "err-503-raw"},
        )
        self.assertEqual(bad_json_503.status_code, 503)
        self.assertEqual(bad_json_503.json()["request_id"], "err-503-raw")
        self.assertIsNone(bad_json_503.json()["field"])

        bad_slots_503 = missing_client.post(
            "/compare",
            json={"slots": True, "request_id": "err-503-body"},
        )
        self.assertEqual(bad_slots_503.status_code, 503)
        self.assertEqual(bad_slots_503.json()["request_id"], "err-503-body")

        bad_route_503 = missing_client.post(
            "/route",
            json={"request_id": "err-503-route"},
        )
        self.assertEqual(bad_route_503.status_code, 503)
        self.assertEqual(bad_route_503.json()["request_id"], "err-503-route")

        # Invalid study on disk also returns 503 before 422
        broken_raw = _load_hand_raw()
        broken_raw["edges"][0]["minutes"] = 0.0
        broken_client = TestClient(create_app(raw_study=broken_raw, frontend_dist=None))
        self.assertEqual(
            broken_client.post("/compare", json={"slots": 99, "request_id": "broken-503"}).status_code,
            503,
        )

        # 2) 422 validation errors (bool slots, out-of-range slots, unsupported mode, malformed JSON)
        for bad_payload, expected_field in [
            (
                {"study_id": "hand-case-synthetic", "revision": "v1", "case_id": "BOTH", "slots": True, "request_id": "e1"},
                "slots",
            ),
            (
                {"study_id": "hand-case-synthetic", "revision": "v1", "case_id": "BOTH", "slots": 3, "request_id": "e2"},
                "slots",
            ),
            (
                {
                    "study_id": "hand-case-synthetic",
                    "revision": "v1",
                    "case_id": "BOTH",
                    "slots": 1,
                    "mode": "timed",
                    "request_id": "e3",
                },
                "mode",
            ),
            (
                {
                    "study_id": "hand-case-synthetic",
                    "revision": "v1",
                    "case_id": "BOTH",
                    "slots": 1,
                    "weight_profile": "population",
                    "request_id": "e4",
                },
                "weight_profile",
            ),
        ]:
            resp = self.client.post("/compare", json=bad_payload)
            self.assertEqual(resp.status_code, 422)
            body = resp.json()
            self.assertEqual(body["field"], expected_field)
            self.assertEqual(body["request_id"], bad_payload["request_id"])

        # 3) 404 unknown study_id beats 409 revision
        unk_study = self.client.post(
            "/compare",
            json={
                "study_id": "wrong-study",
                "revision": "v99",
                "case_id": "BOTH",
                "slots": 1,
                "request_id": "e-study",
            },
        )
        self.assertEqual(unk_study.status_code, 404)
        self.assertEqual(unk_study.json()["field"], "study_id")

        # 4) 409 stale revision beats 404 unknown case_id
        stale_rev = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v99",
                "case_id": "NO_SUCH_CASE",
                "slots": 1,
                "request_id": "e-rev",
            },
        )
        self.assertEqual(stale_rev.status_code, 409)
        self.assertEqual(stale_rev.json()["field"], "revision")

        # 5) 404 unknown case_id / run_id (simulating server restart) / set_id / origin_id / facility_id
        unk_case = self.client.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "NO_SUCH_CASE",
                "slots": 1,
                "request_id": "e-case",
            },
        )
        self.assertEqual(unk_case.status_code, 404)
        self.assertEqual(unk_case.json()["field"], "case_id")

        # Fresh server instance simulates restart -> previous run_id must 404 (no last-run fallback)
        restarted = TestClient(create_app(study_path=DEFAULT_HAND_STUDY, frontend_dist=None))
        missing_run = restarted.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": "run-deadbeef00000000",
                "set_id": "none",
                "origin_id": "A",
                "facility_id": "M",
                "request_id": "e-restart",
            },
        )
        self.assertEqual(missing_run.status_code, 404)
        self.assertEqual(missing_run.json()["field"], "run_id")

    def test_budget_switching_0_1_2_0_with_routes_never_leaks_stale_sets(self) -> None:
        # 0 -> 1 -> 2 -> 0 sequence checking C -> S (school) and C -> H (hospital)
        expected_sequence = [
            (0, "none", "no path", None),
            (1, "R", "reachable", 17.0),
            (2, "R+U", "reachable", 17.0),
            (0, "none", "no path", None),
        ]
        for idx, (slots, exp_set_id, exp_ch_status, exp_ch_min) in enumerate(expected_sequence):
            comp = self.client.post(
                "/compare",
                json={
                    "study_id": "hand-case-synthetic",
                    "revision": "v1",
                    "case_id": "BOTH",
                    "slots": slots,
                    "request_id": f"swap-cmp-{idx}",
                },
            ).json()
            rec_plan = comp["roles"]["recommended"][0]
            set_id = "none" if not rec_plan else "+".join(rec_plan)
            self.assertEqual(set_id, exp_set_id)
            rt = self.client.post(
                "/route",
                json={
                    "study_id": "hand-case-synthetic",
                    "revision": "v1",
                    "run_id": comp["run_id"],
                    "set_id": set_id,
                    "origin_id": "C",
                    "facility_id": "H",
                    "request_id": f"swap-rt-{idx}",
                },
            ).json()
            self.assertEqual(rt["recovered"]["status"], exp_ch_status)
            self.assertEqual(rt["recovered"]["minutes"], exp_ch_min)
            # In slots=0, requesting set_id="R" from the 0-slot run must 404 (no cross-budget leak)
            if slots == 0:
                leak = self.client.post(
                    "/route",
                    json={
                        "study_id": "hand-case-synthetic",
                        "revision": "v1",
                        "run_id": comp["run_id"],
                        "set_id": "R",
                        "origin_id": "C",
                        "facility_id": "H",
                        "request_id": f"swap-leak-{idx}",
                    },
                )
                self.assertEqual(leak.status_code, 404)
                self.assertEqual(leak.json()["field"], "set_id")

    def test_single_server_serves_built_ui_and_api_together(self) -> None:
        with tempfile.TemporaryDirectory() as tmp:
            dist = Path(tmp)
            (dist / "index.html").write_text("<!doctype html><div id='root'>Nirbadh</div>", encoding="utf-8")
            client = TestClient(create_app(study_path=DEFAULT_HAND_STUDY, frontend_dist=dist))
            html = client.get("/")
            self.assertEqual(html.status_code, 200)
            self.assertIn("Nirbadh", html.text)
            study = client.get("/study")
            self.assertEqual(study.status_code, 200)
            self.assertEqual(study.json()["study_id"], "hand-case-synthetic")

    def test_saved_hand_examples_match_live_api(self) -> None:
        fresh = TestClient(create_app(study_path=DEFAULT_HAND_STUDY, frontend_dist=None))
        saved_study = json.loads((EXAMPLES_DIR / "hand_study.json").read_text(encoding="utf-8"))
        self.assertEqual(fresh.get("/study").json(), saved_study)

        saved_cmp = json.loads((EXAMPLES_DIR / "hand_compare_both_slots1.json").read_text(encoding="utf-8"))
        live_cmp = fresh.post(
            "/compare",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "case_id": "BOTH",
                "slots": 1,
                "request_id": "hand-001",
            },
        ).json()
        self.assertEqual(
            {k: v for k, v in live_cmp.items() if k != "compute_ms"},
            {k: v for k, v in saved_cmp.items() if k != "compute_ms"},
        )

        saved_rt = json.loads((EXAMPLES_DIR / "hand_route_C_H_R.json").read_text(encoding="utf-8"))
        live_rt = fresh.post(
            "/route",
            json={
                "study_id": "hand-case-synthetic",
                "revision": "v1",
                "run_id": live_cmp["run_id"],
                "set_id": "R",
                "origin_id": "C",
                "facility_id": "H",
                "request_id": "hand-route-ch",
            },
        ).json()
        self.assertEqual(live_rt, saved_rt)


@unittest.skipUnless(
    _BACKEND_DEPS_OK and MUMBAI_STUDY.is_file(),
    "Build data/derived/mumbai/study.json (and install backend/requirements.txt) for Mumbai API parity checks",
)
class MumbaiBackendParityTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.raw = json.loads(MUMBAI_STUDY.read_text(encoding="utf-8"))
        cls.study, cls.cases, cls.actions = validate_contract_a(cls.raw)
        cls.client = TestClient(create_app(study_path=MUMBAI_STUDY, frontend_dist=None))

    def test_mumbai_study_gzip_and_all_three_cases_match_engine(self) -> None:
        resp = self.client.get("/study", headers={"Accept-Encoding": "gzip"})
        self.assertEqual(resp.status_code, 200)
        self.assertEqual(resp.headers.get("content-encoding"), "gzip")
        study_body = resp.json()
        self.assertEqual(study_body["study_id"], "mumbai-dadar-best212")

        # C1: typed CaseInfoJSON exposes both case_id/failure_ids and id/failures
        self.assertEqual([c["case_id"] for c in study_body["cases"]], ["STREET", "TRANSIT", "BOTH"])
        self.assertEqual([c["id"] for c in study_body["cases"]], ["STREET", "TRANSIT", "BOTH"])

        # B3: asset labels avoid closure-event sentences and preserve direction on transit targets
        crit_labels = {row["target"]: row["label"] for row in study_body["criticality"]}
        self.assertEqual(crit_labels["BEST_212_DIR1"], "BEST 212 (dir 1)")
        self.assertEqual(crit_labels["BEST_67_DIR1"], "BEST 67 (dir 1)")
        self.assertEqual(crit_labels["BEST_C40_DIR1"], "BEST C-40 (dir 1)")
        self.assertEqual(crit_labels["STREET_TILAK_BRIDGE"], "Tilak Bridge")
        self.assertEqual(crit_labels["STREET_PAREL_FOB"], "Parel-Prabhadevi Bridge")
        self.assertEqual(crit_labels["APPROACH_F_H_TATA"], "Tata Memorial Hospital approach")
        self.assertEqual(crit_labels["ACCESS_O_SEWREE_NAKA"], "Sewree Naka / Parel Village access")
        for label in crit_labels.values():
            self.assertNotIn("closure", label.lower())
            self.assertNotIn("suspension", label.lower())

        for case_id in ("STREET", "TRANSIT", "BOTH"):
            active = frozenset(self.cases[case_id])
            applicable = tuple(a for a in self.actions if set(a.clears) <= active)
            for slots in (0, 1):
                direct = engine_compare(self.study, active, applicable, slots)
                api = self.client.post(
                    "/compare",
                    json={
                        "study_id": "mumbai-dadar-best212",
                        "revision": "v1",
                        "case_id": case_id,
                        "slots": slots,
                        "request_id": f"mum-{case_id}-{slots}",
                    },
                )
                self.assertEqual(api.status_code, 200)
                body = api.json()
                self.assertEqual(body["maximum_cas"], direct.maximum_cas)
                self.assertEqual(body["roles"]["recommended"], [list(p) for p in direct.recommended])
                self.assertEqual(body["roles"]["usage_first"], [list(p) for p in direct.usage_first])
                self.assertEqual(body["evaluations"], direct.evaluations)


if __name__ == "__main__":
    unittest.main()
