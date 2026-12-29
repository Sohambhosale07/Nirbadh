"""Offline tests for independent GTFS journey trace verification."""
from __future__ import annotations

import json
import tempfile
import unittest
import zipfile
from pathlib import Path

from scripts import verify_mumbai_journeys as vj


def _write_synthetic_gtfs(dest: Path) -> None:
    files = {
        "agency.txt": "agency_id,agency_name,agency_url,agency_timezone\nBEST,BEST,https://example.invalid,Asia/Kolkata\n",
        "routes.txt": "route_id,agency_id,route_short_name,route_long_name,route_type\nR1,BEST,R1,Test,3\n",
        "calendar.txt": (
            "service_id,monday,tuesday,wednesday,thursday,friday,saturday,sunday,start_date,end_date\n"
            "WK,0,1,0,0,0,0,0,20261220,20270110\n"
            "SUN,0,0,0,0,0,0,1,20261220,20270110\n"
        ),
        "stops.txt": (
            "stop_id,stop_name,stop_lat,stop_lon\n"
            "S1,One,19.010,72.840\n"
            "S2,Two,19.015,72.845\n"
            "S3,Three,19.020,72.850\n"
        ),
        "trips.txt": (
            "route_id,service_id,trip_id,direction_id\n"
            "R1,WK,T1,1\n"
            "R1,WK,T1_DUP,1\n"
            "R1,WK,T2,1\n"
            "R1,WK,T3,1\n"
            "R1,SUN,T_SUN,1\n"
        ),
        "stop_times.txt": (
            "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
            "T1,08:00:00,08:00:00,S1,1\n"
            "T1,08:01:01,08:01:01,S2,2\n"
            "T1,08:01:50,08:01:50,S3,3\n"
            "T1_DUP,08:00:00,08:00:00,S1,1\n"
            "T1_DUP,08:01:01,08:01:01,S2,2\n"
            "T1_DUP,08:01:50,08:01:50,S3,3\n"
            "T2,08:20:00,08:20:00,S1,1\n"
            "T2,08:21:01,08:21:01,S2,2\n"
            "T2,08:21:50,08:21:50,S3,3\n"
            "T3,08:50:00,08:50:00,S1,1\n"
            "T3,08:51:01,08:51:01,S2,2\n"
            "T3,08:51:50,08:51:50,S3,3\n"
            "T_SUN,08:05:00,08:05:00,S1,1\n"
            "T_SUN,08:06:00,08:06:00,S2,2\n"
            "T_SUN,08:07:00,08:07:00,S3,3\n"
        ),
    }
    with zipfile.ZipFile(dest, "w") as zf:
        for name, content in files.items():
            zf.writestr(name, content)


class JourneyTraceTests(unittest.TestCase):
    def test_calendar_dedup_headway_and_rounding(self) -> None:
        spec = {
            "agency_id": "BEST",
            "route_id": "R1",
            "direction_id": "1",
            "board_stop_id": "S1",
            "alight_stop_id": "S3",
        }
        with tempfile.TemporaryDirectory() as tmp:
            gtfs = Path(tmp) / "gtfs.zip"
            _write_synthetic_gtfs(gtfs)
            result = vj.compute_gtfs_leg(gtfs, spec)
        # SUN trip excluded; T1_DUP dropped; remaining departures: 08:00, 08:20, 08:50 -> headways 20, 30 -> median 25 -> wait 12.5
        self.assertEqual(result["raw_trips_in_window"], 4)
        self.assertEqual(result["dedup_trips_in_window"], 3)
        self.assertEqual(result["exact_duplicates_dropped"], 1)
        self.assertEqual(result["active_service_ids_matching_route"], ["WK"])
        self.assertAlmostEqual(result["median_headway_min"], 25.0, places=6)
        self.assertAlmostEqual(result["half_headway_wait_min"], 12.5, places=6)
        # Ride: 61s + 49s = 110s = 1.833333... min; rounded 4dp: 1.0167 + 0.8167 = 1.8334 min
        self.assertAlmostEqual(result["total_ride_seconds_unrounded"], 110.0, places=6)
        self.assertAlmostEqual(result["total_ride_minutes_unrounded"], 110.0 / 60.0, places=6)
        self.assertAlmostEqual(result["total_ride_minutes_sum_4dp_edges"], 1.8334, places=4)
        self.assertAlmostEqual(result["ride_rounding_delta_min"], 1.8334 - (110.0 / 60.0), places=5)

    def test_tolerance_rejects_excess_difference(self) -> None:
        self.assertAlmostEqual(vj.check_tolerance(17.9038, 17.9038), 0.0)
        self.assertAlmostEqual(vj.check_tolerance(29.7551, 29.7552), 0.0001, places=6)
        with self.assertRaisesRegex(ValueError, "tolerance"):
            vj.check_tolerance(10.0, 10.015, tolerance=0.01)

    def test_calendar_dates_exceptions_without_calendar_txt(self) -> None:
        spec = {
            "agency_id": "BEST",
            "route_id": "R1",
            "direction_id": "1",
            "board_stop_id": "S1",
            "alight_stop_id": "S3",
        }
        with tempfile.TemporaryDirectory() as tmp:
            gtfs = Path(tmp) / "gtfs_dates.zip"
            with zipfile.ZipFile(gtfs, "w") as zf:
                zf.writestr("routes.txt", "route_id,agency_id,route_short_name\nR1,BEST,R1\n")
                zf.writestr("stops.txt", "stop_id,stop_name,stop_lat,stop_lon\nS1,One,19.010,72.840\nS3,Three,19.020,72.850\n")
                zf.writestr("calendar_dates.txt", "service_id,date,exception_type\nADD,20261229,1\nDROP,20261229,2\n")
                zf.writestr("trips.txt", "route_id,service_id,trip_id,direction_id\nR1,ADD,T1,1\nR1,ADD,T2,1\nR1,DROP,T3,1\n")
                zf.writestr(
                    "stop_times.txt",
                    "trip_id,arrival_time,departure_time,stop_id,stop_sequence\n"
                    "T1,08:00:00,08:00:00,S1,1\nT1,08:02:00,08:02:00,S3,2\n"
                    "T2,08:20:00,08:20:00,S1,1\nT2,08:22:00,08:22:00,S3,2\n"
                    "T3,08:05:00,08:05:00,S1,1\nT3,08:07:00,08:07:00,S3,2\n",
                )
            res = vj.compute_gtfs_leg(gtfs, spec)
        self.assertEqual(res["active_service_ids_matching_route"], ["ADD"])
        self.assertEqual(res["dedup_trips_in_window"], 2)
        self.assertAlmostEqual(res["half_headway_wait_min"], 10.0)

    def test_rejects_multi_boarding_and_out_of_phase_edges(self) -> None:
        from types import SimpleNamespace
        mk = lambda eid, kind, mins=1.0: SimpleNamespace(id=eid, asset="A", kind=kind, minutes=mins)
        with self.assertRaisesRegex(ValueError, "repeated boarding"):
            vj.extract_frozen_walk_components((mk("b1", "board"), mk("r1", "ride"), mk("a1", "alight", 0.0), mk("b2", "board")))
        with self.assertRaisesRegex(ValueError, "outside transit phase"):
            vj.extract_frozen_walk_components((mk("r1", "ride"),))
        with self.assertRaisesRegex(ValueError, "outside transit phase"):
            vj.extract_frozen_walk_components((mk("a1", "alight", 0.0),))

    @unittest.skipUnless(
        vj.GTFS_ZIP.is_file() and vj.STUDY_PATH.is_file(),
        "Local Mumbai raw GTFS or derived study absent",
    )
    def test_mumbai_journey_traces_match_tracked_report(self) -> None:
        expected = json.loads(vj.DEFAULT_REPORT.read_text(encoding="utf-8"))
        actual = vj.build_report()
        self.assertEqual(actual, expected)


if __name__ == "__main__":
    unittest.main()
