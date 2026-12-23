#!/usr/bin/env bash
# Bootstrap the isolated gdtoolkit 4.8.0 compatibility oracle environment.
#
# Network access is required only for this bootstrap (to install the pinned
# Python distributions from compat/requirements.lock). Once bootstrapped,
# `compat/.venv/bin/python -m gdtools_oracle verify` runs fully offline.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
REPO_ROOT="$(cd "${SCRIPT_DIR}/.." && pwd)"
VENV_DIR="${SCRIPT_DIR}/.venv"
LOCK_FILE="${SCRIPT_DIR}/requirements.lock"
GD_TOOLS_SRC="${REPO_ROOT}/gd-tools/src"
ORACLE_SRC="${SCRIPT_DIR}/src"

fail() {
    printf 'bootstrap: error: %s\n' "$1" >&2
    exit 1
}

# 1. Require the locally installed python3.11 interpreter. System python3
#    remains the host default (3.10) and is never modified.
if ! command -v python3.11 >/dev/null 2>&1; then
    fail "python3.11 not found on PATH; install Python 3.11 alongside the system Python 3.10"
fi

PYTHON_VERSION="$(python3.11 -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
if [[ "${PYTHON_VERSION}" != 3.11.* ]]; then
    fail "python3.11 reported unsupported version ${PYTHON_VERSION}; expected Python 3.11.x"
fi

# 2. Create (or validate) the gitignored isolated virtual environment.
if [[ -d "${VENV_DIR}" ]]; then
    if [[ ! -x "${VENV_DIR}/bin/python" ]]; then
        fail "${VENV_DIR} exists but has no bin/python; remove it and re-run bootstrap"
    fi
    VENV_VERSION="$("${VENV_DIR}/bin/python" -c 'import sys; print("%d.%d.%d" % sys.version_info[:3])')"
    if [[ "${VENV_VERSION}" != 3.11.* ]]; then
        fail "${VENV_DIR} uses Python ${VENV_VERSION}; expected Python 3.11.x (remove ${VENV_DIR} and re-run)"
    fi
else
    printf 'bootstrap: creating %s with Python %s\n' "${VENV_DIR}" "${PYTHON_VERSION}"
    python3.11 -m venv "${VENV_DIR}"
fi

VENV_PY="${VENV_DIR}/bin/python"

if ! "${VENV_PY}" -m pip --version >/dev/null 2>&1; then
    printf 'bootstrap: installing pip into %s via ensurepip\n' "${VENV_DIR}"
    "${VENV_PY}" -m ensurepip --upgrade
fi

# 3. Install hash-pinned gdtoolkit 4.8.0 and its oracle dependencies.
if [[ ! -f "${LOCK_FILE}" ]]; then
    fail "missing ${LOCK_FILE}; cannot install pinned oracle dependencies"
fi

printf 'bootstrap: installing hash-pinned dependencies from %s\n' "${LOCK_FILE}"
"${VENV_PY}" -m pip install \
    --disable-pip-version-check \
    --no-input \
    --require-hashes \
    -r "${LOCK_FILE}"

# 4. Expose the read-only gd-tools snapshot and this harness package via
#    explicit .pth path entries. This avoids editable installs writing into
#    the read-only snapshot and avoids copying harness source into the venv.
SITE_PACKAGES="$("${VENV_PY}" -c 'import sysconfig; print(sysconfig.get_paths()["purelib"])')"
if [[ ! -d "${SITE_PACKAGES}" ]]; then
    fail "cannot locate venv site-packages directory"
fi

printf '%s\n' "${ORACLE_SRC}" > "${SITE_PACKAGES}/gdtools-oracle.pth"
printf '%s\n' "${GD_TOOLS_SRC}" > "${SITE_PACKAGES}/gd-tools-snapshot.pth"

# 5. Verify imports, exact package pins, and Python version. The checks exit
#    nonzero with structured JSON on any mismatch.
printf 'bootstrap: verifying pinned environment\n'
"${VENV_PY}" -m gdtools_oracle env --check

printf 'bootstrap: oracle environment ready at %s\n' "${VENV_DIR}"
