"""Build the planning-only car graph from the same Geofabrik extract as Mumbai v1."""
from pathlib import Path
import json
import sys

OUT = Path(__file__).resolve().parents[1] / "data/studies/mumbai/vehicle.json"
SPEED = {"trunk": 30, "primary": 22, "secondary": 18, "tertiary": 16,
         "residential": 12, "living_street": 8, "unclassified": 12, "service": 8}


def build(pbf):
    import osmium
    nodes, index, roads = [], {}, []
    source = (osmium.FileProcessor(str(pbf)).with_locations("sparse_mem_array")
              .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
              .with_filter(osmium.filter.KeyFilter("highway")))
    for way in source:
        tags = dict(way.tags)
        kind = tags["highway"].removesuffix("_link")
        access = next((tags[k] for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in tags), "yes")
        if kind not in SPEED or access not in {"yes", "permissive", "designated", "public"}:
            continue
        if tags.get("service") in {"parking_aisle", "driveway", "emergency_access"} or tags.get("area") == "yes":
            continue
        direction = tags.get("oneway:motorcar", tags.get("oneway", "yes" if tags.get("junction") in {"roundabout","circular"} else "no"))
        if direction not in {"yes","1","true","-1","reverse","no","0","false"}:
            continue
        code = -1 if direction in {"-1","reverse"} else int(direction in {"yes","1","true"})
        speed = SPEED[kind]
        if tags.get("maxspeed", "").isdigit():
            speed = max(1, min(speed, int(tags["maxspeed"])))
        seq = []
        for n in way.nodes:
            if not n.location.valid() or not (72.825 <= n.lon <= 72.865 and 18.990 <= n.lat <= 19.035):
                seq.append(None)
                continue
            if n.ref not in index:
                index[n.ref] = len(nodes)
                nodes.append([round(n.lon,7), round(n.lat,7)])
            seq.append(index[n.ref])
        if any(i is not None for i in seq):
            roads.append([way.id, tags.get("name:en") or tags.get("name"), code, speed, seq])
    OUT.write_text(json.dumps(dict(nodes=nodes, roads=roads), separators=(",", ":"))+"\n",encoding="utf8")
    print(len(nodes), "nodes,", len(roads), "ways")


if __name__ == "__main__":
    build(Path(sys.argv[1]))
