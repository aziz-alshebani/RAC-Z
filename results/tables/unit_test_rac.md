| Test | Trace loads | LLC acc | LLC miss | case1 | case2 | case3 | case4 | rand. evict | valid_lines | sum cases = miss | target > 0 | forbidden = 0 | valid <= 32768 | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| case1 | 4,096 | 4,113 | 4,113 | 4,113 | 0 | 0 | 0 | 0 | 4,113 | yes | yes | yes | yes | PASS |
| case2 | 1,536 | 1,574 | 1,571 | 1,035 | 536 | 0 | 0 | 0 | 1,035 | yes | yes | yes | yes | PASS |
| case3 | 40,960 | 41,037 | 41,020 | 32,768 | 0 | 8,252 | 0 | 8,252 | 32,768 | yes | yes | yes | yes | PASS |
| case4 | 43,008 | 43,127 | 43,103 | 32,800 | 1,512 | 8,758 | 33 | 8,791 | 32,767 | yes | yes | yes | yes | PASS |
