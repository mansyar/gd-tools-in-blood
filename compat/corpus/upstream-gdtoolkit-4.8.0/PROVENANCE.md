# Upstream gdtoolkit 4.8.0 Fixture Provenance

This directory vendors the GDScript fixture corpus from the pinned upstream
`godot-gdscript-toolkit` release so compatibility checks are reproducible and
offline.

- Repository: <https://github.com/Scony/godot-gdscript-toolkit>
- Release/tag: `4.8.0`
- Commit: `79bd258d3c048e842403088708f82365e8fefd8f`
- Source archive: `gdtoolkit-4.8.0.tar.gz` (GitHub release tarball)
- Source archive SHA-256:
  `576937381e2b08113717321541678f72820fee0d4bc2d82a66d6eae09c71ac7e`
- Archive root directory: `godot-gdscript-toolkit-4.8.0/`
- Contents vendored: all 380 `*.gd` files under the archive root, preserving
  their relative paths, plus the upstream `LICENSE` file.
- Upstream license: MIT, Copyright (c) 2019 Pawel Lampe. See `LICENSE` in
  this directory for the full text.

The vendored fixtures are never edited in place. Changes or additions must be
captured in `compat/corpus/manifest.json` via an explicit provenance update.
