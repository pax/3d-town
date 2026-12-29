# Brief 159: Yogyakarta, second push

Owner, 2026-12-29: "let's do another push on Yogyakarta", with 61 pictures in `tmp/images/yogyakarta/` (main checkout). Rules: `00-place-rules.md`. Read reports 139 and 147 and sections 35 and 35.1 of `docs/specs/landmarks-ten-places.md` first.

## Sources

- Owner pictures: photos, screenshots of Sketchfab models, Google Earth views taken by hand. For measuring only. Never in git, never published. Mark a measure from Google Earth as `google-earth` in the spec.
- Commons photos: `work/brief-159/photos/` with `meta.json` (author, licence). The overseer fetched them. **Do not send more requests to Commons**: it answers 429.
- Sketchfab: Gramedia, the Tugu of AufaAzfar, the Vredeburg diorama and Monjali have no download and no licence. Look at them for proportions, copy no geometry. The CC BY models need a login; nobody downloads them. We build our own `composed` models.
- A picture of another person's 3D model is weaker evidence than a photo. Where they disagree, follow the photo.

## Part A (branch `brief-159a`): the centre and the south

| Model | OSM | Today | Known |
|---|---|---|---|
| `bni_titik_nol` | relation/6264058 | plain, 30 m (OSM tag, too high) | photo: white art deco, three storeys, hip roofs of red tiles, a square tower with a hip roof at the entrance, cut corner |
| `javasche_bank` | way/283720504 | plain, 25 m | two square towers with grey domes at the street front, pediment between, hip roof of red tiles |
| `kantor_pos` | way/283720477 | plain, 25 m | Commons photos |
| `pasar_prawirotaman` | way/279488024 | a flat slab of 3 m | two photos: four storeys, green and pink corner towers with hip roofs, open galleries, upper hall set back |
| `gramedia_sudirman` | way/120853117 | plain, 15 m | six screenshots: two skirts of brown tiles, dormers, flat rear part |

## Part B (branch `brief-159b`): the campus, Taman Sari, the ring of the Kraton

| Model | OSM | Today | Known |
|---|---|---|---|
| `grha_sabha_pramana` | way/119054315 | a flat slab of 9 m | aerial photo: very large joglo roof, porch with an own roof on the south axis, two side pavilions |
| `masjid_kampus_ugm` | way/265567214 | a flat block | aerial photo: octagonal impression of a two-tier tile roof with a silver ribbed cone |
| `menara_masjid_kampus` | way/571860581 | a grey octagon of 60 m | aerial photo: slim yellow shaft, ring balconies, gold tip. Check the 60 m |
| `gapura_agung` | the west gate of Taman Sari: find its outline in OSM | none | Commons photos of both faces |
| `pojok_beteng_*` (four) and `plengkung_*` (two) | way/273193684, 928792511, 1152817623, 1266063992; way/121643301, 529349093 | plain houses with tile roofs | white bastions with a parapet and a small turret; arched gates. A model only with photo evidence; else tell the overseer, and the outline gets a flat white block |

## Part C (overseer, branch `brief-159`)

Walls of the Kraton (`walls:`), wrong heights at Titik Nol and in Vredeburg, sand on Alun-Alun Kidul, names of the new sights, first view under 4.5 MB, full build, e2e, report.

## Rules for parts A and B

- Add the entries at the **end** of `towns/yogyakarta/overrides/landmarks.yaml`, under one comment line with the part. Own test file `test_landmarks_159a.py` or `159b.py`, own outlines file, on the pattern of `test_landmarks_139.py`. Own spec section: 35.2 (A), 35.3 (B).
- 600 to 2,500 triangles for a model; fewer for a gate or a bastion. The first view of the city is almost full: put triangles where they show from 200 m.
- Label each measure: published, photo, google-earth or assumed. Without a second side, do not invent a facade: right roof form, plain walls, marked as assumed.
- Compare each model from four sides beside the photos, and correct it before you report.
- Work on a test scene of 1 km or less, or on the model alone. **No full city build**: the overseer makes one. One build at a time for each agent.
- Keep each command short. Run independent tests in parallel parts, at most two processes for each agent. Skip no test.
- Stop and report when a step needs a change of the engine, of the contract or of another spec.
