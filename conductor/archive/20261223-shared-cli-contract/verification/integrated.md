# Integrated Verification — Shared CLI Contract

- **Track:** `20261223-shared-cli-contract`
- **Branch:** `feat/20261223-shared-cli-contract`
- **Final phase checkpoint:** `0f64d5c33efdf1f641cfc7383f8f8f6b81d23510`
- **Result:** PASS

## Freshness check

`git diff --name-only 0f64d5c33efdf1f641cfc7383f8f8f6b81d23510..HEAD -- . ':!conductor'` is empty: no product, test, compat, docs, or CI files changed after the final phase checkpoint. All configured verification layers were already proven in Phase 5's `## Primary verification` on this exact code tree, so those results are reused.

## Reused verification layers

Source: `conductor/tracks/20261223-shared-cli-contract/verification/phase-5.md` (`## Primary verification`, checkpoint `0f64d5c`).

Command:

```bash
(cd blood && blood check && blood lint && blood test && blood build gdtools.main -o .blood/bin/gdtools && .blood/bin/gdtools --smoke) && compat/.venv/bin/python -m gdtools_oracle verify && compat/.venv/bin/python -m unittest discover -s compat/tests && compat/.venv/bin/python -m gdtools_oracle compare-native --binary blood/.blood/bin/gdtools && python3 -c "import yaml; yaml.safe_load(open('.github/workflows/ci.yml'))" && git diff --check && git diff --exit-code main -- gd-tools blood/packages/gdscript blood/packages/gdtoolkit .github/workflows/ci.yml
```

Exit code: **0**.

| Layer | Result |
| --- | --- |
| Static / Blood checks | `blood check` `ok: check`; `blood lint` exit 0 advice-only; build succeeded; YAML parse and `git diff --check` passed; boundary diff vs `main` clean. |
| Unit | `blood test`: 60 passed, 0 failed; compat `unittest`: 68 tests OK. |
| Contract | Oracle `verify`: 478 checked, 0 mismatches; `compare-native --binary blood/.blood/bin/gdtools`: 56 checked, 0 mismatches; smoke printed `gdtools-dev-smoke-ok`. |

## Additional integrated layers

None configured beyond the layers above.

## Summary

All phases 1–5 are verified and the complete track passes static, unit, and contract verification on the final code tree. Integrated verification passes.
