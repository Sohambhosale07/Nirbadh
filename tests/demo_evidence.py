"""Run explicitly with python -m tests.demo_evidence against the local Mumbai server.

This recording check needs only the standard library and a running server. Keep it
outside offline test discovery so a missing server cannot become a silent skip.
"""

import json
import unittest
from collections import Counter
from http.client import HTTPConnection
from math import fsum

from tests.mumbai_replay import V1_SHA256

STUDY = {"study_id": "mumbai-dadar-best212", "revision": "v1"}
RUN = "run-28741f46665a6afb"
SEWREE = "ACT_SEWREE_ACCESS"
TATA = "ACT_TATA_HOSP_APPROACH"
STATES = ("baseline", "disrupted", "recovered")


class DemoEvidence(unittest.TestCase):
    port = 8000

    def request(self, endpoint, **params):
        connection = HTTPConnection("127.0.0.1", self.port, timeout=30)
        self.addCleanup(connection.close)
        if params:
            body = json.dumps({**STUDY, **params})
            connection.request("POST", endpoint, body, {"Content-Type": "application/json"})
        else:
            connection.request("GET", endpoint)
        response = connection.getresponse()
        self.assertEqual(response.status, 200, endpoint)
        result = json.load(response)
        for key, expected in {**STUDY, **params}.items():
            self.assertEqual(result[key], expected, key)
        return result

    def test_recording_run(self):
        study = self.request("/study")
        self.assertEqual(study["study_sha256"], V1_SHA256)
        self.assertEqual(len(study["origins"]), 8)
        self.assertEqual(len({o["zone"] for o in study["origins"]}), 8)
        self.assertEqual(Counter(f["category"] for f in study["facilities"]),
                         {"hospital": 6, "market": 5, "school": 8})
        case = next(c for c in study["cases"] if c["case_id"] == "BOTH")
        self.assertCountEqual(case["failure_ids"], [
            "closed-sewree-access", "closed-tata-hosp-approach",
            "closed-tilak-bridge", "closed-best-212-dir1",
        ])
        run = self.request("/compare", case_id="BOTH", slots=1, request_id="demo-compare",
                           policy_version="V1.0", mode="standard", weight_profile="equal_locations")
        self.assertEqual(run["run_id"], RUN)
        self.assertIsNone(run["blocked_reason"])
        self.assertEqual(run["roles"], {"raw": [[SEWREE]], "recommended": [[SEWREE]],
                                        "usage_first": [[TATA]], "review": []})
        self.assertEqual(run["maximum_cas"], 5)
        rows = {row["set_id"]: row for row in run["rows"]}
        self.assertEqual(len(rows), 5)
        self.assertEqual(rows["none"]["recovered"], run["disrupted"])
        for key, uses, cas, esc, ls, rb, retention, status in [
            ("none", 0, 0, 0, 0, 0, 0, "restricted"),
            (TATA, 4, 0, 0, 2.93915, 0.0489858333, 0, "restricted"),
            (SEWREE, 3, 5, 3, 0, 8, 1, "automatic"),
        ]:
            row = rows[key]
            self.assertEqual((row["uses"], row["cas"], row["esc"], row["retention"], row["status"]),
                             (uses, cas, esc, retention, status), key)
            self.assertAlmostEqual(row["ls"], ls)
            self.assertAlmostEqual(row["rb"], rb)
        self.assertEqual(rows[TATA]["recovered"]["isolated_zones"]["complete"], ["Z_SEWREE"])

        winner = rows[SEWREE]
        self.check_metrics(study, run, winner)
        self.check_pinned_routes()
        print(f"{RUN} | BOTH | 1 slot | {SEWREE} | {run['execution_mode']} | {V1_SHA256}")

    def check_metrics(self, study, run, winner):
        snapshots = run["baseline"], run["disrupted"], winner["recovered"]
        nearest = []
        for snap, connected, isolated, pairs, total, links in [
            (snapshots[0], 8, [], 24, 292.3762, 56),
            (snapshots[1], 7, ["Z_SEWREE"], 21, 276.9822, 42),
            (snapshots[2], 8, [], 24, 298.6448, 56),
        ]:
            self.assertEqual((snap["total_origins"], snap["total_pairs"],
                              snap["possible_connections"]), (8, 24, 56))
            self.assertEqual((snap["connected"], snap["isolated_zones"]["complete"],
                              snap["reachable_pairs"], snap["connections"]),
                             (connected, isolated, pairs, links))
            times = {(item["origin_id"], item["category"]): item["minutes"]
                     for item in snap["nearest"]}
            nearest.append(times)
            self.assertEqual(len(times), pairs)
            self.assertAlmostEqual(fsum(times.values()), total)
            self.assertAlmostEqual(snap["mean_minutes"], total / pairs)
        change = winner["change_from_disrupted"]
        self.assertEqual((change["connected_pp"], change["connectivity_pp"]), (12.5, 25))
        matched = winner["matched_means"]
        common = set.intersection(*(set(times) for times in nearest))
        self.assertEqual(len(common), 21)
        self.assertEqual(matched["common_count"], len(common))
        for state, times, total in zip(STATES, nearest, (270.7136, 276.9822, 276.9822)):
            self.assertAlmostEqual(fsum(times[pair] for pair in common), total)
            self.assertAlmostEqual(matched[state], total / len(common))
        residual = winner["residual_from_baseline"]
        self.assertEqual(residual["lost_sites"], {o["id"]: ["F_H_TATA"] for o in study["origins"]})
        self.assertEqual(len(residual["delays"]), 6)
        self.assertFalse(residual["lost_pairs"])
        self.assertEqual(winner["recovered"]["global_gaps"], ["F_H_TATA"])
        self.assertEqual(len(winner["recovered"]["blocked_edges"]), 55)
        losses = run["impact_from_baseline"]["lost_sites"]
        self.assertEqual(sum(map(len, losses.values())), 26)

    def check_pinned_routes(self):
        for origin, site, expected in [
            ("O_SEWREE_NAKA", "F_H_WADIA", (12.9832, None, 12.9832)),
            ("O_DADAR_E", "F_H_TATA", (17.9038, None, None)),
            ("O_DADAR_E", "F_H_WADIA", (18.2918, 18.2918, 18.2918)),
        ]:
            route = self.request("/route", run_id=RUN, set_id=SEWREE, origin_id=origin,
                                 facility_id=site, request_id=f"demo-{origin}-{site}")
            for state, minutes in zip(STATES, expected):
                trip = route[state]
                if minutes is None:
                    self.assertEqual((trip["status"], trip["minutes"]), ("no path", None))
                else:
                    self.assertEqual(trip["status"], "reachable")
                    self.assertAlmostEqual(trip["minutes"], minutes)
            if site == "F_H_TATA":
                base = route["baseline"]
                for kind, value in (("walk", 1.9038), ("wait", 11), ("ride", 5)):
                    self.assertAlmostEqual(base[kind + "_minutes"], value)
                self.assertEqual([e["asset"] for e in base["edges"] if e["kind"] == "board"],
                                 ["BEST_67_DIR1"])
                alt = route["alternative_reachable_facility"]
                self.assertEqual(alt["facility_id"], "F_H_WADIA")
                self.assertAlmostEqual(alt["minutes_in_disrupted"], 18.2918)


if __name__ == "__main__":
    unittest.main()
