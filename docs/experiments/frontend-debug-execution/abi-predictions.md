# Predictions recorded before GDB execution

Linux x86-64, System V AMD64. Function:
`size_t frontend_count_byte(const unsigned char *buffer, size_t length, unsigned char value)`.

| Input | rdi | rsi | low byte of rdx | rax after return |
|---|---|---|---|---|
| bytes 41 0a 42 0a, length 4, value 10 | actual buffer address | 4 | 0a | 2 |
| same buffer, length 1, value 10 | actual buffer address | 1 | 0a | 0 |

The address is determined by the process and is not predicted numerically.
At the first instruction, `[rsp]` points back into frontend_inspect_bytes;
`rsp & 15` is 8. The assembly function neither changes rsp nor allocates a frame.
rbx, rbp, r12-r15 must retain their entry values. Argument registers and rcx are
caller-saved; their values after return are not a preservation requirement.

Build predictions: Debug retains C local names and assertions; Release omits
DWARF C locals and assert, while the explicit NULL/length guard still returns
SIZE_MAX. These are predictions, to be compared with saved actual GDB/child runs.
