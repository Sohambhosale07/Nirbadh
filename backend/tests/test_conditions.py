"""Freshness and isolation tests for the optional observations and incident layers."""
import json
from io import BytesIO
import os
from pathlib import Path
import time
import unittest
from unittest.mock import patch

from fastapi.testclient import TestClient

from backend.app import create_app
from backend.conditions import Traffic, observations, parse_incidents
from backend.navigation import roads

ROOT = Path(__file__).resolve().parents[2]
HOSPITALS = ["F_H_GLENEAGLES", "hosp:osm:n:7045291440", "hosp:osm:n:7066371677"]


class ConditionsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(create_app(ROOT / "data/studies/mumbai/study.json", frontend_dist=None))
        study = cls.client.get("/study").json()
        cls.params = dict(study_id=study["study_id"], revision=study["revision"], request_id="conditions",
                          stage="baseline", case_id="BOTH", from_id="O_DADAR_E",
                          to_id="F_H_TATA", travel="car")

    def trip(self, **changes):
        response = self.client.post("/trips", json={**self.params, **changes})
        self.assertEqual(response.status_code, 200, response.text[:200])
        return response.json()

    @patch.dict(os.environ, {"NIRBADH_OBSERVATIONS": "", "TOMTOM_API_KEY": ""})
    def test_unconfigured(self):
        r = self.client.get("/conditions?incidents=true")
        self.assertEqual(r.json()["traffic"]["status"], "unconfigured")
        self.assertFalse(r.json()["beds"])
        self.assertEqual(r.headers["cache-control"], "no-store")

    def test_directory_rank_matches_actual_routes(self):
        result = self.trip(travel="fastest")
        for key in HOSPITALS:
            route = self.trip(to_id=key, travel="fastest")
            self.assertEqual(route["status"], "reachable")
            self.assertAlmostEqual(route["routes"][0]["minutes"], result["reach"][key], places=2)

    @patch.dict(os.environ, {"NIRBADH_OBSERVATIONS": "fixture.json"})
    def test_report_validation(self):
        data = {"source": "test only", "beds": {}, "speeds": {}}
        keys = [e.asset for e in roads()[1]]
        data["speeds"][keys[0]] = dict(value=12, observed_at=700)
        data["speeds"]["unknown"] = dict(value=0, observed_at=1000)
        data["beds"]["F_H_TATA"] = dict(value=0, observed_at=101)
        data["beds"]["F_H_GLENEAGLES"] = dict(value=10, observed_at=100)
        data["beds"]["F_H_WADIA"] = dict(value=-1, observed_at=999)
        data["beds"]["F_H_MGM"] = dict(value=10, observed_at=1001)
        data["beds"]["O_DADAR_E"] = dict(value=100, observed_at=1000)
        places = self.client.app.state.service.require_loaded().places_index
        with patch("backend.conditions._read", return_value=data), patch.object(Path, "open", return_value=BytesIO()):
            result = observations(places, now=1000)
        self.assertEqual(result["speeds"], {})
        self.assertEqual(list(result["beds"]), ["F_H_TATA"])
        self.assertEqual(result["beds"]["F_H_TATA"]["value"], 0)

    def test_route_cache_distinguishes_observations_and_reverts(self):
        baseline = self.trip()
        first = baseline["routes"][0]
        targets = {e["asset"] for e in first["edges"] if e["kind"] == "ride"}
        data = {"speeds": {k:dict(value=0,observed_at=time.time()) for k in targets}}
        with patch("backend.conditions.observations", return_value=data):
            changed = self.trip(use_traffic=True)
            self.assertEqual(changed["traffic_ways"],len(targets))
            for route in changed["routes"]:
                self.assertTrue(targets.isdisjoint(e["asset"] for e in route["edges"]))
            self.assertEqual(self.trip()["routes"],baseline["routes"])
        with patch.dict(os.environ, {"NIRBADH_OBSERVATIONS": ""}):
            self.assertEqual(self.trip(use_traffic=True)["routes"],baseline["routes"])

    def test_observed_speeds_and_closures(self):
        route = self.trip()["routes"][0]
        targets = {e["asset"] for e in route["edges"] if e["kind"] == "ride"}
        data = {"speeds": {k:dict(value=48,observed_at=time.time()) for k in targets}}
        with patch("backend.conditions.observations", return_value=data):
            result=self.trip(use_traffic=True)
            first=result["routes"][0]
            self.assertLess(first["minutes"],route["minutes"])
            self.assertGreater(first["observed_ways"],0)
            self.assertAlmostEqual(first["minutes"],result["reach"]["F_H_TATA"],places=2)
            self.assertEqual(self.trip(use_traffic=True,stage="disrupted")["status"],"no path")

    @patch.dict(os.environ, {"TOMTOM_API_KEY": "unit-test"})
    def test_traffic_is_cached_and_contains_no_secret_or_user_position(self):
        sample={"incidents":[{"properties":{"iconCategory":6,"delay":180},
                              "geometry":{"type":"Point","coordinates":[72.84,19.01]}}]}
        with patch("backend.conditions.urlopen", return_value=BytesIO(json.dumps(sample).encode())) as http:
            service=Traffic()
            result=service.get()
            self.assertEqual(service.get(),result)
            self.assertEqual(http.call_count,1)
            self.assertIn("bbox=",http.call_args.args[0])
        self.assertNotIn("unit-test",str(result))
        self.assertEqual(result["incidents"][0]["title"],"Congestion")
        with patch("backend.conditions.urlopen",side_effect=OSError("unit-test")):
            self.assertEqual(Traffic().get(),{"status":"unavailable","incidents":[]})

    def test_invalid_provider_geometry(self):
        self.assertEqual(parse_incidents({"incidents":[]}),[])
        with self.assertRaises(ValueError):
            parse_incidents({"incidents":[{"properties":{"iconCategory":1},
                "geometry":{"type":"Point","coordinates":["72.84",19.01]}}]})
