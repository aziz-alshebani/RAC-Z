# mcf, Config C: RAC vs Random vs LRU (existing logs only, ROI statistics)

Mean ± std over seeds (Random, RAC: 5; LRU: 1). RAC − Random in % of Random.
Note (corrected after F9): ChampSim 2023-08's DRAM WQ print line (src/plain_printer.cc:88) has one argument
too many: the value printed as `ROW_BUFFER_MISS` is the WQ row-buffer HIT count, the value printed as `FULL` is
the WQ row-buffer MISS count, and WQ_FULL is not printed. DRAM writes = WQ hits + misses. An earlier version of
this table listed the printed values as "WQ row-buffer misses" and "WQ full events".

| Metric | LRU | Random | RAC | RAC − Random |
|---|---|---|---|---|
| IPC | 0.3413 | 0.3293 ± 0.0001 | 0.3172 ± 0.0001 | -3.67% |
| LLC misses total | 4,274,958.0 | 4,707,477.0 ± 1,728.4 | 4,717,395.6 ± 1,365.6 | +0.21% |
| LLC LOAD misses | 2,558,927.0 | 2,617,523.4 ± 845.6 | 2,608,981.0 ± 670.5 | -0.33% |
| LLC RFO misses | 2.0 | 23,646.6 ± 142.1 | 20,667.0 ± 61.9 | -12.60% |
| LLC WRITE misses | 0.0 | 419,141.8 ± 642.2 | 449,637.4 ± 447.0 | +7.28% |
| LLC TRANSLATION misses | 1,716,029.0 | 1,647,165.2 ± 613.3 | 1,638,110.2 ± 1,058.7 | -0.55% |
| LLC avg miss latency (cycles) | 677.3 | 828.6 ± 0.8 | 864.1 ± 0.9 | +4.28% |
| L2C avg miss latency (cycles) | 450.2 | 472.9 ± 0.4 | 490.8 ± 0.4 | +3.78% |
| DRAM reads (RQ row hit + miss) | 4,274,955.0 | 4,288,331.8 ± 1,163.7 | 4,267,753.8 ± 1,139.4 | -0.48% |
| DRAM RQ row-buffer hits | 215,065.0 | 215,734.6 ± 679.3 | 229,290.8 ± 472.8 | +6.28% |
| DRAM RQ row-buffer misses | 4,059,890.0 | 4,072,597.2 ± 1,731.3 | 4,038,463.0 ± 1,104.6 | -0.84% |
| DRAM writes (WQ row hit + miss) | 2,217,311.0 | 2,217,635.0 ± 80.3 | 2,217,699.4 ± 74.4 | +0.00% |
| DRAM WQ row-buffer hits | 11,641.0 | 7,749.4 ± 100.8 | 7,556.8 ± 78.9 | -2.49% |
| DRAM WQ row-buffer misses | 2,205,670.0 | 2,209,885.6 ± 95.0 | 2,210,142.6 ± 113.8 | +0.01% |
| RAC random_dirty evictions (warmup+sim) | n/a | n/a | 3,307,456.6 ± 86.4 | n/a |
