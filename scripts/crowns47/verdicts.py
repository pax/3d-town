"""Verdicts of the eye judgement (brief 47). One letter per tile, in the order of the sheet (the list in the matching .json file).
T tree, R roof, L lawn or bush, S shadow, U unclear (Q1, Q3).  Q2 and Q4: B tree beside the building, O tree over the roof (real overhang), F false crown on the roof, U unclear."""
V = {
 "q1-oradea": "TTTTTTSUSTTUSTUSTTTS" "SLSSSSLTUTSSUUSSSSSS" "STTSSSSSSSSLUSSSUTSL" "SSSSSSSUTTSSTSSSSSS",
 "q1-brasov": "SSUSTLSRRTSUTSSTLSUT" "SSRSSSTUSUTTSURTSSSS" "SSTURSTLRSLLSTURSTTT" "STSSSTSSSTSSSLSSLLLR",
}
V.update({
 "q2-cluj": "UBBBBFUBUBBFBFFBUBBU" "BBOUBFBOBBUFBBOFFOUO",
 "q2-brasov": "BOFUFUOBBBFBOOBUUOOU" "OBBUBBOOBBBUOUBUBUUB",
 "q2-sibiu": "BBFBBBUFBBUUBBUUFBOU" "FUFBBBFUBUFBU",
})
V["q3-brasov"] = "LLSSUUTSUSSSUSSSSSS"
