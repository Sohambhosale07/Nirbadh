"""Rebuild offline cartography from the pinned Geofabrik PBF at the repo root.
Use the intake Python environment. This display-only context has no routing edges.
Projected coordinates are Mercator degrees relative to 72.847 E, 19.014 N,
quantized to 1e-5 degrees. Coast joins outside the viewport are snapshot-specific.
Source: https://www.openstreetmap.org/copyright (ODbL 1.0).
"""
from pathlib import Path
import osmium as osm,json,collections
src="data/raw/geofabrik/western-zone-261228.osm.pbf"
def inside(pt):
    return pt.valid() and 72.729 < pt.lon < 72.961 and 18.916 < pt.lat < 19.11
def coord(pt):
    return [round(pt.lon,6),round(pt.lat,6)]
def stream(kind,keys):
    fp=osm.FileProcessor(src)
    if kind==osm.osm.WAY:
        fp=fp.with_locations("sparse_mem_array")
    return fp.with_filter(osm.filter.EntityFilter(kind)).with_filter(osm.filter.KeyFilter(*keys))
out=collections.defaultdict(list)
for n in stream(osm.osm.NODE,['place']):
    if inside(n.location):
        out['places'].append([n.tags.get('name:en',n.tags.get('name','')),n.tags.get('place'),coord(n.location)])
print(len(out["places"]),flush=True)
for w in stream(osm.osm.WAY,['highway','natural','leisure','water','railway','landuse','building','waterway','aeroway']):
    if not w.nodes or not (inside(w.nodes[0].location) or inside(w.nodes[-1].location)): continue
    t=w.tags
    path=[coord(p.location) for p in w.nodes if p.location.valid()]
    if len(path)<2:continue
    hw=t.get('highway')
    if hw:
        if hw in ('footway','path','steps','cycleway','pedestrian','track','bridleway'): key='path'
        elif hw in ('motorway','trunk','primary','motorway_link','trunk_link'):key='arterial'
        elif hw in ('secondary','tertiary','primary_link','secondary_link'):key='major'
        else:key='road'
        if t.get('name') and key in ('arterial','major'):out['names'].append([t.get('name:en',t.get('name')),path])
    elif t.get('natural')=='coastline':key='coast'
    elif t.get('railway') in ('rail','light_rail','subway','monorail'):key='rail'
    elif 'building' in t:
        x,y=path[0]
        if not 72.807<x<72.887 or not 18.979<y<19.054:continue
        key='block'
        if t.get('height') or t.get('building:levels'):
            out['height'].append([t.get('height'),t.get('building:levels'),path])
    elif t.get('leisure') in ('park','garden','pitch','golf_course','playground','recreation_ground','stadium') or t.get('landuse') in ('grass','recreation_ground','forest','meadow','village_green') or t.get('natural') in ('wood','grassland','scrub','wetland'):key='park'
    elif t.get('natural')=='water' or t.get('water'):key='water'
    elif t.get('waterway') in ('river','stream','canal'):key='river'
    elif t.get('landuse') in ('industrial','railway','commercial','retail'):key='industry'
    else:continue
    out[key].append(path)
print({k:len(v) for k,v in out.items()})
import math
def project(point):
    x,y=point
    return [round((x-72.847)*100000),round((math.asinh(math.tan(math.radians(19.014)))-math.asinh(math.tan(math.radians(y))))*18000000/math.pi)]
def line(path):
    points=[]
    for v in path:
        q=project(v)
        if not points or q!=points[-1]:points.append(q)
    return 'M'+' '.join(f'{x},{y}' for x,y in points) if len(points)>1 else ''
def visible(p):
    x,y=p[0]
    return (72.767<x<72.928 and 18.954<y<19.077)
def pack(a):
    shores=a["coast"]
    while True:
        pair=next(((q,r) for q in shores for r in shores if q!=r and q[-1]==r[0]),None)
        if not pair:break
        q,r=pair; shores.remove(r);q+=r[1:]
    land=[p for p in shores if p[0]==p[-1]]
    east=next(p for p in shores if p[0][1]<18.916 and p[-1][1]>19.04)
    west=next(p for p in shores if p[0][1]>19.11 and p[-1][1]<18.916)
    land.append(east+[[east[-1][0],west[0][1]]]+west)
    layers={k:''.join(line(p) for p in a[k] if visible(p)) for k in ('water','river','road','arterial','major','rail','park','block','industry','path')}
    layers['land']=''.join(line(p) for p in land)
    places=[[name,*project(pt),kind=="suburb"] for name,kind,pt in a['places'] if name and name.isascii() and visible([pt])]
    roads=[]
    for name,p in a["names"]:
        if not visible(p) or not name.isascii():continue
        x,y=project(p[0]); xx,yy=project(p[-1])
        if math.hypot(x-xx,y-yy)>85: roads.append([name,x,y,xx,yy])
    models=[]
    for h,l,p in a['height']:
        if p[0]!=p[-1]:continue
        try:
            height=float(h.removesuffix('m')) if h else float(l)*3
        except ValueError:continue
        if 0<height<400:models.append([height,[project(pt) for pt in p]])
    models.sort(key=lambda b:b[1][0][1])
    target=Path('frontend/public/mumbai-context.json')
    target.parent.mkdir(exist_ok=True,parents=True)
    target.write_text(json.dumps(dict(source='OpenStreetMap contributors, western-zone-261228, ODbL 1.0',layers=layers,places=places,roads=roads,models=models),separators=(',',':')),encoding='utf8')
    print(target.stat().st_size,len(models))
pack(out)
