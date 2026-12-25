# Brief 134: Bucegi up to Valea Prahovei, Râșnov and Moeciu

Owner, 2026-12-24: "I want to extend Bucegi till Valea Prahovei and Rasnov, Moeciu". Starts after brief 131 (one Brașov scene) and the landmark briefs 132 and 133.

## Measured
`bucegi` is a 19 km square around 25.44 E, 45.425 N (361 tiles, 12,893 buildings, 55 % default heights). Inside: Sinaia, Bușteni, Azuga, Moeciu de Jos. Outside, in km from the centre (east, north): Bran (-5.7, 10.0), Predeal (10.7, 8.9), Râșnov (2.0, 18.4).

## Do
1. Choose the box from OSM: about 23 x 31 km (odd multiples of 1 km), Sinaia in the south, Râșnov in the north, Moeciu de Sus in the west, Predeal and the whole valley floor in the east. State what each edge cuts. `piatra-craiului` and `brasov-trasee` overlap it: note where.
2. Budget first: that is about twice the tiles. Measure first view, `buildings.json` and memory against `bucegi` before the full build. Limit 1.3 times. If it is over, propose what to leave out, or a chain of joined scenes as on the coast (contract v2.40 and brief 122).
3. The landmarks of the towns inside come along: Cetatea Râșnov, Bran, Peleș (brief 132). Mechanism: brief 131 / `constanta-port`.
4. Default heights: 55 % is the weak point. Check what EUBUCCO for the Brașov side (RO12) adds; the scene uses RO31 only today.
5. Old links to `bucegi` keep their ground point: the origin moves, so convert `c=` or keep the centre.

Pinned inputs only; stop before a download of more than 200 MB or 100 requests. Limits and checks as in brief 132.
