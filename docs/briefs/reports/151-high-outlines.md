# Report 151: false high blocks in Bârlad, Baia Mare and Brăila

## Summary

- 156 candidates, all judged by eye on a sheet (orthophoto with the outline, and the scene).
- 121 outlines got the height of the buildings round them (c). One sports court is removed (b). 17 are kept as real (a). 17 are kept as not sure (d).
- No town has more than a third of (d). All heights are estimates.
- `heights.json` did not reach a fill outline. It does now: a key that is an EUBUCCO id (contract v2.66, test `pipeline/tests/test_fill_heights.py`).
- One result differs from the brief: the removal in Baia Mare changes things outside the list (see "Faults").

| Town | Candidates (rule + open ground) | (a) keep | (b) removed | (c) lowered | (d) not sure |
|---|---:|---:|---:|---:|---:|
| Bârlad | 61 + 6 = 67 | 11 | 0 | 52 | 4 |
| Baia Mare | 53 + 1 = 54 | 4 | 1 | 44 | 5 |
| Brăila | 34 + 1 = 35 | 2 | 0 | 25 | 8 |

## How

- **Rule list:** the rule of report 148 (flat fill, 400 m2 or more, 10 m or more, 5 m or more over the median within 50 m, rectangle share 0.7 or less). It gives 61, 53 and 34, as in report 148. In Bârlad, 5 of the 61 show a pitched roof in the release; they stay in the list.
- **Open ground:** flat fill outlines of 8 m or more with 30 % or more of their area on an OSM square, park, water or road.
- **(c) height:** the median of the buildings whose centre is within 50 m of the outline, at most 7 m. A candidate judged (b), (c) or (d) does not count in the median. The new heights are 5.8 to 7.0 m; most are 7.0 m.
- Outlines are not split. A lowered outline is still one large low block.
- A low commercial or shed roof under one outline is (c), although it is not a house.

## Comparison of the releases

The builds at this branch are compared in two ways (`tools/compare.py`: records and geometry of each building, the other meshes, the tree instances, landmarks, views, home camera).

**Against a build of the same code without the lists** (this isolates the change of this brief):

| Town | Records and geometry changed | Outside the list | Tree instances | Other meshes, landmarks, views |
|---|---:|---:|---|---|
| Bârlad | 52 | 0 | one tile has one tree more | the same |
| Baia Mare, without the removal | 44 | 0 | 4 tiles differ | the same |
| Baia Mare, with the removal | 45 + 1 removed | 815 | 25 of the tree sets differ | the same |
| Brăila | 25 (26 records of 25 ids) | 0 | the same | the same |

**Against the current release (brief 143):** Brăila differs only in the listed buildings. Bârlad has also 418 roof colour or roof source differences outside the list, and Baia Mare about as many or more. These come from engine changes on `main` after the releases were built, not from this brief. I did not find which commit causes them.

## Faults and limits

- **The removed court moves the aerial stage.** With one outline less, the fit of the orthophoto shift in Baia Mare gives +1.00 m east instead of +1.25 m. Roof colours, one roof shape (`way/475585300`, flat to pitched) and trees then change over the town. The same happens with each `eubucco_fill_skip` entry. I kept the removal, because the brief asks for it. To keep the rest of the town as it was, either delete the line `85d9a2786945441b-1` in `towns/baia-mare/town.yaml`, or apply the removal after the aerial stage (a small engine change, not made).
- The orthophoto is nadir and about 0.5 m per pixel. It does not show storeys. (a), (c) and (d) are judgements from roof shapes and shadows, by one reader (Claude Sonnet), with no second review.
- In old centres (Baia Mare, Brăila) many real houses have two storeys and attics. A 7 m cap can be low for some of them.
- The viewer shows these heights as "Estimată din fotografii" with the source "Fotografii și ortofoto, citite de noi". The number is a neighbour median; the photo only shows that the old height is wrong.
- Candidates outside the two rules (for example under 400 m2) were not looked at.
- The owner's pictures of Bârlad were not used.

## Checks

- `pytest`: 1260 passed, 31 skipped.
- `tsc`: no error. Vitest: 26 files, 288 tests passed.
- e2e: Bârlad, Baia Mare and Brăila, ALL PASSED, one at a time.
- Two builds of each town give the same bytes, except the field `built` of `manifest.json`.
- Requests and bytes downloaded: none. Sources and licences do not change.

## Files

- Releases: `work/brief-151/release/{barlad,baia-mare,braila}`, built at commit `243d304`.
- Sheets: `work/brief-151/pics/sheet-<town>-<n>.png`. Before and after: `work/brief-151/pics/before-after-<town>.png` (home view and two close views).
- Lists: `work/brief-151/judged-<town>.json`. Tools: `work/brief-151/tools/`.
- Time (2026-12-26): candidates and baselines 21:33 to 21:55, judging 21:52 to 22:00, final builds 21:55 to 22:18, checks from 22:07 to 23:04.

## Entries

`n` is the number on the sheet. Verdicts: a keep, b remove, c lower, d not sure (kept).

### Bârlad

| # | EUBUCCO id | m2 | height, m | verdict | reason |
|---:|---|---:|---|---|---|
| 1 | `af64699616014275-0` | 2179 | 18.9 -> 7.0 | c | Low shop and shed roofs with a painted forecourt; no tall body. |
| 2 | `44776346b5ae4489-0` | 1258 | 17.3 -> 6.6 | c | Several low sheds and house roofs round a yard. |
| 3 | `73ebb15a3fa44608-0` | 1102 | 17.2 -> 7.0 | c | Low grey workshop roofs beside the river. |
| 4 | `f0fef002833b480a-2` | 1033 | 16.3 -> 7.0 | c | Separate small houses and yards. |
| 5 | `a52b454d2bc446de-0` | 993 | 16.7 -> 6.5 | c | Separate house roofs, red and grey. |
| 6 | `41c6ca55c2c44a7a-2` | 976 | 16.3 -> 6.7 | c | Small houses, a shed and yards. |
| 7 | `158c322ca3eb40dc-0` | 970 | 16.2 | a | One coherent institutional building with two end wings. |
| 8 | `57a6ae7e44a84f23-0` | 948 | 16.6 -> 7.0 | c | Small house roofs of different colours. |
| 9 | `715bc0c667684a15-0` | 876 | 16.3 -> 6.8 | c | Two rows of small houses with yards between them. |
| 10 | `31fc6e7d47ca4b87-0` | 813 | 17.6 -> 7.0 | c | Low house roofs along a plot. |
| 11 | `3380f83b2e5040e2-0` | 774 | 15.2 | a | A long apartment block with a long shadow. |
| 12 | `712245dcc4f84a54-0` | 758 | 15.3 -> 7.0 | c | Low roofs round a yard. |
| 13 | `067f9b982227443a-0` | 754 | 15.0 -> 7.0 | c | Separate houses and gardens. |
| 14 | `91ca2cd7ea9648f2-0` | 749 | 16.9 -> 7.0 | c | Small roofs and a yard full of clutter. |
| 15 | `d60c0de18b6744da-0` | 742 | 17.3 | a | One L-shaped school or institution beside its yard. |
| 16 | `51f365e39a5f48a9-0` | 708 | 15.6 -> 7.0 | c | Several house roofs. |
| 17 | `1a62d59567b24c98-0` | 691 | 14.9 -> 7.0 | c | Small houses and a blue shed. |
| 18 | `82975c296da94209-0` | 675 | 16.1 -> 6.9 | c | A narrow row of low houses. |
| 19 | `6ff22074bceb4f2d-0` | 673 | 15.4 -> 7.0 | c | A row of low sheds and houses along a plot. |
| 20 | `4dcd5ceb39984c18-0` | 661 | 15.0 -> 7.0 | c | Several small roofs beside a car park. |
| 21 | `f0ef62a01d944700-0` | 636 | 17.6 | d | A white-roofed new body joined to an old house; its storeys cannot be read. |
| 22 | `74cc9069f38f4a9c-0` | 627 | 13.6 | a | One U-shaped building with a single red roof. |
| 23 | `2e22b55daf68453b-0` | 622 | 13.5 -> 6.6 | c | Two rows of low houses with a passage between them. |
| 24 | `13acf82d867944fa-0` | 613 | 15.1 -> 6.8 | c | One long low house with annexes. |
| 25 | `d82f53ac9d844e75-0` | 608 | 14.1 -> 7.0 | c | Small grey house roofs. |
| 26 | `8fb6b704e1d442c2-2` | 604 | 14.4 -> 6.6 | c | A narrow strip over several house roofs. |
| 27 | `13f3eb06f94147d1-1` | 603 | 16.8 -> 7.0 | c | Low sheds in the shadow of a real block. |
| 28 | `755134ffe008434a-0` | 590 | 13.9 -> 7.0 | c | A red-roofed house with annexes and yards. |
| 29 | `754dff4a84fd4734-0` | 570 | 13.3 -> 6.8 | c | Separate house roofs. |
| 30 | `8cece5c6296a4172-0` | 567 | 13.6 -> 7.0 | c | A house with several small annexes. |
| 31 | `f07554670b3641f9-0` | 564 | 13.9 | d | A large villa with an annex; it may have three storeys. |
| 32 | `e0174b93c1894b01-0` | 563 | 14.8 -> 7.0 | c | Small house roofs. |
| 33 | `af7e961455eb4ad5-0` | 558 | 14.9 -> 6.6 | c | A narrow shape over several houses. |
| 34 | `225517f9c61648ec-0` | 555 | 12.7 -> 6.8 | c | Three small houses round a yard. |
| 35 | `30e5cdd61f864b7b-0` | 525 | 15.1 -> 7.0 | c | A group of low grey house roofs. |
| 36 | `f00f27ae39504034-0` | 524 | 13.7 -> 7.0 | c | Low roofs and a garden strip. |
| 37 | `80df2eaadeb24cec-0` | 513 | 13.8 -> 7.0 | c | Separate house roofs. |
| 38 | `7ef8d57ee3454dac-0` | 506 | 13.4 | d | A large white roof of unknown use with house parts. |
| 39 | `105f5e0caf4f4840-0` | 500 | 13.4 -> 6.2 | c | Two houses joined by a garden path. |
| 40 | `a08167ffa29048b5-0` | 495 | 13.4 -> 7.0 | c | Small house roofs. |
| 41 | `bf61b119faa945b3-0` | 495 | 13.3 -> 7.0 | c | A narrow row of sheds and houses. |
| 42 | `400cc385480246f3-0` | 490 | 12.9 -> 6.8 | c | Sheds with blue sheeting and small roofs. |
| 43 | `62e3da2d23ba47a8-2` | 486 | 12.4 -> 6.7 | c | Separate narrow house rows. |
| 44 | `b0bef50671644703-0` | 486 | 13.0 -> 7.0 | c | Small house roofs round a yard. |
| 45 | `ee357d0c455242ab-0` | 479 | 13.6 | d | One large house with a hipped roof; it may have three storeys. |
| 46 | `55bfdac633e74c4e-0` | 477 | 13.1 -> 7.0 | c | Several small grey roofs. |
| 47 | `295512f95a9b4a59-0` | 475 | 12.6 -> 7.0 | c | An unfinished shell and small house roofs. |
| 48 | `53271a5e0bfa447a-0` | 473 | 13.5 -> 7.0 | c | Small houses at a street corner. |
| 49 | `96be8cc4361d4930-0` | 471 | 13.0 -> 7.0 | c | A long low row of garages. |
| 50 | `032b72ff76404406-0` | 470 | 13.4 -> 7.0 | c | A row of low houses. |
| 51 | `c31a76e8a2854fee-0` | 463 | 13.3 -> 7.0 | c | A house with low annexes. |
| 52 | `ae9430e145ac443e-0` | 449 | 15.1 | a | One coherent building with dormer windows on the street. |
| 53 | `7bfd6298be244a53-0` | 445 | 13.0 -> 7.0 | c | Low houses along a plot. |
| 54 | `e6a2cb1c3c89477a-1` | 444 | 13.6 -> 7.0 | c | Small roofs round one house. |
| 55 | `a80bff1e717f4608-0` | 441 | 12.9 -> 6.5 | c | Two houses in gardens. |
| 56 | `6567a28bf9de4d94-0` | 436 | 13.4 -> 7.0 | c | Low sheds along a plot. |
| 57 | `cae447602503477a-0` | 430 | 12.8 -> 6.9 | c | Small house roofs. |
| 58 | `480cfe011145470e-0` | 429 | 12.0 -> 6.8 | c | Low roofs along a street corner. |
| 59 | `0137c017db884fdd-2` | 426 | 11.9 -> 6.5 | c | Small house roofs. |
| 60 | `81f88f43cb554ad1-0` | 419 | 13.6 -> 6.8 | c | Two narrow houses in a garden. |
| 61 | `f0fef002833b480a-1` | 414 | 12.4 -> 7.0 | c | A low red-roofed house with annexes. |
| 62 | `24b3c49bce1e4b0d-0` | 222 | 9.2 | a | A real house; its height is near the neighbours'. |
| 63 | `dbaa9202f8d3457b-0` | 196 | 8.3 | a | A real house with a blue roof; its height is near the neighbours'. |
| 64 | `71a059065048424f-0` | 194 | 8.0 | a | A real chapel in the cemetery. |
| 65 | `f230252ea5b44123-0` | 175 | 8.1 | a | A real house at the street; its height is near the neighbours'. |
| 66 | `00a7b977a3c845db-0` | 154 | 8.6 | a | A real house at the street; its height is near the neighbours'. |
| 67 | `421a4db86f144f05-0` | 101 | 9.3 | a | A real small building at the street; its height is near the neighbours'. |

### Baia Mare

| # | EUBUCCO id | m2 | height, m | verdict | reason |
|---:|---|---:|---|---|---|
| 1 | `5d9eacfbefd64129-1` | 6458 | 20.5 -> 7.0 | c | A whole block of separate house roofs round a car park. |
| 2 | `e02e4d9ac8764f90-1` | 1754 | 19.1 | a | One large grey-roofed institutional building with wings (also named real in report 148). |
| 3 | `ab3cd97aa2704967-2` | 1741 | 17.4 -> 7.0 | c | Low sheds and house roofs among trees. |
| 4 | `06eafab493474599-0` | 1584 | 19.2 -> 7.0 | c | Several old-town houses with different roofs. |
| 5 | `669559cd801d498e-0` | 1529 | 19.2 -> 7.0 | c | Several long house roofs round a yard. |
| 6 | `799b9c5c175b4905-0` | 1523 | 17.7 | a | One large building with a single red-brown roof and wings. |
| 7 | `b7efc3d3fa8f4089-0` | 1290 | 19.1 -> 7.0 | c | Different roofs round yards: several houses. |
| 8 | `7de03d18259d4554-1` | 1283 | 17.8 -> 6.8 | c | Separate houses and sheds. |
| 9 | `b6c9ab26e9454755-0` | 1226 | 17.6 -> 7.0 | c | A narrow chain of old-town roofs. |
| 10 | `045d130849034f74-0` | 980 | 16.5 -> 7.0 | c | Dark, brown and red roofs of different buildings. |
| 11 | `bcfcde6a3be2462b-0` | 937 | 16.8 -> 7.0 | c | A narrow strip over several houses. |
| 12 | `9f479e080f8147b0-0` | 909 | 18.5 | a | One U-shaped building with a row of dormers round a yard. |
| 13 | `50efd9728b5c4702-0` | 902 | 16.0 | a | One L-shaped flat-roofed building with a clear shadow. |
| 14 | `6ccc6368f1d046f0-0` | 858 | 18.0 -> 7.0 | c | Dark and red roofs of separate buildings. |
| 15 | `cfa91a821cba4c5c-2` | 843 | 18.2 -> 7.0 | c | Narrow old-town house wings. |
| 16 | `72a15fc33b5844e4-0` | 842 | 16.9 -> 7.0 | c | Red, grey and orange house roofs. |
| 17 | `1e1e74f7e19b4e47-2` | 797 | 15.9 -> 7.0 | c | Two narrow rows of old-town houses. |
| 18 | `fcaf67d181704c35-0` | 774 | 16.4 | d | One house with several hipped roofs; its storeys cannot be read. |
| 19 | `4c53b9d8d0464c5d-0` | 759 | 17.7 -> 7.0 | c | Several house roofs of different heights. |
| 20 | `b7cafb04666a4fc1-0` | 749 | 15.9 -> 7.0 | c | Two separate houses with a gap between them. |
| 21 | `ba7d135e96a646c1-0` | 723 | 16.1 -> 7.0 | c | Separate houses with orange and brown roofs. |
| 22 | `a27f1e1804124086-0` | 709 | 17.1 -> 7.0 | c | Small houses along a plot. |
| 23 | `077dd04616a34349-0` | 699 | 16.7 -> 6.8 | c | Small roofs behind a car park. |
| 24 | `9147e260c6be44a1-0` | 694 | 15.8 -> 7.0 | c | Small houses with different roofs. |
| 25 | `bea9163d55884a6f-0` | 658 | 16.5 -> 7.0 | c | Small house roofs. |
| 26 | `98c1ab1c108741ac-0` | 649 | 17.4 -> 6.8 | c | A long row of low shops with patched roofs. |
| 27 | `289c58ae84b14901-0` | 648 | 16.5 -> 7.0 | c | Several house roofs round narrow yards. |
| 28 | `bbed600258d34404-0` | 620 | 14.4 -> 7.0 | c | Two or three houses with separate roofs. |
| 29 | `5d9eacfbefd64129-2` | 609 | 17.6 | d | One red-roofed L-shaped building; its storeys cannot be read. |
| 30 | `763ffe139ead47f6-0` | 589 | 15.3 -> 7.0 | c | Small dark roofs round a yard. |
| 31 | `cfadf77b76d54faf-0` | 588 | 15.3 -> 6.5 | c | Two separate roofs, one dark and one brown. |
| 32 | `6a8d495b5990455c-0` | 571 | 13.7 -> 7.0 | c | House rows round a yard. |
| 33 | `d509ccb83c20415a-0` | 571 | 14.6 -> 7.0 | c | Separate houses and a narrow passage. |
| 34 | `dba0359dc03743b9-0` | 563 | 15.1 -> 6.8 | c | Two or three small houses. |
| 35 | `35dc72b1c98e4622-1` | 552 | 15.9 -> 6.2 | c | A row of small houses on the street. |
| 36 | `e511cf4ec0fe4139-0` | 550 | 13.9 | d | One large house with hipped roofs; it may have three storeys. |
| 37 | `5a3b14bf26a04002-0` | 547 | 14.0 | d | One large red-roofed villa with annexes; its storeys cannot be read. |
| 38 | `a3f190948ccb45c7-1` | 547 | 13.0 -> 6.8 | c | A row of separate house roofs. |
| 39 | `38df7e27c8294375-1` | 543 | 14.9 -> 7.0 | c | Two houses at the street with a long annex. |
| 40 | `c300e6c25f6a40ae-0` | 537 | 14.9 -> 7.0 | c | A narrow chain of small roofs. |
| 41 | `c66a4195a8964a68-0` | 537 | 13.1 -> 7.0 | c | Small grey house roofs. |
| 42 | `98dbc23f96cb4809-0` | 503 | 13.5 -> 7.0 | c | Low house and shed roofs. |
| 43 | `b72d7fca48b74421-0` | 498 | 14.8 -> 7.0 | c | Several old-town roofs. |
| 44 | `7d0c978d42394a23-1` | 474 | 13.4 -> 6.5 | c | Long sheds and small roofs round a yard. |
| 45 | `cc377549ec014b50-0` | 474 | 12.7 -> 7.0 | c | Two low parallel red roofs. |
| 46 | `3278326edf874267-0` | 470 | 13.3 | d | One building with a complex roof; its storeys cannot be read. |
| 47 | `45846bdde71040a5-0` | 465 | 14.8 -> 7.0 | c | A long low wing beside a car park. |
| 48 | `a8fb114d3deb4954-0` | 459 | 14.8 -> 6.6 | c | A low house with a long annex. |
| 49 | `ea1e775f5c3c4d83-0` | 431 | 12.9 -> 5.8 | c | Small roofs and a yard. |
| 50 | `09e03a1e1325484b-0` | 424 | 13.0 -> 7.0 | c | A low house with a long shed. |
| 51 | `cb5188f8ae7a4243-0` | 424 | 12.6 -> 7.0 | c | Small roofs among gardens. |
| 52 | `5248334a3ec24ca6-0` | 420 | 12.4 -> 7.0 | c | A house with annexes in a garden. |
| 53 | `21706d05ee744540-0` | 400 | 12.6 -> 6.3 | c | A row of small house roofs. |
| 54 | `85d9a2786945441b-1` | 382 | 10.2 -> removed | b | A sports court. |

### Brăila

| # | EUBUCCO id | m2 | height, m | verdict | reason |
|---:|---|---:|---|---|---|
| 1 | `c920ae5cdf704aab-1` | 2465 | 15.6 -> 7.0 | c | A block of many different roofs and yards. |
| 2 | `4d2c2e50e4164f01-0` | 2279 | 12.7 -> 6.6 | c | Rows of small houses on several plots. |
| 3 | `3226f5389dbc412f-0` | 1839 | 15.1 | d | White-roofed wings round yards that may be one institution. |
| 4 | `1bd4e88a5b5c4e18-0` | 1796 | 14.9 | a | A real tall block with a long shadow; the outline also takes in its garden. |
| 5 | `0f093b14efde4cd1-0` | 1691 | 14.4 -> 6.9 | c | Many grey roofs of different buildings. |
| 6 | `b23731986ea84444-0` | 1473 | 14.5 -> 7.0 | c | Several houses round yards. |
| 7 | `96d9657fb4fe4dbc-0` | 1420 | 14.3 -> 7.0 | c | Several low grey and brown roofs beside the church. |
| 8 | `220519554d7c496c-0` | 1304 | 14.9 -> 7.0 | c | Small houses along a lane. |
| 9 | `d2bc4650fe434fc2-0` | 1260 | 15.1 -> 6.3 | c | Old low roofs of different buildings. |
| 10 | `4a865671d1dc434c-0` | 1193 | 14.7 | a | One large corner building with several roof wings and dormers. |
| 11 | `260743192dbf4582-3` | 1174 | 11.5 -> 6.0 | c | Separate houses in a star shape. |
| 12 | `44d58a7cfeaa473c-0` | 1136 | 13.5 -> 6.0 | c | A street front of many low roofs. |
| 13 | `08b1b672cb83497e-0` | 1093 | 14.5 | d | A large grey-roofed body with sheds; its storeys cannot be read. |
| 14 | `97319b0bd4714c48-1` | 1076 | 13.7 -> 7.0 | c | Separate small houses. |
| 15 | `5bb2b089826947c3-0` | 1019 | 13.0 -> 7.0 | c | A long chain of different roofs along a street. |
| 16 | `4e5eea69a83f44b0-0` | 923 | 13.0 | d | A flat grey-roofed building with a long arm into trees. |
| 17 | `fab32444c3894cd3-2` | 919 | 13.2 | d | A grey-roofed wing that may belong to the large building beside it. |
| 18 | `d8918bd725644b0f-0` | 854 | 13.6 -> 7.0 | c | Small roofs of different colours. |
| 19 | `823b1b3fad5b40af-2` | 742 | 13.0 -> 7.0 | c | Small houses and yards. |
| 20 | `b083262f91a04021-0` | 724 | 12.2 -> 6.0 | c | Low roofs among gardens. |
| 21 | `42c2a1a03c504d25-0` | 710 | 13.6 | d | One long grey-roofed building; its storeys cannot be read. |
| 22 | `85d81f86b53e4c03-0` | 709 | 12.6 -> 6.0 | c | Red and white roofs of small houses. |
| 23 | `2c6002a640c04a52-0` | 684 | 12.6 -> 6.0 | c | A low row of roofs and trees. |
| 24 | `fbbeb599cce848ad-1` | 669 | 11.7 -> 6.0 | c | Two rows of low houses. |
| 25 | `83b97d2ef4454afc-0` | 620 | 13.0 -> 7.0 | c | Two or three low red-roofed houses. |
| 26 | `5ee89deab6354fc9-0` | 613 | 12.1 -> 6.0 | c | Small houses on a corner plot. |
| 27 | `a7b3191047b74e45-0` | 605 | 13.2 -> 6.0 | c | Long low roofs on narrow plots. |
| 28 | `0fdf85e9119b41b1-1` | 583 | 12.0 | d | One orange-roofed building with annexes; its storeys cannot be read. |
| 29 | `03a0e7b179894ce1-0` | 569 | 12.8 -> 7.0 | c | Several grey roofs of small houses. |
| 30 | `983009aef2de4d14-0` | 537 | 12.8 -> 6.0 | c | A narrow low red-roofed row. |
| 31 | `10f3208b4ab64815-0` | 527 | 13.3 | d | One large red-roofed house; it may have three storeys. |
| 32 | `d8aa917b6f78466a-0` | 500 | 13.0 -> 6.0 | c | Low roofs at a street corner. |
| 33 | `ad0e12c2516a4ef6-0` | 449 | 12.1 -> 6.0 | c | A narrow strip over several house roofs. |
| 34 | `28b3223200b749ee-0` | 442 | 13.2 | d | An old corner building; its storeys cannot be read. |
| 35 | `3732548b4a3f4cfd-0` | 402 | 12.6 -> 7.0 | c | A low shed roof beside a car park. |
