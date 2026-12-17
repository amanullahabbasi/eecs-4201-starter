# Memory write decoder timing experiment

This branch changes only the small, 256-word synthesis memory write path.
It gives each word an explicit write select instead of a variable-indexed
write. The large simulation memory retains the original indexed write.

The lab's original full-core timing path ran from `ex_mem_result[31]` to a
memory write-enable flop, with 2,053 loads on the launch signal and a
79.02 ns reported minimum clock period. The purpose of this branch is to
test whether explicit decoding improves that **full-core OpenSTA path**.

Preliminary Mac-only, memory-block mapping with the professor-like ABC pass
sequence gave 420,904.93 um2 for the original and 403,166.67 um2 for the
candidate. The largest nonconstant net load in a separate mapping changed
from about 2,030 to 1,024. These are not full-core OpenSTA measurements;
the clock period may improve, stay the same, or worsen.

## Run on the EECS lab

Use `/tmp` because the home directory may be at its quota. Enter the same
`librelane` shell used for the previous synthesis run, then run:

```bash
cd /tmp
git clone --branch aman/memory-write-decode-experiment https://github.com/amanullahabbasi/eecs-4201-starter.git eecs4201-memory-decode
cd eecs4201-memory-decode
librelane
bash synthesis/experiments/memory_write_decode/compare_on_lab.sh
```

The script creates two detached worktrees under `/tmp` from fixed commits,
runs the repository's unmodified `synthesis/synthesis.ys` for both, and prints
area and OpenSTA summaries. It leaves the full `synthesis.log` in each
worktree. Compare the maximum-path startpoint/endpoint and fanout, too.

To test the exact 256-word memory that synthesis uses:

```bash
verilator --binary --timing -Wno-fatal -DSYNTHESIS -Icode --top-module memory_write_decode_tb verif/memory_write_decode_tb.sv code/main_memory.sv --Mdir /tmp/obj_memory_decode
/tmp/obj_memory_decode/Vmemory_write_decode_tb +CHECK_INVALID
```

To run processor programs on the candidate:

```bash
make -C verif sim TEST_DIR=m-pipeline_tests
make -C verif sim TEST_DIR=divider_apps
make -C verif sim TEST_DIR=multiplier_apps
```

The normal processor simulator uses the large memory path, so those programs
check integration but do not replace the 256-word memory test or full-core
synthesis timing. Do not merge this branch until correctness and timing are
compared against the fixed baseline using identical settings.
