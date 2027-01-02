# Performance Evaluation — Blood vs Python Oracle

- **Schema version:** `1.0`
- **Generated (UTC):** `2027-01-01T20:47:29Z`
- **OS:** `Linux 5.15.0-25-generic` (`x86_64`, 4 CPUs)
- **CPU:** `AMD EPYC Processor (with IBPB)`
- **Python:** `3.11.18`
- **Blood:** `blood 0.0.19 (#5e13f0cd, store vintage #c0ae8ad1)`
- **RSS strategy:** `time_rss` — /usr/bin/time -f '%M' per-process maximum resident set size
- **Workloads:** parse, lint, format, test, coverage, check
- **Modes:** cold, warm

## Binary hashes

| Binary | Build mode | Flags | SHA-256 |
| --- | --- | --- | --- |
| release | release | --release | `fa84799bb8387943239923b57f4219295bd19afa4c1748e7c458256107945140` |
| probe | release | --release | `2ef9c95705a4226fbddccbcb54f5a984f65c7b599ec8f1a9f6313d0dbbdced83` |

## Results

Wall time in seconds; peak RSS in MiB; throughput in files/second. Ratios are Blood/Python (`—` when undefined).

| Workload | Mode | Implementation | Median (s) | p95 (s) | Peak RSS (MiB) | Throughput (files/s) | Median ratio (B/P) | p95 ratio (B/P) | RSS ratio (B/P) | Throughput ratio (B/P) |
| --- | --- | --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| parse | cold | Blood | 0.0197 | 0.0657 | 1.82 | 10149.9 | 0.014 | 0.039 | 0.049 | 71.742 |
| parse | cold | Python | 1.4137 | 1.6790 | 36.84 | 141.5 | — | — | — | — |
| parse | warm | Blood | 0.0261 | 0.0373 | 1.90 | 7663.0 | 0.018 | 0.023 | 0.051 | 56.502 |
| parse | warm | Python | 1.4747 | 1.5983 | 36.93 | 135.6 | — | — | — | — |
| lint | cold | Blood | 0.1049 | 0.1076 | 6.24 | 1906.4 | 0.029 | 0.027 | 0.130 | 34.154 |
| lint | cold | Python | 3.5830 | 3.9389 | 47.90 | 55.8 | — | — | — | — |
| lint | warm | Blood | 0.1192 | 0.1488 | 6.52 | 1678.4 | 0.238 | 0.275 | 0.157 | 4.202 |
| lint | warm | Python | 0.5008 | 0.5408 | 41.48 | 399.4 | — | — | — | — |
| format | cold | Blood | 0.1037 | 0.1072 | 5.92 | 1928.8 | 0.033 | 0.029 | 0.123 | 29.920 |
| format | cold | Python | 3.1025 | 3.7452 | 48.09 | 64.5 | — | — | — | — |
| format | warm | Blood | 0.1233 | 0.1517 | 6.03 | 1622.2 | 0.218 | 0.257 | 0.144 | 4.595 |
| format | warm | Python | 0.5665 | 0.5905 | 41.72 | 353.0 | — | — | — | — |
| test | cold | Blood | 0.0047 | 0.0083 | 4.53 | 42816.9 | 0.008 | 0.012 | 0.109 | 120.356 |
| test | cold | Python | 0.5650 | 0.6863 | 41.57 | 355.8 | — | — | — | — |
| test | warm | Blood | 0.0047 | 0.0091 | 4.69 | 42354.9 | 0.008 | 0.015 | 0.113 | 128.150 |
| test | warm | Python | 0.6081 | 0.6099 | 41.57 | 330.5 | — | — | — | — |
| coverage | cold | Blood | 0.0094 | 0.0124 | 4.99 | 427.8 | 0.018 | 0.021 | 0.129 | 55.946 |
| coverage | cold | Python | 0.5231 | 0.5763 | 38.63 | 7.6 | — | — | — | — |
| coverage | warm | Blood | 0.0042 | 0.0053 | 5.04 | 954.6 | 0.010 | 0.012 | 0.130 | 103.223 |
| coverage | warm | Python | 0.4325 | 0.4438 | 38.80 | 9.2 | — | — | — | — |
| check | cold | Blood | 0.2366 | 0.2733 | 6.59 | 849.7 | 0.038 | 0.040 | 0.130 | 26.376 |
| check | cold | Python | 6.2396 | 6.8389 | 50.89 | 32.2 | — | — | — | — |
| check | warm | Blood | 0.2338 | 0.2524 | 6.78 | 859.7 | 0.375 | 0.301 | 0.153 | 2.667 |
| check | warm | Python | 0.6234 | 0.8373 | 44.17 | 322.4 | — | — | — | — |

## Methodology and caveats

- Cold mode copies the workload input to a fresh temporary directory for every warmup and measured sample and passes --no-cache where supported, isolating startup and cold-cache cost.
- Warm mode reuses one working directory across all warmups and measured samples with caches enabled, measuring steady-state throughput.
- Null RSS caveat (whenever RSS is unavailable, including Windows ctypes fallback runs): Peak RSS is unavailable on this host; reported as null and excluded from RSS aggregates and ratios. Null RSS values render as `—`, and RSS aggregates and ratios are omitted for those samples.
- Every paired Blood and Python invocation is checked for identical exit codes (and identical parse statuses for the parse workload); harness results are informational and define no pass/fail budget.
- RSS measurement: /usr/bin/time -f '%M' per-process maximum resident set size. Wall-clock includes /usr/bin/time wrapper startup; peak RSS is reported in KiB by GNU time and converted to bytes.
- Wall-clock uses monotonic time.perf_counter_ns; it includes process launch and any measurement wrapper overhead. Ratios are Blood/Python: below 1.0 for time or RSS means Blood is lower; above 1.0 for throughput means Blood is higher.
- Each case ran 1 unmeasured warmup(s) followed by 5 measured invocation(s) per implementation and mode.
- Godot binary not configured: 4 case(s) exited 2 on both implementations at Godot resolution, so those samples measure only the error path. Set GODOT_BIN to a Godot 4.8+ binary and re-run to measure full test/check workloads.
