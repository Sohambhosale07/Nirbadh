"""Build the planning-only car graph from the same Geofabrik extract as Mumbai v1."""
from collections import defaultdict
from pathlib import Path
import json
import sys

OUT = Path(__file__).resolve().parents[1] / "data/studies/mumbai/vehicle.json"
SPEED = {"trunk": 30, "primary": 22, "secondary": 18, "tertiary": 16,
         "residential": 12, "living_street": 8, "unclassified": 12, "service": 8}


def prune_to_main_component(nodes, roads):
    """Drop dead ways, isolated nodes, and disconnected road islands."""
    adj = defaultdict(set)
    valid_roads = []
    for way in roads:
        seq = way[4]
        pairs = [(a, b) for a, b in zip(seq, seq[1:]) if a is not None and b is not None and a != b]
        if not pairs:
            continue
        valid_roads.append(way)
        for a, b in pairs:
            adj[a].add(b)
            adj[b].add(a)
    seen, best = set(), set()
    for start in adj:
        if start in seen:
            continue
        comp, stack = set(), [start]
        while stack:
            cur = stack.pop()
            if cur in comp:
                continue
            comp.add(cur)
            stack.extend(adj[cur] - comp)
        seen.update(comp)
        if len(comp) > len(best):
            best = comp
    remap = {}
    new_nodes = []
    new_roads = []
    for way_id, name, code, speed, seq in valid_roads:
        new_seq = []
        has_edge = False
        for idx in seq:
            if idx is None or idx not in best:
                new_seq.append(None)
                continue
            if idx not in remap:
                remap[idx] = len(new_nodes)
                new_nodes.append(nodes[idx])
            new_seq.append(remap[idx])
        for a, b in zip(new_seq, new_seq[1:]):
            if a is not None and b is not None and a != b:
                has_edge = True
                break
        if has_edge:
            new_roads.append([way_id, name, code, speed, new_seq])
    return new_nodes, new_roads


def build(pbf):
    import osmium
    nodes, index, roads = [], {}, []
    source = (osmium.FileProcessor(str(pbf)).with_locations("sparse_mem_array")
              .with_filter(osmium.filter.EntityFilter(osmium.osm.WAY))
              .with_filter(osmium.filter.KeyFilter("highway")))
    for way in source:
        tags = {k: str(v).strip() for k, v in way.tags}
        kind = tags["highway"].lower().removesuffix("_link")
        access = next((tags[k].lower() for k in ("motorcar", "motor_vehicle", "vehicle", "access") if k in tags), "yes")
        if kind not in SPEED or access not in {"yes", "permissive", "designated", "public"}:
            continue
        if tags.get("service", "").lower() in {"parking_aisle", "driveway", "emergency_access"} or tags.get("area", "").lower() == "yes":
            continue
        direction = tags.get("oneway:motorcar", tags.get("oneway:vehicle", tags.get("oneway", "yes" if tags.get("junction", "").lower() in {"roundabout", "circular"} else "no"))).lower()
        if direction not in {"yes", "1", "true", "-1", "reverse", "no", "0", "false"}:
            continue
        code = -1 if direction in {"-1", "reverse"} else int(direction in {"yes", "1", "true"})
        speed = SPEED[kind]
        maxspeed = tags.get("maxspeed", "").split()[0] if tags.get("maxspeed") else ""
        if maxspeed.isascii() and maxspeed.isdigit():
            speed = max(1, min(speed, int(maxspeed)))
        seq = []
        for n in way.nodes:
            if not n.location.valid() or not (72.825 <= n.lon <= 72.865 and 18.990 <= n.lat <= 19.035):
                seq.append(None)
                continue
            if n.ref not in index:
                index[n.ref] = len(nodes)
                nodes.append([round(n.lon, 7), round(n.lat, 7)])
            seq.append(index[n.ref])
        if any(a is not None and b is not None and a != b for a, b in zip(seq, seq[1:])):
            roads.append([way.id, tags.get("name:en") or tags.get("name"), code, speed, seq])
    nodes, roads = prune_to_main_component(nodes, roads)
    tmp = OUT.with_suffix(".tmp")
    tmp.write_text(json.dumps(dict(nodes=nodes, roads=roads), separators=(",", ":")) + "\n", encoding="utf8")
    tmp.replace(OUT)
    print(len(nodes), "nodes,", len(roads), "ways")


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python scripts/build_vehicle_network.py <path-to-osm-pbf>")
    build(Path(sys.argv[1]))
