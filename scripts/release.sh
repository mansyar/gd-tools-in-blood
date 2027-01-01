#!/usr/bin/env bash
# Build and package a portable Linux --release gdtools distribution.
# Usage: bash scripts/release.sh linux
set -euo pipefail

BLOOD_VERSION="0.0.23"
GDTOOLS_VERSION="0.1.0"  # matches blood/packages/gdtools/package.blood
SMOKE_EXPECTED="gdtools-dev-smoke-ok"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BLOOD_DIR="$ROOT_DIR/blood"
RELEASE_DIR="$ROOT_DIR/.release/linux"
DIST_NAME="gdtools-${GDTOOLS_VERSION}-linux-$(uname -m)"
DIST_DIR="$RELEASE_DIR/$DIST_NAME"
ARCHIVE_PATH="$RELEASE_DIR/${DIST_NAME}.tar.gz"

log() { printf '[release] %s\n' "$*"; }
die() { printf '[release] ERROR: %s\n' "$*" >&2; exit 1; }

TMP_DIR=""
cleanup() {
  if [ -n "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}

check_toolchain() {
  local version
  version="$(blood --version)"
  log "blood --version: $version"
  printf '%s\n' "$version" | grep -Fq "$BLOOD_VERSION" \
    || die "expected pinned Blood $BLOOD_VERSION"
  (cd "$BLOOD_DIR" && blood pkg fetch)
}

check_smoke() {
  local binary="$1"
  local smoke_file lines output
  smoke_file="$TMP_DIR/smoke.out"
  "$binary" --smoke > "$smoke_file"
  output="$(cat "$smoke_file")"
  lines="$(wc -l < "$smoke_file")"
  [ "$output" = "$SMOKE_EXPECTED" ] \
    || die "unexpected --smoke output: '$output'"
  [ "$lines" -eq 1 ] \
    || die "expected single-line --smoke output, got $lines lines"
  log "--smoke: $output"
}

check_cli() {
  local binary="$1"
  local fixture doctor_out

  check_smoke "$binary"

  "$binary" --help > /dev/null
  if "$binary" --help | grep -Fq -- '--smoke'; then
    die "hidden --smoke leaked into --help"
  fi
  log "--help: ok (hidden --smoke absent)"

  "$binary" --version > /dev/null
  "$binary" version > /dev/null
  log "version / --version: ok"

  # Doctor's exit code reflects project/Godot readiness, so exercise it in a
  # minimal healthy project fixture with a stub Godot binary (no engine needed).
  fixture="$TMP_DIR/doctor-fixture"
  rm -rf "$fixture"
  mkdir -p "$fixture"
  cat > "$fixture/project.godot" <<'EOF'
config_version=5

[application]

config/name="ReleaseDoctorFixture"
EOF
  cat > "$fixture/fake_godot" <<'EOF'
#!/bin/sh
if [ "$1" = "--version" ]; then
  printf '4.8.0\n'
fi
exit 0
EOF
  chmod 755 "$fixture/fake_godot"
  (cd "$fixture" && GODOT_BIN="$fixture/fake_godot" "$binary" init > /dev/null 2>&1)
  doctor_out="$(cd "$fixture" && GODOT_BIN="$fixture/fake_godot" "$binary" doctor 2>&1)"
  printf '%s\n' "$doctor_out" | grep -Fq "checks passed" \
    || die "doctor did not emit its checks summary"
  log "doctor: $(printf '%s\n' "$doctor_out" | tail -1 | sed 's/^[[:space:]]*//')"
}

package_linux() {
  rm -rf "$RELEASE_DIR"
  mkdir -p "$DIST_DIR"

  (cd "$BLOOD_DIR" && blood build gdtools.main --release -o "$DIST_DIR/gdtools")
  chmod 755 "$DIST_DIR/gdtools"
  cp "$ROOT_DIR/LICENSE" "$ROOT_DIR/THIRD-PARTY-NOTICES.md" "$ROOT_DIR/README.md" "$DIST_DIR/"

  check_cli "$DIST_DIR/gdtools"

  # Checksums inside the distribution layout cover the bundled files; the
  # release-root SHA256SUMS additionally covers the archive and all dist files.
  (cd "$DIST_DIR" && sha256sum gdtools LICENSE THIRD-PARTY-NOTICES.md README.md > SHA256SUMS)
  tar --sort=name --owner=0 --group=0 --numeric-owner --mtime='UTC 1970-01-01' \
    -cf - -C "$RELEASE_DIR" "$DIST_NAME" | gzip -n > "$ARCHIVE_PATH"
  (
    cd "$RELEASE_DIR"
    sha256sum \
      "${DIST_NAME}.tar.gz" \
      "$DIST_NAME/gdtools" \
      "$DIST_NAME/LICENSE" \
      "$DIST_NAME/THIRD-PARTY-NOTICES.md" \
      "$DIST_NAME/README.md" \
      "$DIST_NAME/SHA256SUMS" > SHA256SUMS
    sha256sum -c SHA256SUMS
  )
  log "distribution: $DIST_DIR"
  log "archive: $ARCHIVE_PATH"
  log "checksums: $RELEASE_DIR/SHA256SUMS"
}

main() {
  if [ "$#" -ne 1 ]; then
    die "usage: bash scripts/release.sh <linux>"
  fi
  TMP_DIR="$(mktemp -d)"
  trap cleanup EXIT
  local platform="$1"
  case "$platform" in
    linux)
      check_toolchain
      package_linux
      ;;
    windows)
      die "Windows releases use scripts/release.ps1 -Platform windows (native Windows only)"
      ;;
    *)
      die "unsupported platform: $platform (expected: linux)"
      ;;
  esac
}

main "$@"
