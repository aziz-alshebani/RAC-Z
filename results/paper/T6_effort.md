# T6 — Experimental effort

Counted from every finished ChampSim log in `results/raw/` (logs with a final `Simulation time`; runner, download and interrupted logs excluded). CPU-hours = sum of ChampSim's own final `Simulation time` per run (one core per run; this excludes the time a run waited for a slot or the machine was asleep).

| Phase | Runs | Traces | Policies | Seeds | CPU-hours |
|---|---|---|---|---|---|
| Held-out selection: fill checks | 26 | 13 | 2 | 1 | 2.1 |
| P5b: held-out evaluation (run once) | 16 | 4 | 4 | 1 | 5.3 |
| P6: held-out seeds 2-3, Random/V-Way baselines | 24 | 4 | 4 | 1–3 | 7.3 |
| POST-HOC: epoch2-noH (14 traces) | 14 | 14 | 1 | 1 | 6.1 |
| Phase A: reproduction + baselines (T6-T8) | 79 | 4 | 5 | 1–5 | 26.5 |
| Phase A: run-length calibration (T5) | 86 | - | - | - | 23.9 |
| Phase B F9 controls (C1-C3) | 3 | 1 | 3 | 1 | 2.6 |
| Phase B P1-P2: RAC-RG first evaluation | 45 | 2 | 8 | 1–3 | 20.6 |
| Phase B P3: characterisation (50M + 10M) | 16 | 8 | 2 | 1 | 2.0 |
| Phase B P4: full evaluation (8 traces) | 40 | 8 | 5 | 1 | 19.2 |
| Phase B P4b: RAC-RG K=2 | 8 | 8 | 1 | 1 | 4.0 |
| Phase B P5a: RAC-AD epoch | 10 | 10 | 1 | 1 | 4.5 |
| Phase B P5b: W sweep | 20 | 10 | 2 | 1 | 9.6 |
| Phase B P5b: epoch2 | 10 | 10 | 1 | 1 | 4.3 |
| Unit tests, smoke, synthetic, verification | 64 | 2 | 12 | 1–5 | 2.3 |
| **Total** | **461** | | | | **140.3** |
