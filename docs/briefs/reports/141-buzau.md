# Report 141: Buzău

Brief: `docs/briefs/141-buzau.md`. Date: 2026-12-25. Branch `brief-141`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Windows (measured before the build)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-141/tools/measure.py`, `work/brief-141/res.json`.
OSM and EUBUCCO RO22 are the pinned files. All rows are region RO22.

| Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Buildings | Fill % | Default % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| 1500 | 45.15367, 26.82037 | 2936 | 14.1 | 85.2 | 11.7 | 3335 | 11.3 | 5.6 |
| 1500-s | 45.15150, 26.82000 | 3338 | 12.2 | 88.3 | 10.5 | 3685 | 8.8 | 4.4 |
| 2000 | 45.15367, 26.82037 | 5083 | 12.0 | 87.2 | 14.9 | 5936 | 14.0 | 5.1 |
| 2000-s | 45.15000, 26.81800 | 5404 | 12.3 | 89.1 | 13.1 | 6065 | 10.5 | 4.6 |
| 2000-w | 45.15050, 26.81500 | 5032 | 12.9 | 87.0 | 11.8 | 5704 | 11.3 | 5.5 |
| **2000-b** | 45.15000, 26.81720 | 5301 | 12.0 | 88.4 | 12.0 | 5955 | 10.5 | 4.9 |

- **Choice: 2000-b.** It holds Piața Dacia with the Palatul Comunal, the cathedral and the palace of the bishopric, the railway station, the theatre and the county museum.
- Crâng park (centre about 45.146, 26.798) does not fit in a 2000 m window that holds the station.
- Switches: `eubucco_transfer` on (match under 90 %), `eubucco_fill` on (missing area over 10 %).
- The 1500 m windows hold the Palatul Comunal and the cathedral too. They are the fallback if the 2000 m scene exceeds 12 MB.
