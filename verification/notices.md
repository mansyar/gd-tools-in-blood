# Notices Audit — Bundled Assets and Licence Mapping

- Track: `20270101-first-release-parity-sweep-and-packaging`
- Phase: 2 (Covers FR-3, AC-3, NFR-3)
- Date: 2027-01-01
- Scope: every component, embedded asset, template, and notice text associated
  with the shipped `gdtools` native binary and its release distribution
  (`LICENSE`, `THIRD-PARTY-NOTICES.md`, `README.md`, binary).

## Notice files

| Notice file | Role | Verbatim provenance |
| --- | --- | --- |
| `LICENSE` | Root MIT License, `Copyright (c) 2026 Anomaly`; travels with every release archive | Byte-identical to `/root/.blood/toolchains/v0.0.23/LICENSE` |
| `THIRD-PARTY-NOTICES.md` | Full attribution for Blood, upstream `gd-tools`, `gdtoolkit`, bundled assets, no-trademark statement, Unicode License V3, and pinned Blood 0.0.23 third-party notices | Unicode License V3 block byte-identical to `/root/.blood/toolchains/v0.0.23/UNICODE-LICENSE.txt`; Appendix A byte-identical to `/root/.blood/toolchains/v0.0.23/THIRD-PARTY-NOTICES.md` (includes cursor-shape-v1 and wlr-protocols HPND-sell-variant notices, notcurses Apache 2.0 notice, and full Apache License 2.0 text) |
| `compat/NOTICE` | Development/CI-only provenance for the Python/gdtoolkit oracle and pinned snapshot (not shipped in the release archive) | Repository record |
| `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE` | Full MIT text for pinned gdtoolkit 4.8.0 (oracle only) | `Scony/godot-gdscript-toolkit@79bd258d3c048e842403088708f82365e8fefd8f` |

## Shipped binary and runtime components

| Bundled asset / component | Origin | Embedded / linked form | Licence | Notice file |
| --- | --- | --- | --- | --- |
| Blood compiler runtime, `std/*`, `pkg/*` (pinned `0.0.23`, `blood/package.lock`), generated C/LLVM output | `anomalyco/blood` 0.0.23 | Statically linked into `gdtools` | MIT (`Copyright (c) 2026 Anomaly`) plus component licences listed in Appendix A | `LICENSE`; `THIRD-PARTY-NOTICES.md` (Appendix A) |
| Unicode character data / property tables (`std/unicode.blood`, `pkg/regex/`) | Unicode, Inc. | Compiled into Blood stdlib in binary | Unicode License V3, Copyright © 1991-2026 Unicode, Inc. | `THIRD-PARTY-NOTICES.md` ("Unicode License V3" verbatim block and Appendix A) |
| Octant lookup table (`pkg/terminal/subcell.blood`, derived from notcurses `octtrans`) | `dankamongmen/notcurses` | Compiled into Blood stdlib in binary | Apache License, Version 2.0; Copyright (c) Nick Black and notcurses contributors | `THIRD-PARTY-NOTICES.md` (Appendix A "notcurses — Apache License 2.0" and full "Apache License 2.0" text) |
| Other Blood toolchain third-party works (Wycheproof vectors, Zstandard BSD planner, libdeflate, Ghostty, musl, FDLIBM, Brotli dictionary, image-rs, tree-sitter-javascript, jsdiff, OpenCode, OpenTUI, Żmij, Dragonbox, 1BRC, Zoekt, wayland-protocols, cursor-shape-v1, wlr-protocols) | Pinned Blood 0.0.23 `/root/.blood/toolchains/v0.0.23/THIRD-PARTY-NOTICES.md` | Only the portions included by the pinned toolchain's standard/library modules are linked | Per-entry upstream licences (MIT / Apache 2.0 / BSD / HPND-sell-variant / LicenseRef-FDLIBM) | `THIRD-PARTY-NOTICES.md` (Appendix A, verbatim) |
| Pure-Blood product source (`blood/packages/gdscript/`, `gdtoolkit/`, `gdtools/`) | Port of `mansyar/gd-tools` and `gdtoolkit` 4.8.0 | Compiled into `gdtools` | MIT (`Copyright (c) 2026 Anomaly`; upstream `mansyar` and `Copyright (c) 2019 Pawel Lampe` attributed) | `LICENSE`; `THIRD-PARTY-NOTICES.md` ("Upstream gd-tools", "gdtoolkit", Appendix A MIT permission notice) |

## Pinned addon `.gd` assets embedded in `gdtools`

Source snapshot: `gd-tools/` = `mansyar/gd-tools@1d8cbac3a9b11d8de90f8b698a460575f3c0800d`
(`license = {text = "MIT"}` in `gd-tools/pyproject.toml`, "11. License: MIT" in
`gd-tools/README.md`; no separate upstream `LICENSE` file exists in the
snapshot). All eleven pinned `.gd` files are verified byte-identical to the
snapshot by `compat/.venv/bin/python -m gdtools_oracle addon-assets --check`
(exit 0; `status: ok`). Licence for every row: **MIT (upstream gd-tools /
mansyar)**; notice file: `THIRD-PARTY-NOTICES.md` ("Upstream gd-tools" and
Appendix A MIT permission notice).

| Bundled `.gd` file (source path under `gd-tools/src/gd_tools/`) | Blood generated module |
| --- | --- |
| `addons/gd-tools-test/gd_tools_test.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_mock.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_parameter_naming.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_test_context.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_test_runner.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_test_preflight.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_native_coverage.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_snapshot_serializer.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-test/gd_tools_snapshot_store.gd` | `blood/packages/gdtools/test_addon_assets.blood` |
| `addons/gd-tools-coverage/coverage.gd` | `blood/packages/gdtools/coverage_addon_assets.blood` |
| `addons/gd-tools-coverage/coverage_core.gd` | `blood/packages/gdtools/coverage_addon_assets.blood` |

The deployed `_version.txt` markers intentionally hold `0.1.0\n` (Blood
`gdtools` package version) rather than upstream's `1.0.0\n`; this is a
documented divergence, not a content substitution of licensed `.gd` source.

## Other embedded upstream assets and coverage HTML templates

| Bundled asset | Source path under `gd-tools/src/gd_tools/` | Embedded / rendered form | Licence | Notice file |
| --- | --- | --- | --- | --- |
| Editor plugin config | `addons/gd-tools-editor/plugin.cfg` | `blood/packages/gdtools/editor_plugin_assets.blood` | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Editor plugin and agent onboarding assets") |
| Editor plugin entry point | `addons/gd-tools-editor/plugin.gd` | `blood/packages/gdtools/editor_plugin_assets.blood` | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Editor plugin and agent onboarding assets") |
| Editor dock | `addons/gd-tools-editor/dock.gd` | `blood/packages/gdtools/editor_plugin_assets.blood` | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Editor plugin and agent onboarding assets") |
| Coverage overlay | `addons/gd-tools-editor/coverage_overlay.gd` | `blood/packages/gdtools/editor_plugin_assets.blood` | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Editor plugin and agent onboarding assets") |
| Agent onboarding skill | `assets/agent_skill/SKILL.md` | `blood/packages/gdtools/agent_skill_assets.blood` | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Editor plugin and agent onboarding assets") |
| Coverage HTML index template (Jinja2) | `coverage/templates/index.html` | Native byte-identical rendering in `blood/packages/gdtools/coverage_report.blood` (`html_index_report`) | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Coverage HTML templates") |
| Coverage HTML file template (Jinja2) | `coverage/templates/file.html` | Native byte-identical rendering in `blood/packages/gdtools/coverage_report.blood` (`html_file_report`) | MIT (upstream gd-tools / manysar) | `THIRD-PARTY-NOTICES.md` ("Coverage HTML templates") |

No Jinja2, Python, or `gd-tools/` runtime files are shipped or read at runtime.

## Non-shipped development / CI references (audited, not in release archive)

| Item | Role | Licence | Notice file |
| --- | --- | --- | --- |
| `gd-tools/` | Read-only upstream Python reference snapshot (107 `.gd` files), never copied or edited | MIT (`mansyar`) | `compat/NOTICE`, `THIRD-PARTY-NOTICES.md` |
| `compat/` harness, corpus, goldens | Development/CI-only Python/gdtoolkit oracle; no runtime dependency in `gdtools` | MIT (harness; gdtoolkit 4.8.0 `Copyright (c) 2019 Pawel Lampe`, MIT) | `compat/NOTICE`, `compat/corpus/upstream-gdtoolkit-4.8.0/LICENSE`, `THIRD-PARTY-NOTICES.md` |
| `compat/.venv` Python packages (`lark`, `pydantic`, `click`, `rich`, `pyyaml`, `radon`, `watchdog`, plus transitive deps) | Hash-pinned via `compat/requirements.lock`, installed into gitignored venv by `compat/bootstrap.sh`; not vendored or shipped | Per-package upstream licences (metadata in installed distributions) | `compat/NOTICE` ("Python dependencies"), `compat/requirements.lock` |
| Godot executable (`GODOT_BIN`) | External engine spawned by `gdtools test`; not distributed with `gdtools` | Upstream Godot licence | Not bundled; external dependency |

## Trademark check

`THIRD-PARTY-NOTICES.md` explicitly states that the MIT License grants no
trademark rights to upstream project names (Blood/Anomaly, `mansyar`/gd-tools,
gdtoolkit, Godot, Unicode, Inc., notcurses), and cross-references Section 6 of
the Apache License 2.0 reproduced in Appendix A. Names appear only for
provenance and origin identification.

## Audit verification

- `cmp` / content checks: `LICENSE` byte-identical to pinned toolchain
  `LICENSE`; Unicode License V3 block byte-identical to pinned
  `UNICODE-LICENSE.txt`; Appendix A byte-identical to pinned toolchain
  `THIRD-PARTY-NOTICES.md`.
- All eleven pinned `.gd` addon assets confirmed byte-identical to
  `gd-tools/` via `compat/.venv/bin/python -m gdtools_oracle addon-assets --check`
  (exit 0, `status: ok`, `errors: []`); see also
  `verification/parity-sweep.md` (Phase 1 evidence).
- Phase 2 verification chain (`blood check`, `blood lint`, `blood test`,
  `blood build gdtools.main -o .blood/bin/gdtools`, and the `LICENSE` /
  `THIRD-PARTY-NOTICES.md` grep assertions) recorded in
  `conductor/tracks/20270101-first-release-parity-sweep-and-packaging/verification/phase-2.md`.
