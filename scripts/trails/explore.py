import sys, pickle, collections
sys.path.insert(0, "/Users/pax/xdev/l/3d-town-trails/scripts/trails")
import osmload
nodes, nt, ways, rels = osmload.load(sys.argv[1])
pickle.dump((nodes, nt, ways, rels), open(sys.argv[2], "wb"))
print(len(nodes), len(nt), len(ways), len(rels))
def bb(wids):
    pts = [nodes[n] for w in wids if w in ways for n in ways[w][0] if n in nodes]
    return (min(p[0] for p in pts), min(p[1] for p in pts), max(p[0] for p in pts), max(p[1] for p in pts)) if pts else None
c = collections.Counter(tg.get("route") for tg, m in rels.values() if tg.get("type") == "route"); print(c)
for rid, (tg, m) in rels.items():
    if tg.get("type") == "route" and tg.get("route") in ("piste", "ski"):
        print(rid, tg.get("name"), tg.get("piste:type"), tg.get("piste:difficulty"), bb([x[1] for x in m if x[0] == "way"]))
n = 0
for wid, (r, tg) in ways.items():
    if "piste:type" in tg or "aerialway" in tg:
        pts = [nodes[x] for x in r if x in nodes]
        print("way", wid, tg.get("piste:type"), tg.get("aerialway"), tg.get("name") or tg.get("piste:name"), "%.4f %.4f" % (sum(p[0] for p in pts)/len(pts), sum(p[1] for p in pts)/len(pts)))
