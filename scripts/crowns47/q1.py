"""Question 1/2/3 sheets and lists. usage: python q.py <stage>"""
import json, sys, random
import numpy as np
from lib import *

def run():
    out = {}
    for t in ["oradea", "brasov", "cluj", "sibiu"]:
        rows, ctx = analyse(t); overlap(rows, ctx)
        out[t] = rows
        from collections import Counter
        print(t, Counter(r["status"] for r in rows))
    json.dump(out, open(W + "rows.json", "w"))

if __name__ == "__main__":
    run()
