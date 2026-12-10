# Cache bound study (7a3ca385, Python 3.13.13, load 2.6 -> 3.0)

| Variant | Server pass CPU s (run 1 / 2) | Cold pass CPU s (run 1 / 2) | `feat-l-1` cold s | Retained chars (M) | Retained bytes (MB) | RSS after pass (MB) | tracemalloc peak (MB) | tracemalloc retained (MB) | of which cache (MB) | Goldens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| bound-0m | 79.26 / 79.67 | 79.35 / 79.37 | 20.04 / 20.10 | 0.00 | 0.0 | 137.1 | 33.6 | 3.5 | 0.0 | identical (50) |
| bound-1m | 69.84 / 69.72 | 69.71 / 70.38 | 16.28 / 16.74 | 0.99 | 2.0 | 140.8 | 36.9 | 4.5 | 1.6 | identical (50) |
| bound-2m | 68.83 / 69.12 | 69.20 / 69.57 | 15.91 / 15.98 | 1.98 | 4.0 | 139.3 | 34.4 | 5.5 | 3.0 | identical (50) |
| bound-4m | 67.93 / 68.03 | 68.83 / 69.07 | 15.79 / 15.88 | 3.94 | 7.9 | 145.6 | 36.8 | 8.3 | 5.7 | identical (50) |
| bound-8m | 67.28 / 67.69 | 68.67 / 69.08 | 15.58 / 15.74 | 7.83 | 15.7 | 149.4 | 44.3 | 13.3 | 11.0 | identical (50) |
| bound-16m | 67.05 / 67.35 | 68.85 / 68.93 | 15.72 / 15.76 | 15.93 | 32.2 | 159.1 | 53.7 | 25.2 | 22.2 | identical (50) |
| bound-32m | 67.26 / 67.41 | 69.12 / 69.07 | 15.81 / 15.70 | 31.98 | 57.6 | 171.9 | 68.8 | 43.4 | 39.4 | identical (50) |
