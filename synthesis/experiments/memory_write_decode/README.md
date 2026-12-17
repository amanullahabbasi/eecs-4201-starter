# Memory write decoder timing experiment

This change on `main` updates only the small, 256-word synthesis memory write path.
It gives each word an explicit write select instead of a variable-indexed
write. The large simulation memory retains the original indexed write.

The lab's original full-core timing path ran from `ex_mem_result[31]` to a
memory write-enable flop, with 2,053 loads on the launch signal and a
79.02 ns reported minimum clock period. The purpose of this branch is to
test whether explicit decoding improves that **full-core OpenSTA path**.

The matched full-core EECS lab run used the repository's unmodified
`synthesis/synthesis.ys`, Sky130 library and OpenSTA script on both commits:

| Metric | Baseline `e141cbf` | Decoder `12bd69a` |
| --- | ---: | ---: |
| Mapped core area (um2) | 526,763.9584 | 517,577.6480 |
| Minimum clock period (ns) | 79.02 | 22.07 |
| Estimated maximum frequency (MHz) | 12.66 | 45.31 |
| WNS at 10 ns (ns) | -69.02 | -12.07 |
| TNS at 10 ns (ns) | -600,845.50 | -34,457.05 |

The decoder reduces area by 1.74% and the estimated minimum clock period
by 72.07%. The 10 ns target is **still not met**. These are synthesis-level
estimates, not placed-and-routed silicon timing. The new critical path has
since been [traced to the store-data forwarding route](final-critical-path.md):
`mem_wb_rd[1]` through the store-data selection logic to memory word 0 bit 21.
The full lab logs are
in `/tmp` on the EECS lab machine, and the screenshot is saved as
[`lab-synthesis-comparison.png`](lab-synthesis-comparison.png).

## Run on the EECS lab

Use `/tmp` because the home directory may be at its quota. Enter the same
`librelane` shell used for the previous synthesis run, then run:

```bash
cd /tmp
git clone --branch main https://github.com/amanullahabbasi/eecs-4201-starter.git eecs4201-memory-decode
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
synthesis timing.

## Verification recorded before integration

The 256-word `memory_write_decode_tb` passed 500 masked writes, boundary
words, and invalid-address writes with Verilator 5.052. On the same candidate
code, all 10 `m-pipeline_tests`, 6 `divider_apps`, 4 `multiplier_apps`, and
8 selected load/store instruction benchmarks (`lb`, `lbu`, `lh`, `lhu`, `lw`,
`sb`, `sh`, `sw`) passed. These results verify functionality in the tested
configurations; they do not mean the 10 ns timing target is met.
