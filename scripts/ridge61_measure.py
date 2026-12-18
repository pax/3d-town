"""Brief 61: ridge60_measure.py on another dump directory (reads and writes <DIR>/<town>_meas.csv).
Usage (in pipeline/): python ../scripts/ridge61_measure.py DIR TOWN..."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
import ridge60_measure as m

if __name__ == "__main__":
    m.OUT = Path(sys.argv[1])
    m.main(sys.argv[2:])
