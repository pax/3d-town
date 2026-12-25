# Report 145: Arad and Piatra-Neamț

## 1. Windows (measured before the builds)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-145/tools/measure.py`, `work/brief-145/res.json`.

| Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Buildings | Fill % | Default % |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| arad 2000 | 46.1765, 21.3195 | 1957 | 37.1 | 85.0 | 22.0 | 2757 | 28.7 | 4.8 |
| arad 2000-s | 46.1755, 21.3190 | 1992 | 35.3 | 87.4 | 24.0 | 2804 | 28.7 | 4.1 |
| arad 2500 | 46.1755, 21.3220 | 2425 | 35.3 | 83.8 | 30.9 | 4190 | 41.9 | 4.5 |
| **arad 2500-e** | 46.1750, 21.3250 | 2201 | 37.8 | 81.3 | 29.8 | 3819 | 42.2 | 5.1 |
| piatra-neamt 1500 | 46.9330, 26.3685 | 1764 | 29.8 | 95.2 | 10.4 | 1875 | 5.9 | 3.2 |
| piatra-neamt 2000 | 46.9335, 26.3680 | 2800 | 30.9 | 95.7 | 10.7 | 3012 | 7.0 | 2.8 |
| **piatra-neamt 2000-n** | 46.9355, 26.3680 | 2612 | 30.0 | 96.0 | 12.2 | 2847 | 8.2 | 2.6 |
| piatra-neamt 2500 | 46.9335, 26.3700 | 3805 | 34.7 | 95.1 | 11.2 | 4189 | 9.1 | 2.9 |

- **Arad: 2500 m.** It holds the Palatul Administrativ, the theatre, the Palatul Cultural, the Red Church, both cathedrals and the whole fortress (OSM outline 21.326 to 21.339 E). A 2000 m window cannot hold the fortress. The build centre is 46.1755, 21.3242 (between the two 2500 rows), so that the west part keeps the cathedral square.
- **Piatra-Neamț: 2000 m, moved north.** It holds Curtea Domnească, the tower, the pedestrian centre, the station, the lower station of the gondola and the Cozla slope with the upper terminal.
- Switches: Arad `eubucco_transfer` on and `eubucco_fill` on. Piatra-Neamț `eubucco_transfer` off (match over 90 %) and `eubucco_fill` on (missing area over 10 %).
