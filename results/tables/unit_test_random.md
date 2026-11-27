| Test | Trace loads | LLC acc | LLC miss | LOAD hits | fills | victim calls | valid_lines | fills = miss | valid <= 32768 | PASS |
|---|---|---|---|---|---|---|---|---|---|---|
| case1 | 4,096 | 4,113 | 4,113 | 0 | 4,113 | 0 | 4,113 | yes | yes | PASS |
| case2 | 1,536 | 1,574 | 1,572 | 0 | 1,572 | 1,049 | 523 | yes | yes | PASS |
| case3 | 40,960 | 41,037 | 41,021 | 0 | 41,021 | 8,253 | 32,768 | yes | yes | PASS |
| case4 | 43,008 | 43,127 | 43,107 | 0 | 43,107 | 10,339 | 32,768 | yes | yes | PASS |
| reuse | 42,496 | 42,575 | 40,730 | 1,830 | 40,730 | 7,962 | 32,768 | yes | yes | PASS |
