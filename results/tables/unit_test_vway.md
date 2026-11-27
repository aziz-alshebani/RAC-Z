| Test | Trace loads | LLC acc | LLC miss | LOAD hits | fills | free | local | global | avg scan | max scan | ctr0/1/2/3 | sat hits | valid_lines | fills = miss | valid <= 32768 | ptrs consistent | expected kinds | PASS |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| case1 | 4,096 | 4,113 | 4,113 | 0 | 4,113 | 4,113 | 0 | 0 | 0.000 | 0 | 4113/0/0/0 | 0 | 4,113 | yes | yes | yes | yes | PASS |
| case2 | 1,536 | 1,574 | 1,571 | 0 | 1,571 | 1,035 | 536 | 0 | 0.000 | 0 | 1033/2/0/0 | 0 | 1,035 | yes | yes | yes | yes | PASS |
| case3 | 40,960 | 41,037 | 41,021 | 0 | 41,021 | 32,768 | 0 | 8,253 | 0.000 | 1 | 32755/11/2/0 | 0 | 32,768 | yes | yes | yes | yes | PASS |
| case4 | 43,008 | 43,127 | 43,104 | 0 | 43,104 | 32,768 | 1,562 | 8,774 | 0.000 | 1 | 32751/12/5/0 | 0 | 32,768 | yes | yes | yes | yes | PASS |
| reuse | 42,496 | 42,575 | 40,512 | 2,048 | 40,512 | 32,768 | 0 | 7,744 | 0.132 | 543 | 31732/1034/2/0 | 0 | 32,768 | yes | yes | yes | yes | PASS |
| sat | 1,536 | 1,453 | 274 | 1,178 | 274 | 274 | 0 | 0 | 0.000 | 0 | 17/1/0/256 | 410 | 274 | yes | yes | yes | yes | PASS |
