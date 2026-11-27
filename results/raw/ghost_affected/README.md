Logs from BEFORE the AS10 fix (ISSUE-1). In these runs, randomly evicted RAC lines kept
their address and could still hit ("ghost hits"). They are kept only for the record and
for hypothesis H1. Do NOT use them as RAC results.
- smoke_rac.log, unit_rac_case*.log: T1/T3 runs of champsim_rac before the fix (commits ded0233, 196e493)
- smoke_racdiag.log, unit_racdiag_*.log: the T4 diagnostic (same behaviour + ghost-hit counters)
