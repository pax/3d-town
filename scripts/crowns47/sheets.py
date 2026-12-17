"""usage: sheets.py q1 | q2 | q3. Writes numbered contact sheets and a JSON list of the crowns, into the scratch folder."""
import json, random, sys
from lib import *

PER = 20

def make(town, items, name, polys=True):
    rows, ctx = analyse(town)
    key = {(r["x"], r["y"]): r for r in rows}
    ctx["_"] = 1
    P = ctx["d"]["bpolys"] if polys else None
    tiles = []
    for i, it in enumerate(items):
        tiles.append(tile(ctx, it["x"], it["y"], it["r"], i, polys=P))
        if len(tiles) == PER or i == len(items) - 1:
            n = i // PER
            sheet(tiles, W + f"{name}-{n:02d}.png"); tiles = []
    json.dump(items, open(W + f"{name}.json", "w"))
    print(name, len(items), "->", (len(items) + PER - 1) // PER, "sheets")

if __name__ == "__main__":
    allrows = json.load(open(W + "rows.json"))
    q = sys.argv[1]
    if q == "q1":
        ora = [r for r in allrows["oradea"] if r["status"] == "roof"]
        bra = [r for r in allrows["brasov"] if r["status"] == "roof"]
        random.Random(47).shuffle(bra); bra = bra[:80]
        make("oradea", ora, "q1-oradea"); make("brasov", bra, "q1-brasov")
    if q == "q2":
        for t in ["cluj", "brasov", "sibiu"]:
            c = [r for r in allrows[t] if r["status"] == "kept" and r["ov"] > 0.20]
            tot = len([r for r in allrows[t] if r["status"] == "kept"])
            print(t, "kept", tot, "overlap>20%", len(c))
            random.Random(47).shuffle(c); c = c[:40]
            make(t, c, f"q2-{t}")
    if q == "q3":
        c = [r for r in allrows["brasov"] if r["status"] in ("roof", "zone") and abs(r["x"] - 170) <= 70 and abs(r["y"] + 370) <= 70]
        print(len(c), "lost in window")
        make("brasov", c, "q3-brasov")
