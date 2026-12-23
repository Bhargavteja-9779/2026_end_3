**Benchmark datasets and pre-training leakage audit.**

| Benchmark | Task | n | p | G | Group definition | Blocks | Blocks straddling groups | Cross-group duplicate rows | Licence | DOI |
|---|---|---|---|---|---|---|---|---|---|---|
| Gas sensor array (10 batches) | classification | 1601 | 128 | 10 | measurement batch (10 batches spanning 36 months) | 1601 | 0 | 0 | CC BY 4.0 | 10.24432/C5MK6M |
| Multi-instrument SERS (5 spectrometers) | classification | 1600 | 350 | 5 | Raman spectrometer (5 devices) | 1600 | 0 | 0 | CC BY 4.0 | 10.5281/zenodo.23372983 |
| Austrian NIR soil (6 campaign years) | regression | 1608 | 364 | 6 | sampling campaign year | 830 | 57 | 0 | CC BY 4.0 | 10.5281/zenodo.17941270 |
| Québec VNIR soil (8 spatial blocks) | regression | 793 | 430 | 8 | spatial block (k-means on projected coordinates) | 272 | 0 | 0 | CC BY-SA 4.0 | 10.5281/zenodo.24120738 |
| NeoSpectra handheld NIR (9 instrument units) | regression | 2104 | 128 | 9 | handheld NIR spectrometer unit (9 devices) | 2104 | 0 | 0 | CC BY 4.0 | 10.5281/zenodo.7600137 |
