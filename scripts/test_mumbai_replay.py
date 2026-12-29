"""Offline checks for replay safeguards and the data portion of GET /study."""
import json
import unittest
from copy import deepcopy
from pathlib import Path
from unittest.mock import patch

from scripts import build_mumbai_study as build
from scripts import check_clean_replay as replay
from scripts import check_v1_reconciliation as recon
from scripts.build_hand_fixture import build_hand_study
from scripts.check_clean_replay import check_mumbai_study, repo_scan_files
from scripts.check_v1_reconciliation import digest, verify_study_response


class ReplayTests(unittest.TestCase):
    def test_reject_unfrozen_bundle_before_engine(self):
        hand = build.REPO_ROOT / "data" / "fixtures" / "hand" / "study.json"
        with self.assertRaisesRegex(ValueError, "canonical SHA-256"):
            check_mumbai_study(hand)

    def test_only_timings_may_differ(self):
        draft = json.loads(build.CASES_DRAFT.read_bytes())
        row = draft["smoke_results"]["BOTH"]
        with patch.object(Path, "write_text", side_effect=AssertionError("wrote a register")):
            row["compare_1slot_ms"] += 1
            row["compare_2slot_ms"] += 1
            build.check_register(build.CASES_DRAFT, draft)
            row["lost_pairs"] += 1
            with self.assertRaisesRegex(ValueError, "Rebuild differs"):
                build.check_register(build.CASES_DRAFT, draft)

    def test_invalid_cache_stops_before_output(self):
        sources = {"transit": {}, "streets_and_facilities": {}}
        with (patch.object(build, "verified_sources", return_value=sources),
              patch.object(build, "OSM_CACHE") as cache,
              patch.object(Path, "write_text", side_effect=AssertionError("wrote output"))):
            cache.exists.return_value = True
            cache.read_text.return_value = "{}"
            with self.assertRaisesRegex(ValueError, "OSM cache differs"):
                build.main()


class StudyResponseTests(unittest.TestCase):
    def setUp(self):
        self.study = build_hand_study()
        fields = ("manifest", "origins", "facilities", "cases", "actions", "failures", "absent", "features")
        self.response = deepcopy({k: self.study[k] for k in fields})
        for key in ("study_id", "revision"):
            self.response[key] = self.study["manifest"][key]
        for case in self.response["cases"]:
            case.update(id=case["case_id"], failures=list(case["failure_ids"]))
        self.response["gaps"] = []
        self.response["study_sha256"] = digest(self.study)
        self.response["proof_trips"] = []
        self.response["criticality"] = [{"target": t, "label": t} for t in self.study["criticality_targets"]]
        self.response["edge_feature_map"] = {e["id"]: e["feature_id"] for e in self.study["edges"]}

    def test_reordered_rows_and_features_match(self):
        self.response["origins"].reverse()
        self.response["criticality"].reverse()
        self.response["features"]["features"].reverse()
        verify_study_response(self.study, self.response)

    def test_wrong_study_or_incomplete_coverage(self):
        for key in ("study_id", "revision", "study_sha256", "gaps", "absent", "proof_trips", "edge_feature_map"):
            with self.subTest(key=key), self.assertRaises(ValueError):
                verify_study_response(self.study, {**self.response, key: None})
        del self.response["manifest"]["attribution"]
        with self.assertRaisesRegex(ValueError, "manifest.attribution"):
            verify_study_response(self.study, self.response)

    def test_changed_fields_or_duplicate_ids(self):
        for table, field, changed in (
            ("origins", "coords", [0, 0]), ("facilities", "available", 1),
            ("cases", "failure_ids", []), ("actions", "clears", []),
            ("failures", "target", "wrong-asset"),
        ):
            response = deepcopy(self.response)
            response[table][0][field] = changed
            with self.subTest(table=table), self.assertRaisesRegex(ValueError, field):
                verify_study_response(self.study, response)
        self.response["facilities"][1]["id"] = self.response["facilities"][0]["id"]
        with self.assertRaisesRegex(ValueError, "duplicate"):
            verify_study_response(self.study, self.response)

    def test_frozen_case_aliases_match_canonical_fields(self):
        for field, wrong in (("id", "UNKNOWN"), ("failures", ["other"])):
            for missing in (True, False):
                response = deepcopy(self.response)
                case = response["cases"][0]
                if missing:
                    del case[field]
                else:
                    case[field] = wrong
                with self.subTest(field=field, missing=missing), self.assertRaisesRegex(ValueError, "cases"):
                    verify_study_response(self.study, response)

    def test_bus_direction_label(self):
        self.study["criticality_targets"].append("BEST_212_DIR1")
        self.response["study_sha256"] = digest(self.study)
        row = {"target": "BEST_212_DIR1", "label": "BEST 212 (dir 1)"}
        self.response["criticality"].append(row)
        verify_study_response(self.study, self.response)
        for wrong in ("BEST 212", "BEST 212 (dir 0)"):
            row["label"] = wrong
            with self.assertRaisesRegex(ValueError, "criticality direction"):
                verify_study_response(self.study, self.response)

    def test_standalone_response_rejects_wrong_case_before_running_engine(self):
        self.response["cases"][0]["case_id"] = "UNKNOWN"
        hand = build.REPO_ROOT / "data/fixtures/hand/study.json"
        response = unittest.mock.Mock(spec=Path)
        response.read_text.return_value = json.dumps(self.response)
        register = json.dumps({"study_canonical_sha256": digest(self.study)}).encode()
        with (patch.object(recon, "REGISTER_PATH", read_bytes=lambda: register),
              patch.object(recon, "verify_freeze"),
              self.assertRaisesRegex(ValueError, "cases")):
            check_mumbai_study(hand, response)

    def test_missing_or_altered_map_features(self):
        features = self.response["features"]["features"]
        features[0]["geometry"] = None
        with self.assertRaisesRegex(ValueError, "geometry"):
            verify_study_response(self.study, self.response)
        features.pop(0)
        with self.assertRaisesRegex(ValueError, "number of features"):
            verify_study_response(self.study, self.response)

    def test_wrong_feature_link_even_when_all_features_are_present(self):
        first, second = self.study["edges"][:2]
        self.response["edge_feature_map"][first["id"]] = second["feature_id"]
        with self.assertRaisesRegex(ValueError, "edge_feature_map"):
            verify_study_response(self.study, self.response)

    def test_labelled_targets_and_proof_trips_must_match(self):
        rows = self.response["criticality"]
        for invalid in (rows[:-1], [rows[0]] * len(rows), [{**rows[0], "label": " "}, *rows[1:]]):
            with self.subTest(rows=invalid), self.assertRaisesRegex(ValueError, "criticality"):
                verify_study_response(self.study, {**self.response, "criticality": invalid})
        with self.assertRaisesRegex(ValueError, "proof_trips"):
            verify_study_response(self.study, {**self.response, "proof_trips": [{"case_id": "BOTH"}]})


class HelperGuardTests(unittest.TestCase):
    def test_reconciliation_missing_derived_gives_actionable_error(self):
        missing = build.REPO_ROOT / "data" / "derived" / "mumbai" / "__nonexistent__.json"
        with patch.object(recon, "STUDY_PATH", missing):
            with self.assertRaisesRegex(FileNotFoundError, "fetch_mumbai_data.py"):
                recon.run_checks()

    def test_full_repo_scan_excludes_ignored_dirs_and_agents_md(self):
        rels = {p.relative_to(build.REPO_ROOT).as_posix() for p in repo_scan_files(full_repo=True)}
        for rel in rels:
            parts = set(rel.split("/"))
            self.assertFalse(parts & {".venv", "venv", "node_modules", "dist", "__pycache__", ".local"})
            self.assertFalse(rel.startswith(("data/raw/", "data/derived/")))
            self.assertNotEqual(rel, "AGENTS" + ".md")
        self.assertIn("SACHIN.md", rels)
        self.assertIn("backend/app.py", rels)
        self.assertIn("frontend/src/App.tsx", rels)
        for path in ("frontend/package-lock.json", "frontend/vite.config.ts", "frontend/tsconfig.json"):
            self.assertIn(path, rels)

    def test_is_skipped_ignores_ancestor_directory_names(self):
        fake_root = Path("C:/work/dist/.local/Nirbadh")
        with patch.object(replay, "REPO_ROOT", fake_root):
            self.assertFalse(replay._is_skipped(fake_root / "scripts" / "check_clean_replay.py"))
            self.assertTrue(replay._is_skipped(fake_root / "frontend" / "dist" / "index.js"))

    def test_extra_manifest_key_rejected_in_study_response(self):
        study = build_hand_study()
        response = {
            "study_id": study["manifest"]["study_id"],
            "revision": study["manifest"]["revision"],
            "study_sha256": digest(study),
            "manifest": {**deepcopy(study["manifest"]), "extra_spoofed_key": True},
            "origins": deepcopy(study["origins"]),
            "facilities": deepcopy(study["facilities"]),
            "cases": deepcopy(study["cases"]),
            "actions": deepcopy(study["actions"]),
            "failures": deepcopy(study["failures"]),
            "absent": deepcopy(study["absent"]),
            "gaps": [],
            "proof_trips": [],
            "criticality": [{"target": t, "label": t} for t in study["criticality_targets"]],
            "edge_feature_map": {e["id"]: e["feature_id"] for e in study["edges"]},
            "features": deepcopy(study["features"]),
        }
        with self.assertRaisesRegex(ValueError, "manifest keys"):
            verify_study_response(study, response)

    def test_bom_encoded_mumbai_bundle_rejected(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            bom_file = Path(tmp) / "study_bom.json"
            bom_file.write_bytes(b"\xef\xbb\xbf{}")
            with self.assertRaises(ValueError):
                check_mumbai_study(bom_file)

    def test_reconciliation_missing_raw_archive_gives_actionable_error(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            fake_root = Path(tmp)
            # Supply the preceding derived-file inputs even on a clean checkout.
            # Only the raw archive should be missing for this guard.
            study = fake_root / "study.json"
            geojson = fake_root / "display.geojson"
            study.write_text('{"manifest":{"sources":[]}}', encoding="utf-8")
            geojson.write_text('{}', encoding="utf-8")
            with patch.multiple(recon, REPO_ROOT=fake_root, STUDY_PATH=study, GEOJSON_PATH=geojson):
                with self.assertRaisesRegex(FileNotFoundError, "Missing required raw archive:.*fetch_mumbai_data"):
                    recon.run_checks()


if __name__ == "__main__":
    unittest.main()
