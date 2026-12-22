#!/usr/bin/env bash
# Build the viewer and upload it, with the town releases, to a static web host (rsync over SSH).
# Dry run by default: it prints what rsync would send. --go uploads.
# The target comes from TOWN3D_DEPLOY_TARGET (user@host:path/), set in the shell or in ~/.3d-town-deploy.env.
# The upload deletes nothing on the host. The host keeps each replaced file in ../3d-town-backup-<date>/ (outside the site folder).
# Run one upload at a time (the DreamHost account has a process limit).
set -euo pipefail

ROOT="$(cd "$(dirname "$0")/.." && pwd)"
ENV_FILE="${TOWN3D_DEPLOY_ENV:-$HOME/.3d-town-deploy.env}"

usage() {
  cat <<'USAGE'
Usage: scripts/deploy.sh [--go] [--towns id,id] [--viewer-only | --towns-only] [--index] [--no-build] [--friends]
  (no flag)       dry run: run the checks, then print what rsync would send, with sizes
  --go            upload
  --towns a,b     send only these towns (default: the towns in towns/index.json, without fixtures)
  --viewer-only   send the viewer and .htaccess, no town
  --towns-only    send the towns, not the viewer
  --index         with --towns: also send the town menu (towns/index.json)
  --no-build      reuse viewer/dist (the build check is skipped; for tests only)
  --allow-private send a release that lists private files (own tracks). tracks.json itself is never sent.
  --friends       also send the encrypted friends layer (friends/<id>.bin). Without it, friends/ is never sent.
USAGE
}

GO=0 ONLY_TOWNS="" VIEWER=1 TOWNS=1 INDEX_FORCE=0 BUILD=1 ALLOW_PRIVATE=0 FRIENDS=0
while [ $# -gt 0 ]; do
  case "$1" in
    --go) GO=1 ;;
    --towns) shift; ONLY_TOWNS="${1:?--towns needs a list, for example --towns brasov,sibiu}" ;;
    --viewer-only) TOWNS=0 ;;
    --towns-only) VIEWER=0 ;;
    --index) INDEX_FORCE=1 ;;
    --no-build) BUILD=0 ;;
    --allow-private) ALLOW_PRIVATE=1 ;;
    --friends) FRIENDS=1 ;;
    -h|--help) usage; exit 0 ;;
    *) echo "Unknown flag: $1" >&2; usage >&2; exit 2 ;;
  esac
  shift
done
if [ "$VIEWER" = 0 ] && [ "$TOWNS" = 0 ]; then echo "--viewer-only and --towns-only exclude each other." >&2; exit 2; fi

# ---- target ----------------------------------------------------------------
# shellcheck disable=SC1090
[ -f "$ENV_FILE" ] && . "$ENV_FILE"
if [ -z "${TOWN3D_DEPLOY_TARGET:-}" ]; then
  echo "No upload target." >&2
  echo "Create $ENV_FILE (copy scripts/deploy.env.example) and set TOWN3D_DEPLOY_TARGET=user@host:path/ in it." >&2
  exit 1
fi
TARGET="${TOWN3D_DEPLOY_TARGET%/}/"
case "$TARGET" in *:*) ;; *) [ "$GO" = 1 ] && mkdir -p "$TARGET" ;; esac   # a plain path is a local target (tests)
TOWNS_DIR="${TOWN3D_TOWNS_DIR:-$ROOT/viewer/public/towns}"
DIST="$ROOT/viewer/dist"
FRIENDS_DIR="${TOWN3D_FRIENDS_DIR:-$ROOT/viewer/public/friends}"
SITE_URL="${TOWN3D_DEPLOY_URL:-}"
STAMP="$(date +%Y%m%d-%H%M)"

command -v rsync >/dev/null || { echo "rsync is not installed." >&2; exit 1; }
command -v python3 >/dev/null || { echo "python3 is not installed." >&2; exit 1; }
[ -f "$TOWNS_DIR/index.json" ] || { echo "No $TOWNS_DIR/index.json. Is the disk with the releases mounted?" >&2; exit 1; }

# ---- town list -------------------------------------------------------------
# The town menu lists every non-fixture town of index.json that has a release here and is not a draft.
# A draft ("draft": true in index.json) is not approved for the menu: a full deploy skips it and the host's menu omits it.
# It can still be sent by name with --towns; it is then reachable by its address only.
ALL_TOWNS="$(python3 - "$TOWNS_DIR" <<'PY'
import json, os, sys
d = sys.argv[1]
for t in json.load(open(os.path.join(d, "index.json"))):
    i = t["id"]
    if not i.startswith("fixture") and os.path.isfile(os.path.join(d, i, "manifest.json")):
        print(i)
PY
)"
if [ -n "$ONLY_TOWNS" ]; then
  SEL="$(echo "$ONLY_TOWNS" | tr ',' '\n')"
  for t in $SEL; do
    case "$t" in fixture*) echo "Refused: $t is a fixture." >&2; exit 1 ;; esac
    echo "$ALL_TOWNS" | grep -qx "$t" || { echo "Unknown town: $t (not in index.json, or no manifest.json)." >&2; exit 1; }
  done
else
  SEL="$(python3 -c 'import json,sys; d={t["id"] for t in json.load(open(sys.argv[1])) if t.get("draft") is True}; print("\n".join(t for t in sys.argv[2:] if t not in d))' "$TOWNS_DIR/index.json" $ALL_TOWNS)"   # a full deploy skips drafts
fi
[ "$TOWNS" = 1 ] && [ -z "$SEL" ] && { echo "No town to send." >&2; exit 1; }

# ---- checks ----------------------------------------------------------------
fail() { echo "CHECK FAILED: $*" >&2; exit 1; }
echo "== Checks"
if [ "$VIEWER" = 1 ]; then
  if [ "$BUILD" = 1 ]; then
    command -v pnpm >/dev/null || fail "pnpm is not installed."
    echo "pnpm build ..."
    (cd "$ROOT/viewer" && pnpm build >/dev/null) || fail "pnpm build did not pass. Run it in viewer/ to see the errors."
  fi
  [ -f "$DIST/index.html" ] || fail "viewer/dist/index.html is missing."
  [ -z "$(find "$DIST" -name '*.map' -print -quit)" ] || fail "a source map is in viewer/dist."
  grep -q 'id="credit-line"' "$DIST/index.html" || fail "the credit line is not in the built page."
  grep -lq 'OpenStreetMap' "$DIST"/assets/*.js || fail "the attribution text (OpenStreetMap) is not in the built script."
  echo "viewer build: ok (no source map, credit line present)"
fi
if [ "$TOWNS" = 1 ]; then
  # Per town: every file of the manifest exists with the right size and sha256; the manifest names OSM, EUBUCCO (when a height uses it) and a terrain source with licence.
  ALLOW_PRIVATE=$ALLOW_PRIVATE python3 - "$TOWNS_DIR" $SEL <<'PY' || fail "a town release is not consistent (see above)."
import hashlib, json, os, sys
d, towns = sys.argv[1], sys.argv[2:]
bad = 0
tot_raw = tot_gz = 0
for t in towns:
    root = os.path.join(d, t)
    m = json.load(open(os.path.join(root, "manifest.json")))
    # Own tracks are private (trails.md section 12): a release that lists them, or holds tracks.json, is refused without --allow-private.
    if os.environ.get("ALLOW_PRIVATE") != "1" and (m["files"].get("tracks") or m.get("private") or os.path.exists(os.path.join(root, "tracks.json"))):
        print(f"{t:12} REFUSED: the release has private tracks (files.tracks or tracks.json). Use a public release, or --allow-private (tracks.json is never sent)."); bad += 1; continue
    files = list(m["files"].values()) + list((m.get("tiles") or {}).get("list", []))
    files += (((m["files"].get("ortho") or {}).get("tiles") or {}).get("files") or {}).values()     # one ground photo for each tile (contract v2.42)
    errs = []
    raw = gz = 0
    for f in files:
        p = os.path.join(root, f["path"])
        if not os.path.isfile(p):
            errs.append(f"{f['path']}: missing"); continue
        b = open(p, "rb").read()
        if len(b) != f["bytes"]: errs.append(f"{f['path']}: {len(b)} bytes, manifest says {f['bytes']}")
        if hashlib.sha256(b).hexdigest() != f["sha256"]: errs.append(f"{f['path']}: sha256 differs from the manifest")
        raw += len(b); gz += f.get("gzip_bytes", 0)
    listed = {f["path"] for f in files} | {"manifest.json"}
    for dp, _, fs in os.walk(root):
        for n in fs:
            rel = os.path.relpath(os.path.join(dp, n), root)
            if rel not in listed and rel != "thumb.webp" and not n.startswith("."): errs.append(f"{rel}: not in the manifest (it would be sent)")
            if n.endswith(".map"): errs.append(f"{rel}: source map")
    # Licence gate (contract v2.23): a layer with licence "none stated" or containing "permission:" needs `approval` (copied from the pinned meta file of GISint)
    lp = os.path.join(root, "layers.json")
    if os.path.isfile(lp):
        for L in json.load(open(lp, encoding="utf-8")).get("layers", []):
            lic = L.get("licence") or ""
            if (lic == "none stated" or "permission:" in lic) and not L.get("approval"):
                errs.append(f"layers.json: layer {L['id']} has licence '{lic}' and no approval in its meta file")
    # Licence gate (contract v2.34): photos.json holds texts of the catalogue team; it needs `approval`
    pp = os.path.join(root, "photos.json")
    if os.path.isfile(pp) and not json.load(open(pp, encoding="utf-8")).get("approval"):
        errs.append("photos.json: no approval (town.yaml photos.approval)")
    names = " ".join(s.get("name", "") for s in m.get("sources", [])).lower()
    # EUBUCCO is required only when a height of the release comes from it (town.yaml heights.source none: no EUBUCCO)
    uses_eubucco = any(k.startswith("eubucco") for k in m.get("stats", {}).get("by_height_method", {}))
    for need, keys in (("OpenStreetMap", ("openstreetmap",)), ("EUBUCCO", ("eubucco",)), ("terrain source", ("gedtm", "copernicus"))):
        if need == "EUBUCCO" and not uses_eubucco: continue
        if not any(k in names for k in keys): errs.append(f"manifest sources: no {need}")
    for s in m.get("sources", []):
        if not s.get("licence") or not s.get("credit"): errs.append(f"manifest source {s.get('name')}: licence or credit missing")
    print(f"{t:12} {'FAIL' if errs else 'ok  '} files={len(files):3d} raw={raw/1e6:6.1f} MB  gzip(manifest)={gz/1e6:6.1f} MB  built={m['built']}")
    for e in errs: print("   -", e)
    bad += bool(errs); tot_raw += raw; tot_gz += gz
print(f"total        raw={tot_raw/1e6:.1f} MB  gzip={tot_gz/1e6:.1f} MB")
sys.exit(1 if bad else 0)
PY
fi

if [ "$FRIENDS" = 1 ]; then
  # Friends layer (contract v2.44): only encrypted files of the six scenes go out. Any other file in the folder stops the upload.
  [ -d "$FRIENDS_DIR" ] || fail "no friends folder: $FRIENDS_DIR"
  FRIENDS_FILES=()
  while IFS= read -r f; do
    name="$(basename "$f")"
    case "$name" in
      .DS_Store) continue ;;
      brasov-mtb.bin|poiana-brasov.bin|mamaia.bin|piatra-craiului.bin|bucegi.bin|fagaras-mountains.bin) ;;
      *) fail "friends/$name is not an encrypted file of a friends scene." ;;
    esac
    { [ -f "$f" ] && [ ! -L "$f" ] && [ "$(head -c 4 "$f")" = "F3DT" ]; } || fail "friends/$name is not an encrypted file (no F3DT header)."
    FRIENDS_FILES+=("$f")
  done < <(find "$FRIENDS_DIR" -mindepth 1 -maxdepth 1 | sort)
  [ "${#FRIENDS_FILES[@]}" -gt 0 ] || fail "the friends folder is empty."
  echo "friends layer: ok (${#FRIENDS_FILES[@]} encrypted files)"
fi

# ---- staging (generated files and links) ----------------------------------
# rsync --relative keeps the path after "/./". The stage makes the paths come out right on the host.
STAGE="$(mktemp -d)"
LOCK="${TMPDIR:-/tmp}/3d-town-deploy.lock"
HAVE_LOCK=0
cleanup() { rm -rf "$STAGE"; if [ "$HAVE_LOCK" = 1 ]; then rmdir "$LOCK" 2>/dev/null || true; fi; }
trap cleanup EXIT
mkdir -p "$STAGE/gen/towns"
cp "$ROOT/scripts/htaccess.template" "$STAGE/gen/.htaccess"
# Private preview: with TOWN3D_HTPASSWD (absolute path of a password file on the host, outside the site folder) the site asks for a login.
if [ -n "${TOWN3D_HTPASSWD:-}" ]; then
  printf '\nAuthType Basic\nAuthName "Private preview"\nAuthUserFile %s\nRequire valid-user\n' "$TOWN3D_HTPASSWD" >> "$STAGE/gen/.htaccess"
  echo "Private preview: login required (password file on the host: $TOWN3D_HTPASSWD)"
fi
python3 - "$TOWNS_DIR" $ALL_TOWNS > "$STAGE/gen/towns/index.json" <<'PY'
import json, os, sys
d, keep = sys.argv[1], set(sys.argv[2:])
print(json.dumps([t for t in json.load(open(os.path.join(d, "index.json"))) if t["id"] in keep and t.get("draft") is not True], ensure_ascii=False, indent=2))
PY
ln -s "$TOWNS_DIR" "$STAGE/towns"   # the stage path towns/<id> is the real release folder
SEND_INDEX=0
if [ "$TOWNS" = 1 ] && { [ -z "$ONLY_TOWNS" ] || [ "$INDEX_FORCE" = 1 ]; }; then SEND_INDEX=1; fi

if [ "$GO" = 1 ]; then
  mkdir "$LOCK" 2>/dev/null || { echo "Another upload runs (lock $LOCK). Run one upload at a time." >&2; exit 1; }
  HAVE_LOCK=1
fi

# ---- upload ----------------------------------------------------------------
# Each file goes to the same relative path in the site folder. The backup folder ../3d-town-backup-<date>/ is outside the site folder.
# --delay-updates: rsync puts the files of one step in place at the end of the step.
COMMON=(-rlRcz --delay-updates --chmod=D755,F644 --itemize-changes '--out-format=%i %10l %n%L' --info=stats1 -h
        --backup "--backup-dir=../3d-town-backup-$STAMP" --exclude .DS_Store --exclude '*.map' --exclude tracks.json)
if [ "$GO" != 1 ]; then COMMON+=(--dry-run); fi

step() { # step <label> <rsync args...>
  local label="$1"; shift
  echo; echo "== $label"
  rsync "${COMMON[@]}" "$@" "$TARGET"
}

echo; echo "== Plan ($([ "$GO" = 1 ] && echo UPLOAD || echo dry run)) -> ${TARGET}"
if [ "$VIEWER" = 1 ]; then echo "  1. .htaccess, then the viewer files (assets first, index.html last)"; fi
if [ "$TOWNS" = 1 ]; then
  echo "  2. town data files: $(echo $SEL | tr ' ' ',')"
  echo "  3. manifest.json of each town (after the data files of all towns)"
  if [ "$SEND_INDEX" = 1 ]; then echo "  4. towns/index.json (the town menu)"; fi
fi
if [ "$VIEWER" = 1 ]; then echo "  5. index.html"; fi
if [ "$FRIENDS" = 1 ]; then echo "  6. friends/ (encrypted files only)"; fi

if [ "$VIEWER" = 1 ]; then
  step "1 .htaccess" "$STAGE/gen/./.htaccess"
  step "1 viewer assets" --exclude '/towns/' --exclude '/friends/' --exclude '/index.html' "$DIST/./"
fi
if [ "$TOWNS" = 1 ]; then
  data=(); mans=()
  for t in $SEL; do data+=("$STAGE/./towns/$t"); mans+=("$STAGE/./towns/$t/manifest.json"); done
  step "2 town data" --exclude 'manifest.json' "${data[@]}"
  step "3 town manifests" "${mans[@]}"
  if [ "$SEND_INDEX" = 1 ]; then step "4 town menu" "$STAGE/gen/./towns/index.json"; fi
fi
if [ "$VIEWER" = 1 ]; then step "5 index.html" "$DIST/./index.html"; fi
if [ "$FRIENDS" = 1 ]; then
  mkdir -p "$STAGE/gen/friends"
  cp "${FRIENDS_FILES[@]}" "$STAGE/gen/friends/"   # a copy of the checked files: nothing else can go along
  step "6 friends layer" "$STAGE/gen/./friends"
fi

echo
if [ "$GO" = 1 ]; then
  echo "Upload done. Backup of replaced files on the host: ../3d-town-backup-$STAMP/ (next to the site folder)."
  if [ -n "$SITE_URL" ]; then
    echo "Check the headers (see docs/deploy.md):"
    echo "  curl -sI -H 'Accept-Encoding: gzip' ${SITE_URL%/}/towns/index.json"
  fi
else
  echo "Dry run only. Run 'scripts/deploy.sh --go' to upload."
fi
