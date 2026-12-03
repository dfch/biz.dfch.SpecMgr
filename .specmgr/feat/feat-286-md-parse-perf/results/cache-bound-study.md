# Cache bound study (018e2d29, Python 3.13.13, load 2.9 -> 2.9)

| Variant | Server pass CPU s (run 1 / 2) | Cold pass CPU s (run 1 / 2) | `feat-l-1` cold s | Retained chars (M) | Retained bytes (MB) | RSS after pass (MB) | tracemalloc peak (MB) | tracemalloc retained (MB) | of which caches (MB) | Goldens |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- |
| bound-1m | 13.49 / 13.49 | 14.18 / 14.18 | 3.65 / 3.64 | 1.90 | 3.9 | 129.8 | 24.8 | 4.2 | 3.5 | identical (50) |
| bound-2m | 13.37 / 13.37 | 14.19 / 14.24 | 3.62 / 3.64 | 3.79 | 7.8 | 138.9 | 27.2 | 8.4 | 7.4 | identical (50) |
| bound-4m | 13.61 / 13.61 | 14.20 / 14.17 | 3.73 / 3.72 | 7.80 | 15.2 | 141.4 | 33.2 | 15.2 | 14.8 | identical (50) |
| bound-8m | 13.57 / 13.62 | 14.16 / 14.22 | 3.70 / 3.75 | 13.57 | 24.9 | 147.2 | 39.2 | 23.9 | 23.4 | identical (50) |
| bound-16m | 13.55 / 13.55 | 14.20 / 14.09 | 3.72 / 3.70 | 21.60 | 33.7 | 154.6 | 47.1 | 32.2 | 31.8 | identical (50) |
| bound-32m | 13.56 / 13.61 | 14.18 / 14.22 | 3.71 / 3.72 | 27.18 | 39.7 | 159.6 | 50.6 | 37.8 | 37.4 | identical (50) |
| clear-per-parse | 14.17 / 14.18 | 14.08 / 14.09 | 3.62 / 3.62 | 0.00 | 0.0 | 130.7 | 29.4 | 0.4 | 0.0 | identical (50) |
