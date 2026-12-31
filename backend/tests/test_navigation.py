"""Integration checks for the Mumbai trip-only layer."""
from pathlib import Path
import unittest

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.navigation import roads

ROOT = Path(__file__).resolve().parents[2]


class NavigationTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(create_app(study_path=ROOT / "data/studies/mumbai/study.json", frontend_dist=None))
        cls.study = cls.client.get("/study").json()
        cls.params = dict(request_id="nav", study_id=cls.study["study_id"], revision=cls.study["revision"],
                          case_id="BOTH", stage="baseline", from_id="O_DADAR_E", to_id="F_H_TATA")

    def trip(self, **change):
        response = self.client.post("/trips", json={**self.params, **change})
        self.assertEqual(response.status_code, 200, response.text[:250])
        return response.json()

    def test_routes_match_finder_and_all_steps_have_geometry(self):
        fastest = {}
        for mode in ("walk", "bus", "mixed", "car", "fastest"):
            result = self.trip(travel=mode)
            routes = result["routes"]
            self.assertGreater(len(routes), 1)
            self.assertEqual(len(routes), len({r["route_id"] for r in routes}))
            self.assertAlmostEqual(result["reach"]["F_H_TATA"], routes[0]["minutes"], places=2)
            fastest[mode] = routes[0]["minutes"]
            for route in routes:
                edges = route["edges"]
                self.assertEqual(len(edges), len({e["start"] for e in edges}))
                if mode == "walk":
                    self.assertTrue(all(e["kind"] == "walk" for e in edges))
                if mode == "car":
                    self.assertTrue(route["vehicle"])
                    self.assertEqual(route["services"], ["Car"])
                    self.assertIsNone(route["crowding"])
                if mode == "bus":
                    self.assertTrue(route["boardings"])
                for e in edges:
                    self.assertTrue(e["coords"])
                    self.assertTrue(all(len(pair) == 2 for pair in e["coords"]))
                    self.assertFalse((e["road"] or "").startswith("osm:"))
        self.assertEqual(fastest["fastest"], min(fastest["mixed"], fastest["car"]))

    def test_recovery_scores_exclude_trip_only_places(self):
        places = self.study["places"]
        self.assertEqual(len(self.study["origins"]) * len(self.study["facilities"]), 152)
        self.assertEqual(len(places), len({p["place_id"] for p in places}))
        self.assertEqual({p["id"] for p in self.study["police_stations"]},
                         {p["place_id"] for p in places if p.get("category") == "police"})
        base = self.trip()
        police = next(p["id"] for p in self.study["police_stations"] if p["id"] in base["reach"])
        route = self.trip(to_id=police)
        self.assertAlmostEqual(base["reach"][police], route["routes"][0]["minutes"], places=2)
        self.assertTrue(route["routes"][0]["edges"][-1]["approximate_connector"])
        self.assertEqual(self.trip(from_id=police, to_id=police)["status"], "same_place")

    def test_core_closures_apply_to_driving_and_ranking(self):
        for mode in ("walk", "car", "fastest"):
            trip = self.trip(stage="disrupted", travel=mode)
            self.assertEqual(trip["status"], "no path")
            self.assertTrue(trip["blocked_segments"])
            self.assertNotIn("F_H_TATA", trip["reach"])
            self.assertIn("F_H_WADIA", trip["reach"])

    def test_free_pins_and_invalid_locations(self):
        route = self.trip(from_id="pin:72.84750:19.01720", travel="car")
        self.assertTrue(route["routes"][0]["edges"][0]["approximate_connector"])
        for pin in ("pin:1:2", "pin:nan:19", "pin:19:72", "pin:bad"):
            self.assertEqual(self.client.post("/trips", json={**self.params, "to_id": pin}).status_code, 404)
        self.assertEqual(self.client.post("/trips", json={**self.params, "travel": "unknown"}).status_code, 422)

    def test_vehicle_alternatives_respect_closures(self):
        primary = self.trip(travel="car")["routes"][0]
        targets = list(dict.fromkeys(e["asset"] for e in primary["edges"] if e["kind"] == "ride"))
        block = targets[len(targets)//2]
        result = self.trip(stage="disrupted", travel="car", blocked_assets=[block])
        for route in result["routes"]:
            self.assertNotIn(block, [e["asset"] for e in route["edges"]])
        self.assertTrue(result["affected_by_disaster"])

    def test_vehicle_graph_has_only_connected_driving_segments(self):
        nodes, edges, meta = roads()
        self.assertGreater(len(nodes), 8000)
        self.assertEqual(len(edges), len(meta))
        for edge in edges:
            self.assertGreater(edge.minutes, 0)
            self.assertEqual(meta[edge.id]["coords"], [nodes[edge.start], nodes[edge.end]])
            self.assertEqual(edge.kind, "ride")
