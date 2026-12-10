#!/usr/bin/env bash
# setup_external_repos.sh - place Ara 3D Gen and Agent Video Toolkit beside OpenMontage,
# each in its own folder, checked out at a pinned, verified commit. Never merges, overwrites
# or deletes anything: an existing folder that does not match is reported and left alone.
#
#   bash OpenMontage/scripts/setup_external_repos.sh            # clone/verify only (default)
#   bash OpenMontage/scripts/setup_external_repos.sh --with-deps # + npm ci / uv sync (no assets)
#   bash OpenMontage/scripts/setup_external_repos.sh --check     # verify only, exit 1 on mismatch
#
# It does NOT download MakeHuman assets, Blender, sound libraries or models, and calls no paid
# service. Safe to run on every session start: it always exits 0 except in --check mode.
set -u

MODE="clone"
case "${1:-}" in --with-deps) MODE="deps" ;; --check) MODE="check" ;; esac

# The folder that holds the OpenMontage checkout (where cloud setup scripts start).
if [ -d OpenMontage ]; then BASE="$PWD"
elif [ -d ../OpenMontage ]; then BASE="$(cd .. && pwd)"
else printf '[external-repos] no OpenMontage folder here or one level up; nothing to do\n'
  [ "$MODE" = check ] && exit 1 || exit 0; fi

# name | folder | url | pinned commit (verified 2026-12-10)
PINS="ara-3d-gen|3d-gen|https://github.com/olatunde85/3d-gen|e7e0c390756d71077b762e0156750aaad42e3612
agent-video-toolkit|agent-video-toolkit|https://github.com/digitalsamba/agent-video-toolkit|ced15c00efb8e896ac4bc3be2cec56bb3d2d0e27"

FAIL=0
say() { printf '[external-repos] %s\n' "$*"; }

while IFS='|' read -r NAME DIR URL SHA; do
  [ -z "$NAME" ] && continue
  DEST="$BASE/$DIR"
  if [ -e "$DEST" ]; then
    HEAD="$(git -C "$DEST" rev-parse HEAD 2>/dev/null || echo none)"
    ORIGIN="$(git -C "$DEST" config --get remote.origin.url 2>/dev/null || echo none)"
    if [ "$HEAD" = "$SHA" ] && [ "${ORIGIN,,}" = "${URL,,}" ]; then
      say "$NAME ok: $DEST at ${SHA:0:7}"
    else
      say "WARN $NAME: $DEST exists but is not $URL @ ${SHA:0:7} (found $ORIGIN @ ${HEAD:0:7}); left untouched"
      FAIL=1
    fi
  elif [ "$MODE" = "check" ]; then
    say "MISSING $NAME: $DEST"; FAIL=1
  else
    say "cloning $NAME @ ${SHA:0:7} into $DEST"
    if mkdir -p "$DEST" && git -C "$DEST" init -q \
       && git -C "$DEST" remote add origin "$URL" \
       && GIT_LFS_SKIP_SMUDGE=1 git -C "$DEST" fetch -q --depth 1 origin "$SHA" \
       && git -C "$DEST" -c advice.detachedHead=false checkout -q FETCH_HEAD \
       && [ "$(git -C "$DEST" rev-parse HEAD)" = "$SHA" ]; then
      git -C "$DEST" remote set-url --push origin "DISABLED-read-only-pinned-copy"
      say "$NAME ok: cloned, pushes disabled"
    else
      say "WARN $NAME: clone failed; removing the partial folder it created"
      rm -rf -- "$DEST"; FAIL=1
    fi
  fi

  # Optional dependency install. No asset downloads, no extras, no lifecycle scripts.
  if [ "$MODE" = "deps" ] && [ -d "$DEST/.git" ]; then
    if [ "$DIR" = "3d-gen" ]; then
      (cd "$DEST" && npm ci --ignore-scripts --no-audit --no-fund >/dev/null 2>&1) \
        && say "$NAME deps ok (npm ci)" || { say "WARN $NAME: npm ci failed"; FAIL=1; }
    else
      (cd "$DEST" && uv sync --frozen >/dev/null 2>&1) \
        && say "$NAME deps ok (uv sync, core only)" || { say "WARN $NAME: uv sync failed"; FAIL=1; }
    fi
  fi
done <<< "$PINS"

[ "$FAIL" = 0 ] && say "all external repos ready" || say "finished with warnings (see above)"
if [ "$MODE" = "check" ]; then exit "$FAIL"; fi
exit 0
