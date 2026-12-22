# MDK01.04 PZ05

BACK-17, issue 154. Original implementation: 4229979.

The original guards accept two results numbered [1, 2], contradicting the AI
Core zero-based contract and leaving no cover (cover is assigned to index 0).
This finding was identified by code review and a dynamic check of extracted
guard expressions, BEFORE debugger investigation. Do not describe the later
debugger session as blind discovery. Full R1's unknown-cause prerequisite
requires a separate independently prepared exercise if enforced literally.

Before execution: PNG bytes 89 50 4e 47 0d 0a 1a 0a, length 8: rdi=buffer address,
rsi=8, eax=1 after return. Same buffer, length 7: rsi=7, eax=0. Wrong first byte:
eax=0. System V AMD64, rsp modulo 16 = 8 at function entry; [rsp] is the return
address. rbx, rbp, r12-r15 must remain unchanged. Actual addresses are unknown
until execution. The assembly function allocates no frame and changes only
caller-saved rax/rdx and flags.

Debug: gcc -O0 -g; Release: gcc -O2 -g -DNDEBUG. Expect inlining/tail-call
differences in the C bridge and omission of its assertion. Record actual locals
and frames rather than assuming optimized variables must be unavailable.

Use the project result-normalization path with PNG_NATIVE_LIBRARY pointing at
the built library. A real PNG is created by Pillow; test length 8 and 7 directly
at the ABI boundary. A header test is not a full PNG decoder or replacement for
Pillow. No performance claim. Six required figures follow the method's example.
