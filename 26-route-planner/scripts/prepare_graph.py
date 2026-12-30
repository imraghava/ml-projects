"""Builds data/graph.bin, the Chicago drivable street graph, from the City of Chicago's street centerline file.

The source is the City's open-source release of its street centerlines (MIT License, 2013):
https://github.com/Chicago/osd-street-center-line (data/Transportation.geojson, 56,321 street segments, each with a
from-node and a to-node id, a one-way flag and a street class).

    git clone --depth 1 https://github.com/Chicago/osd-street-center-line /tmp/osd
    python3 scripts/prepare_graph.py /tmp/osd/data/Transportation.geojson

What it keeps: segments in use (STATUS N) of the drivable classes (1 expressways and Lake Shore Drive, 2 arterials,
3 collectors, 4 local streets, 5 courts and places, 7 lower-level streets such as Lower Wacker, 9 expressway ramps,
E other street segments); it drops rivers, airport runways and service roads (RIV, 99, S). One-way segments
(DIR_TRAVEL F or T) get one direction, the rest both. Then it keeps the largest strongly connected part, so every
place can reach every other place.

The file it writes (little-endian):
    "CHI1", uint32 n, uint32 m, uint32 names_bytes, float64 lat0, float64 lon0
    float32 x[n], float32 y[n]          metres east and north of (lat0, lon0)
    uint32 offsets[n + 1], uint32 to[m] edges out of each node (compressed sparse rows)
    float32 length[m]                   metres along the street's own shape
    uint8 class[m]                      0..7 for classes 1, 2, 3, 4, 5, 7, 9, E
    uint16 name[m]                      index into the names
    names                               UTF-8, joined with "\\n"
"""

import hashlib
import json
import math
import struct
import sys
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "data" / "graph.bin"
CLASSES = ["1", "2", "3", "4", "5", "7", "9", "E"]
LAT0, LON0 = 41.84, -87.68
R = 6371008.8


def project(lon, lat):
    k = math.pi / 180 * R
    return (lon - LON0) * k * math.cos(math.radians(LAT0)), (lat - LAT0) * k


def street_name(p):
    parts = [p.get("PRE_DIR"), p.get("STREET_NAM"), p.get("STREET_TYP"), p.get("SUF_DIR")]
    name = " ".join(s.strip() for s in parts if s and s.strip())
    if not name:
        return "unnamed street"
    # capitalise word by word, keeping ordinals like 57th and 1st as they are (str.title() would give "57Th")
    words = [w if w[:1].isdigit() else w.capitalize() for w in name.lower().split()]
    return " ".join(words).replace("Expy", "Expressway")


def largest_scc(n, adj):
    """Iterative Tarjan; returns the set of nodes in the largest strongly connected component."""
    index, low, on, stack, comp = [-1] * n, [0] * n, [False] * n, [], [-1] * n
    counter, ncomp = 0, 0
    for root in range(n):
        if index[root] != -1:
            continue
        work = [(root, 0)]
        while work:
            v, i = work.pop()
            if i == 0:
                index[v] = low[v] = counter
                counter += 1
                stack.append(v)
                on[v] = True
            recurse = False
            for j in range(i, len(adj[v])):
                w = adj[v][j]
                if index[w] == -1:
                    work.append((v, j + 1))
                    work.append((w, 0))
                    recurse = True
                    break
                if on[w]:
                    low[v] = min(low[v], index[w])
            if recurse:
                continue
            if low[v] == index[v]:
                while True:
                    w = stack.pop()
                    on[w] = False
                    comp[w] = ncomp
                    if w == v:
                        break
                ncomp += 1
            if work:
                u = work[-1][0]
                low[u] = min(low[u], low[v])
    sizes = Counter(comp)
    best = sizes.most_common(1)[0][0]
    return {v for v in range(n) if comp[v] == best}, len(sizes)


def main(src):
    feats = json.load(open(src))["features"]
    kept, dropped = [], Counter()
    for f in feats:
        p, g = f["properties"], f["geometry"]
        if not g or p.get("STATUS") != "N" or p.get("CLASS") not in CLASSES:
            dropped[(p.get("CLASS"), p.get("STATUS"))] += 1
            continue
        kept.append(f)
    ids, pts = {}, defaultdict(list)
    segs = []
    for f in kept:
        p, coords = f["properties"], f["geometry"]["coordinates"]
        if f["geometry"]["type"] == "MultiLineString":
            coords = [c for line in coords for c in line]
        xy = [project(c[0], c[1]) for c in coords]
        length = sum(math.dist(a, b) for a, b in zip(xy, xy[1:]))
        a, b = int(p["FNODE_ID"]), int(p["TNODE_ID"])
        if a == b or length <= 0:
            continue
        pts[a].append(xy[0])
        pts[b].append(xy[-1])
        segs.append((a, b, length, CLASSES.index(p["CLASS"]), street_name(p), p.get("DIR_TRAVEL") or "B"))
    for a in sorted(pts):
        ids[a] = len(ids)
    n0 = len(ids)
    edges = {}
    for a, b, length, cls, name, d in segs:
        u, v = ids[a], ids[b]
        for s, t in ([(u, v)] if d == "F" else [(v, u)] if d == "T" else [(u, v), (v, u)]):
            key = (s, t)
            if key not in edges or edges[key][0] > length:
                edges[key] = (length, cls, name)
    adj = [[] for _ in range(n0)]
    for s, t in edges:
        adj[s].append(t)
    big, ncomp = largest_scc(n0, adj)
    order = sorted(big)
    new = {v: i for i, v in enumerate(order)}
    coords = {}
    for a, i in ids.items():
        if i in new:
            xs = pts[a]
            coords[new[i]] = (sum(x for x, _ in xs) / len(xs), sum(y for _, y in xs) / len(xs))
    out = defaultdict(list)
    for (s, t), e in edges.items():
        if s in new and t in new:
            out[new[s]].append((new[t], *e))
    names = sorted({e[3] for lst in out.values() for e in lst})
    name_id = {s: i for i, s in enumerate(names)}
    n = len(order)
    offs, to, ln, cl, nm = [0], [], [], [], []
    for u in range(n):
        for t, length, cls, name in sorted(out[u]):
            to.append(t)
            ln.append(length)
            cl.append(cls)
            nm.append(name_id[name])
        offs.append(len(to))
    m = len(to)
    blob = "\n".join(names).encode()
    buf = bytearray(b"CHI1")
    buf += struct.pack("<IIIdd", n, m, len(blob), LAT0, LON0)
    buf += struct.pack(f"<{n}f", *[coords[i][0] for i in range(n)])
    buf += struct.pack(f"<{n}f", *[coords[i][1] for i in range(n)])
    buf += struct.pack(f"<{n + 1}I", *offs)
    buf += struct.pack(f"<{m}I", *to)
    buf += struct.pack(f"<{m}f", *ln)
    buf += bytes(cl)
    buf += struct.pack(f"<{m}H", *nm)
    buf += blob
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_bytes(buf)
    km = sum(ln) / 1000
    print(f"segments: {len(feats)} in the file, {len(kept)} drivable and in use; dropped by (class, status): "
          f"{dict(dropped.most_common(8))}")
    print(f"graph: {n0} intersections, {len(edges)} one-way edges; {ncomp} strongly connected parts; "
          f"kept the largest: {n} intersections, {m} edges, {km:.0f} km of directed street, {len(names)} street names")
    print(f"one-way edges: {sum(1 for (s, t) in edges if (t, s) not in edges)}; by class: {dict(Counter(cl))}")
    print(f"wrote {OUT} ({len(buf) / 1e6:.2f} MB, sha256 {hashlib.sha256(buf).hexdigest()[:16]})")


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "/tmp/osd/data/Transportation.geojson")
