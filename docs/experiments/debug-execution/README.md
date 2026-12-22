# MDK01.04 PZ05: actual debugging and native execution

Scope: BACK-17, issue 154. The initial result-index defect was found by code
review, not blind debugging. Later pdb sessions verify its mechanism; they do
not satisfy the method's separate requirement that the cause was unknown.
For full R1, obtain an independently prepared unknown-cause exercise from the
instructor or a student of another project. Do not invent its author or outcome.

## Reproduce

Windows host, Docker Desktop Linux x86-64 containers, Git checkout with baseline
4229979 available, and local stylist-backend-release:1.0.1 image from PZ05 of
MDK03.02 (PR150). The Dockerfile installs GCC, NASM, GDB and binutils.

```powershell
powershell -ExecutionPolicy Bypass -File src/backend_core/labs/debug_execution/run.ps1
```

Results are written under docs/experiments/debug-execution/results. The runner
reads baseline source with git show; it extracts ALL original pre-download
guards into original_guards.py using AST without changing their expressions.
Metadata statuses are fixed to COMPLETED/AVAILABLE to isolate index validation.
This is a reduced reproduction, not an end-to-end generation or live AI run.
Three repetitions cover each of [0,1], [1,2], [0,2]. The same rejection regression
fails before and passes after. Nine pytest cases cover valid/invalid numbering.

The production results path now invokes delivery_validation.validate_result_indices.
It also imports png_native.normalize_result, which retains Pillow normalization
and, only when PNG_NATIVE_LIBRARY is set, calls the native header check. The
normal build needs no native toolchain. The experimental build supplies its
compiled .so explicitly. Header checks do not replace full image decoding.

GDB actually launches Python -> ctypes/libffi -> C -> assembly. Expected ABI
values were written in PLAN.md before the sessions. Debug uses -O0 -g; Release
uses -O2 -g -DNDEBUG, retaining symbols for investigation. The NULL/8 input is a
deliberate precondition violation for the assertion comparison, not the defect
being diagnosed. Aborted helper processes are isolated from the backend.

## Six screenshots matching the example

Use the saved real logs (show.py explicitly labels them as saved evidence), or
rerun run.ps1 first to produce new observations. Reruns can change addresses.

1. `python src/backend_core/labs/debug_execution/show.py defect`: initial pdb
   stop, stack, args and current frame. The report names this a verification
   after code review, not unknown-cause discovery.
2. The same log's SECOND conditional stop at return True for bad numbering;
   show the False comparison with expected range. No hardware watchpoint is
   claimed for Python object values.
3. `show.py modes`: actual Debug/Release stack/locals and assertion outcomes.
4. Open native/png_signature.asm, native/png_bridge.c and services/png_native.py
   side by side; retain source version and the actual FFI call.
5. `show.py abi`: first native entry for length 8 and 7, registers, [rsp], returned
   eax/rax. Addresses are actual recorded values, not predictions.
6. `show.py disassembly`: project C caller in Debug and Release. Explain the
   optimized tail jmp, which replaces call/return; do not pretend it is a call.

For interactive debugging, mount the checkout at /work and build files into a
persistent directory instead of /tmp, then use gdb --args python abi_driver.py
<library>. Batch invocations and all actual commands are in the log headers.
No database, MinIO or AI service was contacted for these component experiments.
Full integration and additional unknown-cause exercise are separate checks.
