# Additive discovery-order fixture

Physical mixed-case nested tree used by
`compat/tests/test_discovery_order_vectors.py` to pin the accepted RM-21
sorted-order traversal decision (see `docs/cli-contract.md`).

The tree contains uppercase and lowercase directory and file names, `.gd`,
`.GD`, `.gdshader`, and `.tscn` files, default-excluded hidden/ignored
directories (`.godot`, `.git`, `.gd-tools`, `addons`), and a `.gitignore` entry
that discovery intentionally does **not** honor (`ignored_by_gitignore.gd` is
discovered; it is force-added to Git so clean checkouts contain it). Every
`.gd`/`.GD` file carries exactly one deterministic
`unused-variable` lint error so `lint --report-format json` exposes discovery
order byte-for-byte in `errors[].file`. Because Git cannot track a nested
`.git` directory, `materialize_fixture` in
`compat/tests/test_discovery_order_vectors.py` creates `.git/ignored_vcs.gd`
in each isolated copy.

Goldens under `compat/goldens/discovery_order_additive/` were captured from the
pinned Python oracle with per-directory `os.walk` sorting (the same sorted-order
oracle traversal used for the 20 immutable pinned discovery cases). This fixture
is additive: no pinned fixture, golden, or baseline is modified.
