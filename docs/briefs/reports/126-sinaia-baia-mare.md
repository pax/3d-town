# Report 126: Sinaia and Baia Mare, bare scenes

Brief: `docs/briefs/126-sinaia-baia-mare.md`. Date: 2026-12-24. Branch `brief-126`.
**Measured** means that a command gave the number. **Assumed** means that it is my judgement.

## 1. Windows (measured before the builds)

Method: report 112 (the pipeline's own functions). Script and raw numbers: `work/brief-126/tools/measure.py`, `work/brief-126/res.json`.

| Place | Window | Centre (lat, lon) | OSM outlines | Tagged % | Match, untagged % | EUBUCCO area not in OSM % | Transfer / fill | Buildings | Fill % | Default % |
|---|---|---|---:|---:|---:|---:|---|---:|---:|---:|
| sinaia | 1500 | 45.35545, 25.54462 | 945 | 3.1 | 76.0 | 11.9 | on / on | 1219 | 11.6 | 11.2 |
| sinaia | **2000** | 45.35365, 25.54460 | 1409 | 2.8 | 77.9 | 8.4 | on / off | 1541 | 0 | 12.4 |
| sinaia | 2500 | 45.35275, 25.54498 | 1680 | 2.4 | 79.1 | 7.8 | on / off | 1812 | 0 | 11.8 |
| baia-mare | 1500 | 47.65783, 23.58105 | 1553 | 1.2 | 74.3 | 40.6 | on / on | 2918 | 46.8 | 9.1 |
| baia-mare | 2000 | 47.65691, 23.57974 | 2405 | 5.2 | 79.0 | 36.0 | on / on | 4495 | 46.5 | 6.5 |
| baia-mare | **2000-s** | 47.65411, 23.57849 | 2146 | 10.8 | 77.1 | 34.3 | on / on | 4099 | 47.6 | 6.9 |

The chosen rows are bold. The build centre of Baia Mare is 36 m north of the `2000-s` row (47.6545, 23.5785).

- **Sinaia, 2000 m.** The 1500 m window holds Peleș, Pelișor, Foișor, the monastery, the Casino, the station and the cable car station. It misses the Primăria (29 m south) and the lower gondola station. The 2000 m window holds all of them. 2500 m adds 270 buildings and no named sight. Terrain in 2000 m: 784 to 1074 m.
- **Baia Mare, 2000 m moved south.** It holds Piața Libertății, Turnul Ștefan, Bastionul Măcelarilor, the Holy Trinity church and the new cathedral (`way/443642540`, 1.5 km south of the square). It loses the north part of Parcul Regina Maria and the village museum. The station does not fit any of these windows.
- "Catedrala Sfânta Treime" of the brief is two buildings. `way/467723691` is the old church next to Turnul Ștefan. `way/443642540` is the large new cathedral (OSM name "Catedrala Ortodoxă Episcopală Sfânta Treime"). The window holds both (assumed: the brief lists the old one).
- "Casa Iancu de Hunedoara" has no named object in the OSM crop. It stands on Piața Libertății (assumed), inside the window.
