"""Brief 63, item 4: Commons files of the Sighisoara wall-tower categories, with licence, description, camera position and heading.
Standard library only; generic client name; one request about every 4 s; a 429 makes it wait 30 s, then 90 s. Usage: python scripts/small63_commons.py OUTDIR
Writes OUTDIR/api/<tower>.json (one record per file). Downloads nothing but the API text."""
import sys, json, re, time, urllib.request, urllib.parse, urllib.error
from pathlib import Path

UA = "generic-research-client/1.0"
CATS = {"fierarilor": "Blacksmiths' tower in Sighișoara", "macelarilor": "Butchers' tower in Sighișoara", "cojocarilor": "Furriers' tower in Sighișoara",
        "franghierilor": "Ropemakers' tower in Sighișoara", "cizmarilor": "Shoemakers' tower in Sighișoara", "croitorilor": "Tailors' tower in Sighișoara",
        "tabacarilor": "Tanners' tower in Sighișoara", "cositorarilor": "Tinsmiths' Tower in Sighișoara"}


def api(**kw):
    url = "https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode({**kw, "format": "json"})
    for wait in (4, 30, 90, 180):
        time.sleep(wait)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=60) as r:
                return json.load(r)
        except urllib.error.HTTPError as e:
            if e.code != 429:
                raise
            print("429, wait", flush=True)
    raise RuntimeError("rate limited")


def members(cat):
    out, cont = [], {}
    while True:
        d = api(action="query", list="categorymembers", cmtitle="Category:" + cat, cmtype="file", cmlimit=200, **cont)
        out += [m["title"] for m in d["query"]["categorymembers"]]
        if "continue" not in d:
            return out
        cont = d["continue"]


def details(titles):
    res = {}
    for i in range(0, len(titles), 20):
        d = api(action="query", titles="|".join(titles[i:i + 20]), prop="imageinfo|coordinates|revisions|categories", iiprop="extmetadata|url|size",
                iiextmetadatafilter="LicenseShortName|ImageDescription|GPSLatitude|GPSLongitude|GPSImgDirection|DateTimeOriginal|Artist|ObjectName",
                colimit=20, rvprop="content", rvslots="main", cllimit=50)
        for p in d["query"]["pages"].values():
            ii = (p.get("imageinfo") or [{}])[0]
            em = {k: v.get("value") for k, v in (ii.get("extmetadata") or {}).items()}
            text = ((p.get("revisions") or [{}])[0].get("slots", {}).get("main", {}).get("*")) or ""
            loc = re.findall(r"\{\{\s*(?:Location|Location dec|Object location)[^}]*\}\}", text, flags=re.I)
            head = re.findall(r"heading\s*[:=]\s*([0-9.]+)", " ".join(loc))
            res[p["title"]] = dict(url=ii.get("url"), size=[ii.get("width"), ii.get("height")], meta=em, coordinates=p.get("coordinates"), location_templates=loc, heading=head,
                                   categories=[c["title"] for c in p.get("categories", [])])
    return res


if __name__ == "__main__":
    out = Path(sys.argv[1]) / "api"
    out.mkdir(parents=True, exist_ok=True)
    for tower, cat in CATS.items():
        if (out / f"{tower}.json").exists():
            continue
        t = members(cat)
        (out / f"{tower}.json").write_text(json.dumps({"category": cat, "files": details(t)}, ensure_ascii=False, indent=1))
        print(tower, len(t), "files", flush=True)


def download(outdir, items):
    """items: list of (Commons file title without 'File:', local name). Special:FilePath with width 1400 (a thumbnail, not the original); 3 s between requests."""
    for title, local in items:
        p = Path(outdir) / local
        if p.exists() and p.stat().st_size > 1000:
            continue
        url = "https://commons.wikimedia.org/wiki/Special:FilePath/" + urllib.parse.quote(title.replace(" ", "_")) + "?width=1400"
        time.sleep(3)
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers={"User-Agent": UA}), timeout=90) as r:
                p.write_bytes(r.read())
            print(local, p.stat().st_size, flush=True)
        except Exception as e:
            print(local, "FAILED", e, flush=True)
