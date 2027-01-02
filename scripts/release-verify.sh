#!/usr/bin/env bash
# Verify a Linux --release gdtools distribution produced by scripts/release.sh.
# Usage: bash scripts/release-verify.sh linux
set -euo pipefail

GDTOOLS_VERSION="0.1.0"  # matches blood/packages/gdtools/package.blood
SMOKE_EXPECTED="gdtools-dev-smoke-ok"

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
RELEASE_DIR="$ROOT_DIR/.release/linux"
DIST_NAME="gdtools-${GDTOOLS_VERSION}-linux-$(uname -m)"
ARCHIVE_PATH="$RELEASE_DIR/${DIST_NAME}.tar.gz"

log() { printf '[release-verify] %s\n' "$*"; }
die() { printf '[release-verify] ERROR: %s\n' "$*" >&2; exit 1; }

TMP_DIR=""
cleanup() {
  if [ -n "$TMP_DIR" ]; then
    rm -rf "$TMP_DIR"
  fi
}

check_extracted_cli() {
  local binary="$1"
  local smoke_file lines output fixture doctor_out

  smoke_file="$TMP_DIR/smoke.out"
  "$binary" --smoke > "$smoke_file"
  output="$(cat "$smoke_file")"
  lines="$(wc -l < "$smoke_file")"
  [ "$output" = "$SMOKE_EXPECTED" ] \
    || die "extracted binary --smoke mismatch: '$output'"
  [ "$lines" -eq 1 ] \
    || die "expected single-line --smoke output, got $lines lines"
  log "extracted --smoke: $output"

  "$binary" --help > /dev/null
  if "$binary" --help | grep -Fq -- '--smoke'; then
    die "hidden --smoke leaked into extracted binary --help"
  fi
  "$binary" --version > /dev/null
  "$binary" version > /dev/null
  log "extracted --help / version: ok"

  fixture="$TMP_DIR/doctor-fixture"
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
  log "extracted doctor: $(printf '%s\n' "$doctor_out" | tail -1 | sed 's/^[[:space:]]*//')"
}

verify_linux() {
  [ -f "$ARCHIVE_PATH" ] || die "missing archive: $ARCHIVE_PATH"
  [ -f "$RELEASE_DIR/SHA256SUMS" ] || die "missing checksums: $RELEASE_DIR/SHA256SUMS"

  log "verifying release-root SHA256SUMS (archive and distribution files)"
  (cd "$RELEASE_DIR" && sha256sum -c SHA256SUMS)

  local extracted
  extracted="$TMP_DIR/$DIST_NAME"
  log "extracting $ARCHIVE_PATH into $TMP_DIR"
  tar -xzf "$ARCHIVE_PATH" -C "$TMP_DIR"

  local file
  for file in gdtools LICENSE THIRD-PARTY-NOTICES.md README.md SHA256SUMS; do
    [ -f "$extracted/$file" ] || die "archive missing $file"
  done

  log "verifying extracted SHA256SUMS"
  (cd "$extracted" && sha256sum -c SHA256SUMS)

  check_extracted_cli "$extracted/gdtools"
  log "linux release verification passed"
}

main() {
  if [ "$#" -ne 1 ]; then
    die "usage: bash scripts/release-verify.sh <linux>"
  fi
  TMP_DIR="$(mktemp -d)"
  trap cleanup EXIT
  case "$1" in
    linux)
      verify_linux
      ;;
    windows)
      die "Windows releases are verified natively via scripts/release.ps1 -Platform windows"
      ;;
    *)
      die "unsupported platform: $1 (expected: linux)"
      ;;
  esac
}

main "$@"
