"""Rebuild the optional, offline Mumbai UI drills. Run from the repository root.
No study file or server is mutated. Requires the same Python environment as the API.
"""
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path.cwd()))
from backend.service import StudyService, canonical_sha256
from backend.planning import named_trips

SOURCE = Path(sys.argv[1] if len(sys.argv)>1 else "data/studies/mumbai/study.json")
OUT = Path(__file__).resolve().parents[1] / "public" / "mumbai-drills.json"
data = json.loads(SOURCE.read_text(encoding="utf-8"))
source_hash = canonical_sha256(data)
scenarios = [
    ("DRILL_BRIDGE", "Tilak Bridge damage", "closed-tilak-bridge"),
    ("DRILL_WATER", "Sewree Naka waterlogging", "closed-sewree-access"),
    ("DRILL_CRASH", "Crash near Tata Memorial", "closed-tata-hosp-approach"),
]
cases = [dict(case_id=key,label=label,level="default",failure_ids=[failure])
         for key,label,failure in scenarios]
data["cases"].extend(cases)
service = StudyService(raw_study=data)
study = service.get_study()
identity = dict(study_id=study["study_id"], revision=study["revision"],request_id="recording")
runs, trips, index, edges = {}, [], {}, {}

def store(trip):
    """Intern repeated itineraries and edges; do not recalculate any results."""
    if trip is None:
        return None
    key = canonical_sha256(trip)
    if key not in index:
        index[key] = len(trips)
        for e in trip["edges"]:
            assert edges.setdefault(e["edge_id"],e) == e
        trips.append({**trip, "edges":[e["edge_id"] for e in trip["edges"]]})
    return index[key]

for key, _, _ in scenarios:
    routes = {}
    for slots in range(3):
        res = service.compare(dict(**identity,case_id=key,level="default",slots=slots,
                      policy_version="V1.0",mode="standard",weight_profile="equal_locations",clock_ref=None))
        assert res["rows"] and not res["blocked_reason"]
        res["execution_mode"] = "recorded_playback"
        res["compute_ms"] = 0  # Replay files must not depend on the machine clock.
        comparison = service._runs[res["run_id"]].comparison
        res.update(named_trips(comparison.baseline.state, comparison.disrupted.state))
        for row in res["rows"]:
            state = comparison.rows[tuple(row["action_ids"])].recovered.state
            row.update(named_trips(comparison.baseline.state, state))
        runs[f"{key}:{slots}"] = res
        for row in res["rows"]:
            sid = row["set_id"]
            if sid in routes:
                continue
            route_set = routes[sid] = {}
            changed = []
            for o in study["origins"]:
                for f in study["facilities"]:
                    route = service.route(dict(**identity,run_id=res["run_id"],set_id=sid,
                                          origin_id=o["id"],facility_id=f["id"]))
                    a,b,c = [route[state] for state in ("baseline","disrupted","recovered")]
                    if a["minutes"] != b["minutes"]:
                        changed.append((o["id"], f["id"],a["minutes"],b["minutes"]))
                    route_set[o["id"]+"|"+f["id"]] = [
                        store(a), store(b), store(c), route["alternative_reachable_facility"]]
            if sid == "none":
                print(key,len(changed),changed[:3])
        print(key,slots,res["roles"]["recommended"],res["disrupted"]["reachable_pairs"])
    for sid, values in routes.items():
        runs[f"{key}/{sid}"] = values

payload = dict(source=source_hash,recording=study["study_sha256"],cases=cases,runs=runs,trips=trips,edges=edges)
OUT.write_text(json.dumps(payload,separators=(",",":"),ensure_ascii=False,allow_nan=False),encoding="utf8")
print(OUT, OUT.stat().st_size)
