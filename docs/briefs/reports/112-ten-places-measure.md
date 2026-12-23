# Report 112: ten places, pinned data, proposed centre and size

Brief: `docs/briefs/112-ten-places-measure.md`. Date: 2026-12-23. Branch `brief-112`. Raw numbers: `docs/evidence/ten-places.json`. Scripts and crops: `/Volumes/geana/NAS-devbox/3d-cities/work/brief-112/` (`measure.py`, `res.json`, `run.log`).

**Measured** means that a command gave the number. **Assumed** means that it is my judgement. No scene was built. Nothing was fetched or pinned.

## 1. Proposal

Centres are `lat, lon`. Switches are `eubucco_transfer / eubucco_fill`. "Fill" is the share of fill buildings. "Default" is the share of default heights.

| Place | id | Centre | Size | Switches | Buildings | Fill | Default | Main warning |
|---|---|---|---|---|---:|---:|---:|---|
| Rădăuți | `radauti` | 47.84510, 25.91642, Piața Unirii `way/24379790` | 1500 | on / on | 2743 | 64.5 % | 11.6 % | Two thirds of the scene get flat roofs. |
| Onești | `onesti` | 46.24941, 26.76083, Primăria `way/350890439` | 1500 | on / on | 1339 | 27.6 % | 23.1 % | No main square in OSM. Many default heights. |
| Sibiu | `sibiu` | 45.79669, 24.15178, Piața Mare `way/24536785` | 1500 | off / on | 2970 | 11.5 % | 3.0 % | New aerial pin, terrain pin and tiled layout. |
| Târgu Mureș | `targu-mures` | 46.54480, 24.56080, Piața Trandafirilor `way/23051404` | 1500 | off / on | 4250 | 12.3 % | 0.7 % | 491 building parts. 4250 buildings. |
| Brăila | `braila` | 45.27150, 27.97428, Piața Traian `way/679994951` | 2000 | on / on | 3403 | 19.7 % | 15.8 % | 75 fill outlines lie on the Danube. |
| Galați | `galati` | 45.43570, 28.05406, Palatul Poștei `way/1149448658` | 2000 | on / on | 4005 | 44.9 % | 24.0 % | Flat fill roofs. The cathedral is outside. |
| Iași | `iasi` | 47.16380, 27.58220, 300 m south of Piața Unirii `relation/3406975` | 2000 | off / on | 3873 | 17.8 % | 6.6 % | The centre moves. The match (90.4 %) is near the threshold. |
| Băile Herculane | `herculane` | 44.88500, 22.41950, between the old baths and the new hotels | 2000 | off / off | 236 | 0 % | 0.4 % | Steep narrow valley. Terrain is the scene. |
| Sfântu Gheorghe | `sfantu-gheorghe` | 45.86740, 25.78660, 140 m north of Piața Libertății `way/998689473` | 1500 | on / on | 2432 | 19.9 % | 3.3 % | 38 % of the heights come from the area transfer. |
| Craiova | `craiova` | 44.31792, 23.79494, Piața Mihai Viteazul `way/361929800` | 1500 | on / on | 2741 | 20.0 % | 4.5 % | Hanul Cocor and Parcul Romanescu are outside. |

EUBUCCO regions (measured: all rows of a 1500 m box are in one file): Rădăuți, Onești, Iași RO21; Brăila, Galați RO22; Sibiu, Târgu Mureș, Sfântu Gheorghe RO12; Craiova RO41; Băile Herculane RO42. All assumed regions were correct.

## 2. Check against known numbers (measured)

| Place | Source | Outlines | Untagged match | Fill area share | Buildings | Height methods |
|---|---|---:|---:|---:|---:|---|
| Iași 1500 | brief 23 and the local release | 1949 | 90.8 % | 10.3 % | 2255 | 1855 estimate, 1 landmark, 234 levels, 157 default, 8 height |
| Iași 1500 | this run | 1949 | 90.8 % | 10.3 % | 2255 | 1856 estimate, 234 levels, 157 default, 8 height |
| Mândra 1500 | report 98 and the local release | 826 | 99.9 % | 7.9 % | 826 | 824 estimate, 1 levels, 1 default |
| Mândra 1500 | this run | 826 | 99.9 % | 7.9 % | 826 | 824 estimate, 1 levels, 1 default |

The only difference is the Iași landmark model, which this script does not apply.

## 3. Numbers for each window (measured)

Method: the pipeline's own functions, as in report 23. "Match" is the one-to-one EUBUCCO match of untagged outlines. "Half" is the share of untagged outlines that EUBUCCO covers at least half. "Missing" is the EUBUCCO area with no OSM building, divided by all EUBUCCO area in the window. "Named" counts the buildings of section 7 that are inside.

| Place | Window | OSM outlines | Tagged % | Match % | Half % | Missing % | Transfer / fill | Buildings | Fill % | Default % | Named |
|---|---|---:|---:|---:|---:|---:|---|---:|---:|---:|---|
| radauti | 1500 | 973 | 0.5 | 49.9 | 73.8 | 49.7 | on / on | 2743 | 64.5 | 11.6 | 9/10 |
| radauti | 2000 | 1689 | 1.1 | 32.7 | 59.8 | 53.7 | on / on | 4745 | 64.4 | 17.8 | 10/10 |
| onesti | 1500 | 969 | 25.8 | 26.1 | 70.5 | 15.5 | on / on | 1339 | 27.6 | 23.1 | 8/10 |
| onesti | 2000 | 1417 | 30.2 | 26.9 | 72.8 | 20.3 | on / on | 2156 | 34.3 | 17.5 | 9/10 |
| sibiu | 1500 | 2410 | 26.4 | 94.9 | 96.8 | 11.1 | off / on | 2970 | 11.5 | 3.0 | 10/10 |
| sibiu | 2000 | 4382 | 17.8 | 96.5 | 98.1 | 11.7 | off / on | 5382 | 14.5 | 2.3 | 10/10 |
| targu-mures | 1500 | 3265 | 37.7 | 98.5 | 99.8 | 13.0 | off / on | 4250 | 12.3 | 0.7 | 10/10 |
| targu-mures | 2000 | 5406 | 44.4 | 98.2 | 99.4 | 12.4 | off / on | 6892 | 13.6 | 0.8 | 10/10 |
| braila | 1500 | 1632 | 43.9 | 33.3 | 75.0 | 22.5 | on / on | 2052 | 20.4 | 18.8 | 6/10 |
| braila | 2000 | 2731 | 51.0 | 36.1 | 75.1 | 22.1 | on / on | 3403 | 19.7 | 15.8 | 9/10 |
| galati | 1500 | 1263 | 8.2 | 30.6 | 87.1 | 33.7 | on / on | 2357 | 46.3 | 22.7 | 8/10 |
| galati | 2000 | 2203 | 6.0 | 28.7 | 85.7 | 34.0 | on / on | 4005 | 44.9 | 24.0 | 8/10 |
| galati | 2000-north | 2494 | 4.8 | 37.1 | 87.5 | 32.0 | on / on | 4375 | 42.9 | 22.4 | 9/10 |
| iasi | 1500 | 1949 | 12.2 | 90.8 | 98.1 | 10.3 | off / on | 2255 | 13.3 | 7.0 | 8/10 |
| iasi | 2000 | 3330 | 12.9 | 91.8 | 98.0 | 14.9 | off / on | 4019 | 16.9 | 5.9 | 9/10 |
| iasi | 1500-moved | 1673 | 15.4 | 89.7 | 98.0 | 16.3 | on / on | 2154 | 21.6 | 2.6 | 8/10 |
| iasi | 2000-south | 3168 | 15.8 | 90.4 | 97.6 | 14.5 | off / on | 3873 | 17.8 | 6.6 | 9/10 |
| herculane | 1500 | 85 | 0.0 | 98.8 | 100.0 | 2.5 | off / off | 85 | 0.0 | 1.2 | 7/10 |
| herculane | 2000 | 145 | 0.0 | 97.9 | 99.3 | 3.5 | off / off | 145 | 0.0 | 2.1 | 7/10 |
| herculane | 2000-mid | 236 | 0.8 | 99.6 | 99.6 | 5.0 | off / off | 236 | 0.0 | 0.4 | 9/10 |
| herculane | 3000-mid | 268 | 0.7 | 99.6 | 99.6 | 8.8 | off / off | 268 | 0.0 | 0.4 | 10/10 |
| sfantu-gheorghe | 1500 | 1928 | 8.8 | 46.2 | 96.8 | 10.2 | on / on | 2417 | 20.2 | 2.6 | 10/10 |
| sfantu-gheorghe | 2000 | 2969 | 11.5 | 45.0 | 96.2 | 11.8 | on / on | 3754 | 20.9 | 2.9 | 10/10 |
| sfantu-gheorghe | 1500-north | 1947 | 8.7 | 42.9 | 96.1 | 10.7 | on / on | 2432 | 19.9 | 3.3 | 10/10 |
| craiova | 1500 | 2191 | 25.1 | 86.1 | 95.8 | 16.7 | on / on | 2741 | 20.0 | 4.5 | 9/10 |
| craiova | 2000 | 4568 | 16.7 | 72.7 | 92.4 | 17.2 | on / on | 5678 | 19.5 | 9.5 | 10/10 |

Window names: a number alone is the size in metres on the centre of section 1, except for Iași and Herculane (see below).

- `iasi` `1500` and `2000`: on Piața Unirii. `1500-moved`: 47.1630, 27.5830. `2000-south`: 47.1638, 27.5822 (proposed).
- `herculane` `1500` and `2000`: on the old baths centre, 44.8896, 22.4242. `2000-mid` (proposed) and `3000-mid`: between old and new parts.
- `galati` `2000-north`: 45.4383, 28.0545.
- `sfantu-gheorghe` `1500` and `2000`: on 45.8664, 25.7866. `1500-north`: proposed.

Borderline switches: Iași (match 90.4 %), Sibiu (missing 11.1 %), Sfântu Gheorghe (missing 10.7 %). The rule follows the number.

## 4. Places

**Rădăuți.** 1500 m. The 2000 m window adds one named church (`way/456109956`, 900 m south) and 2000 buildings, with a lower match (33 %) and more default heights (18 %). OSM maps only about half of the footprint area. Rail: 2.4 km inside.

**Onești.** OSM has no civic square. The Primăria point holds the Casa de Cultură and the Orthodox Cathedral, both 700 m south (measured). The 2000 m window adds the Evangelical church and 800 buildings; its fill share is 34 %. The Trotuș, Cașin and Oituz rivers are inside. Five road bridge ways.

**Sibiu.** 1500 m holds Piața Mare, Piața Mică, Piața Huet, Piața Cibin (570 m west), Turnul cu Pulbere (585 m north), Bastionul Haller and Teatrul Radu Stanca (610 m south). All 1981 m of mapped wall in the crop are inside. 2000 m has 5382 buildings and adds no named building, so I do not propose it.

**Târgu Mureș.** 1500 m holds all ten named buildings, which include the Culture Palace, both cathedrals on the square and the citadel church. 2000 m has 6892 buildings and reaches the Mureș. 778 m of walls are inside.

**Brăila.** 1500 m misses Palatul Agriculturii, the Primăria and the Valerianos mill. 2000 m holds all but the clock (`way/209192293`, 6 m², under the 8 m² minimum). The Danube is 17 % of the 2000 m window.
Radial plan (measured, streets within 500 m of Piața Traian): 2000 m cuts Calea Galați (1.0 km of 4.1 km inside), Calea Călărașilor (1.2 of 5.4 km) and Strada Școlilor (1.1 of 1.8 km). 1500 m also cuts Strada Mare, Strada Fața Portului and Bulevardul Alexandru Ioan Cuza.

**Galați.** The 2000 m window on Palatul Poștei holds the Precista church, the Navigation Palace and the river front (12 % water). It misses the Episcopal Cathedral (`way/850587438`, 1.3 km north) and the Saligny silo (`way/660756208`, 1.7 km east). The `2000-north` window gets the cathedral, but water falls to 5 %. I assume that the river front matters more.

**Iași.** The Palace of Culture (`relation/399268`) is outside both windows on Piața Unirii, also at 2000 m.

- `2000-south` (proposed): 3873 buildings. The Palace is inside. Only the university building A is outside; it is outside the current scene too. The north edge moves about 45 m south of the current edge.
- `1500-moved`: 2154 buildings. The Palace is inside. It loses the university library and building A. It needs the transfer (match 89.7 %).
- `2000` on Piața Unirii: 4019 buildings, without the Palace.

A moved centre needs a new aerial pin and a check of the existing overrides and layers (assumed).

**Băile Herculane.** The valley is narrow, and the two parts are about 1.5 km apart.

- `1500` and `2000` on the old centre hold the Imperial Baths, the pavilions, the casino, the church, the town hall, Hotel Cerna and Hotel Roman. They miss the new hotels Dacia, Afrodita and Minerva.
- `2000-mid` (proposed) holds both parts. It misses only Hotel Roman, about 150 m north of the edge.
- `3000-mid` holds all ten. It adds only 32 buildings and 36 tiles instead of 16.

OSM and EUBUCCO agree here (99.6 %), so the switches are off. There are only 236 buildings. The scene needs `forest: true` (assumed). The height of the large hotels was not checked.

**Sfântu Gheorghe.** 1500 m holds all ten named buildings. On Piața Libertății the centre point of the castle church (`way/143059483`) is 5 m inside the north edge on the first test centre. I move the centre 110 m north. 2000 m adds 1300 buildings and no named building.

**Craiova.** 1500 m misses only Hanul Cocor (`way/753419514`). 2000 m has 5678 buildings, and the match falls to 73 %. Parcul Romanescu is south of both windows (assumed from the place; not measured).

## 5. Fill quality

Fill buildings get flat roofs (report 98, Șona). Proposed windows, footprint area in m² (measured):

| Place | Fill outlines | < 60 | 60 to 150 | 150 to 400 | > 400 | Share of buildings % | On water |
|---|---:|---:|---:|---:|---:|---:|---:|
| radauti | 1770 | 558 | 582 | 563 | 67 | 64.5 | 0 |
| onesti | 370 | 264 | 60 | 34 | 12 | 27.6 | 0 |
| sibiu | 343 | 246 | 68 | 21 | 8 | 11.5 | 0 |
| targu-mures | 521 | 294 | 157 | 61 | 9 | 12.3 | 0 |
| braila | 671 | 282 | 178 | 119 | 92 | 19.7 | 75 |
| galati | 1798 | 695 | 548 | 416 | 139 | 44.9 | 29 |
| iasi | 690 | 351 | 206 | 105 | 28 | 17.8 | 1 |
| sfantu-gheorghe | 485 | 371 | 91 | 22 | 1 | 19.9 | 0 |
| craiova | 549 | 230 | 184 | 114 | 21 | 20.0 | 0 |

Judgement (assumed, no picture):

- **Spoils the scene:** Rădăuți (two of three buildings, many of house size) and Galați (almost half, 96 over 400 m²). Pitched fill roofs should come before these two builds.
- **Visible:** Onești (mostly sheds under 60 m²), Brăila (60 over 400 m²), Craiova, Iași, Sfântu Gheorghe (mostly sheds).
- **Small effect:** Sibiu and Târgu Mureș.

For Brăila and Galați, set `eubucco_fill_skip: {on_water: true}`. It removes the 75 and 29 outlines on water (ships, barges or pontoons: assumed). The building counts above include them.

## 6. Traps (measured, proposed windows)

| Place | Water % | Rail km | Bridge ways road / rail | Parts | Terrain (GLO-30, min to max) | Other |
|---|---:|---:|---|---:|---|---|
| Rădăuți | 0.1 | 2.4 | 0 / 0 | 0 | tile not pinned | |
| Onești | 2.1 | 0 | 5 / 0 | 0 | tile not pinned | three rivers |
| Sibiu | 0.5 | 2.5 | 2 / 0 | 251 | 406 to 442 m | upper and lower town; walls |
| Târgu Mureș | 0.8 | 0.7 | 20 / 0 | 491 | 307 to 367 m | citadel walls; canal |
| Brăila | 17.3 | 3.8 | 1 / 0 | 1 | tile not pinned | port: 65 warehouses, 36 industrial |
| Galați | 11.7 | 7.2 | 19 / 0 | 4 | tile not pinned | Danube front; port edge |
| Iași | 0.3 | 7.7 | 21 / 10 | 16 | 37 to 114 m | Bahlui river |
| Băile Herculane | 0.7 | 0 | 7 / 0 | 0 | tile not pinned | steep valley (assumed); Cerna |
| Sfântu Gheorghe | 0.2 | 0 | 11 / 0 | 0 | 520 to 573 m | Debren stream |
| Craiova | 0.1 | 0 | 2 / 2 | 1 | tile not pinned | |

- No proposed window crosses a whole-degree line (measured, with the 150 m terrain margin).
- No window holds a building with a ship or silo tag (measured). The Saligny silo in Galați is outside.
- Sibiu and Târgu Mureș: a parent outline that its parts cover leaves `buildings.json` (known engine behaviour, report 23). Key the overrides to the part ids.
- Sibiu: the current release is one 500 m file with a 150 m ring. The new scene needs `tile_m: 500`, `buffer_m: 0`, and a check of the overrides and the 300 m old-core radius. The orthophoto pin `sibiu` is for the old window. Use a new `aerial.source` name, or re-pin (assumed).

## 7. Named buildings

The list uses my choice of well-known buildings (assumed). "OUT" means outside the proposed window.

- **radauti** (1500): `way/328023037` Biserica Pogorârea Sfântului Duh din Rădăuți; `way/328014654` Mânăstirea Bogdana; `way/328014676` Primaria municipiului Rădăuți; `way/328033264` Biserica Sf. Nicolae; `way/328023032` Biserica Romano-Catolică Germană; `way/328034869` Templul evreiesc; `way/328029868` Biserica lipovenească din Rădăuți; `way/328118479` Biserica greco-catolică ucraineană „Nașterea Sfintei Fecioare Maria” din Rădăuți; `way/330883539` Biserica Sf. Dumitru; `way/456109956` Biserica Sf. Ilie (OUT).
- **onesti** (1500): `way/350890439` Primăria Onești; `way/212284149` Casa de Cultură; `way/1145644476` Catedrala Ortodoxă „Pogorârea Sfântul Duh”; `way/224936622` Biserica "Sfântul Nicolae"; `way/212261496` Biblioteca Municipală Radu Rosetti; `way/212283762` Hotel Trotuș; `way/224935678` Victoria Shopping Center; `way/1145644475` Biserica „Sfinții Apostoli Petru și Paul“; `way/212308495` Biserica Evanghelică Română (OUT); `way/212315633` ? (OUT).
- **sibiu** (1500): `way/585720583` Catedrala Evanghelică "Sfânta Maria"; `way/40253784` Turnul Sfatului; `way/40124717` Primăria Municipiului Sibiu; `relation/6565010` Palatul Brukenthal; `way/40253668` Biserica Romano Catolică "Sfânta Treime"; `way/40251919` Catedrala Mitropolitană Ortodoxă "Sfânta Treime"; `way/254825036` Teatrul Național Radu Stanca; `way/46705712` Turnul cu Pulbere (sec XVI); `way/442093480` Bastionul Haller; `way/96119420` Piața Huet (1677).
- **targu-mures** (1500): `relation/5437041` Palatul Culturii; `way/31530825` Primăria Târgu Mureș; `way/31530870` Catedrala Înălțarea Domnului; `way/31530807` Biserica Sfântul Ioan Botezătorul; `way/87791960` Biserica din cetate; `relation/2297456` Tribunalul Mureș; `way/42113694` Teatrul Național Târgu Mureș; `way/31530630` Sinagoga Mare; `way/31530989` Palatul Apollo; `way/87936591` Biserica Bob, Sf. Nicolae.
- **braila** (2000): `way/586666594` Teatrul „Maria Filotti” Brăila; `way/494441220` Muzeul Brăilei; `way/494572983` Biserica „Sfinții Arhangheli Mihail și Gavriil"; `way/92732261` Palatul Agriculturii; `way/93044467` Primăria/Prefectura/Consiliul Județean Brăila; `way/210260493` Gara fluvială (1906-1907); `way/586672572` Biserica Greacă „Buna Vestire”; `way/209192293` Orologiu (OUT); `way/589501046` Moara Valerianos & Lykiardopoulos (1911-1912); `way/209281152` Moara Violatos (1898).
- **galati** (2000): `way/685047508` Biserica Fortificată Precista; `way/42505464` Palatul Navigației; `way/30641872` Teatrul Dramatic "Fani Tardini"; `way/27229950` Primăria Galați; `way/850587438` Catedrala Episcopală "Sf. Nicolae" (OUT); `way/525299228` Palatul Gheorghiu; `way/202944051` National Bank of Romania - Galați; `way/735343093` Biserica „Schimbarea la Față"; `way/660756208` ? (OUT); `way/30641866` Corp U - Universitatea „Dunărea de Jos”.
- **iasi** (2000-south): `relation/399268` Palatul Culturii; `way/203149116` Catedrala Mitropolitană din Iaşi; `way/210661473` Teatrul Național „Vasile Alecsandri”; `way/210665367` Primăria Iași; `way/42251470` Mănăstirea Ortodoxă „Sfinții Trei Ierarhi”; `way/165812504` Catedrala Catolică Sfânta Fecioară Maria, Regină; `way/48994676` Turnul Goliei; `relation/399264` Biblioteca Centrală Universitară "Mihai Eminescu"; `relation/396994` Universitatea Alexandru Ioan Cuza - Corpul A (OUT); `way/203082521` Biserica Ortodoxă „Sfântul Spiridon”.
- **herculane** (2000-mid): `way/271718930` Băile Imperiale Austriece; `relation/3626417` Pavilionul 4; `way/271690057` Pavilionul 6; `way/271690044` Hotel Roman (OUT); `way/271714973` Hotel Cerna; `way/271690050` Biserica Romano-Catolică; `way/439712133` Primăria Băile Herculane; `way/271686154` Hotel Dacia Băile Herculane; `way/271686150` Hotel Minerva; `way/271686151` Hotel Afrodita.
- **sfantu-gheorghe** (1500-north): `way/142893878` Teatrul "Tamási Áron"; `way/143232918` Muzeul Național Secuiesc; `way/144132372` Biblioteca Județeană "Bod Péter"; `way/144215240` Muzeul Național al Carpaților Răsăriteni; `way/142898169` Catedrala Ortodoxă; `way/34698839` Biserica Romano-Catolică "Sfântul Iosif"; `way/142896795` Biserica unitariană; `way/143059483` Vártemplom; `way/144215654` Casa cu Arcade; `way/142896793` Tribunal.
- **craiova** (1500): `way/292832237` Palatul Constantin Mihail; `way/151414404` Teatrul Național Marin Sorescu; `relation/9506449` Universitatea din Craiova; `way/224300731` Casa Băniei; `way/843620632` Biserica Madona Dudu; `way/746332079` Băile Comunale; `way/325703363` Judecătoria Craiova; `way/319764431` Casa Gabroveanu; `way/687645739` Templul Coral; `way/753419514` Hanul Cocor (OUT).

## 8. Cost of the missing windows (not fetched)

| Item | Requests | Bytes (assumed from earlier pins) |
|---|---:|---|
| Orthophoto, 1500 m, 3200 px, one piece: Rădăuți, Onești, Sibiu, Târgu Mureș, Sfântu Gheorghe, Craiova | 1 each, 6 | 13 to 20 MB each |
| Orthophoto, 2000 m, 4200 px, four pieces: Brăila, Galați, Iași, Herculane | 4 each, 16 | 23 to 35 MB each |
| GEDTM30 window, all ten places (the Iași and Sibiu pins are too small) | 1 each, 10 | under 30 KB each |
| GLO-30 tiles N47E025, N46E026, N45E027, N45E028, N44E022, N44E023 | 6 | 35 to 45 MB each |
| Total | 38 | about 0.4 to 0.55 GB |

Measured on six pins: 1.3 to 2.0 bytes for each orthophoto pixel. EUBUCCO and OSM need no download. The orthophoto coverage of the new places was not checked.

## 9. Ranking by expected result (assumed, from the numbers)

1. Sibiu: rich tags, parts and walls; 3 % default heights.
2. Târgu Mureș: 525 tagged heights; 0.7 % default.
3. Iași: a working scene that gains the Palace of Culture.
4. Sfântu Gheorghe: all named buildings, few defaults; small fill sheds.
5. Craiova: good tags, 20 % fill.
6. Băile Herculane: clean data and a strong landscape; few buildings; 30 m terrain may be coarse.
7. Brăila: the radial plan and the Danube read well; 16 % default and large fill blocks.
8. Onești: 23 % default heights and no clear centre.
9. Galați: 45 % flat fill and 24 % default.
10. Rădăuți: 65 % flat fill.

## 10. Not done

- No build, no picture, no check of EUBUCCO heights.
- No landmark model, mesh or override for the new places.
- Fill roofs on the ground, ships and port sheds were not looked at on imagery.
- Terrain range for six places: the GLO-30 tile is not pinned.
