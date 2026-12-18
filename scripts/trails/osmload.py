"""Load an OSM XML crop (from `osmium extract`) into plain dicts. Standard library only. Used by the T01 scripts."""
import xml.etree.ElementTree as ET


def load(path):
    nodes, node_tags, ways, rels = {}, {}, {}, {}
    for _, el in ET.iterparse(path, events=("end",)):
        t = el.tag
        if t == "node":
            i = int(el.get("id"))
            nodes[i] = (float(el.get("lon")), float(el.get("lat")))
            tg = {x.get("k"): x.get("v") for x in el.iterfind("tag")}
            if tg:
                node_tags[i] = tg
            el.clear()
        elif t == "way":
            ways[int(el.get("id"))] = ([int(r.get("ref")) for r in el.iterfind("nd")],
                                       {x.get("k"): x.get("v") for x in el.iterfind("tag")})
            el.clear()
        elif t == "relation":
            rels[int(el.get("id"))] = ({x.get("k"): x.get("v") for x in el.iterfind("tag")},
                                       [(m.get("type"), int(m.get("ref")), m.get("role")) for m in el.iterfind("member")])
            el.clear()
    return nodes, node_tags, ways, rels
