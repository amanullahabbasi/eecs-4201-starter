# Divider upgrade: results and how to use

This is the historical divider upgrade record. The later operand result
buffer, exact-division exit, result acceptance handshake, and full-core lab
synthesis are documented in [DIVIDER_ARCHITECTURE.md](DIVIDER_ARCHITECTURE.md)
and the [current synthesis comparison](synthesis/comparison/README.md).
The older cycle and ABC-delay tables below describe earlier revisions.

## What changed
| File | Change |
|---|---|
| `code/div_rem_unit.sv` | Variable-latency restoring divider (`WIDTH`=32, `STEPS`=2 quotient bits per clock). It chains two binary compare/subtract steps per clock and now skips RUN for power-of-two divisors. It is not an SRT divider. Same ports as before. Synchronous reset. |
| `code/constants.svh` | Three added macros for the divide funct3 bits. Nothing removed. |
| `code/fetch.sv` | Removed the `pc = BASEADDR` initial value (rubric: not synthesizable). Reset already sets `pc`. |
| `verif/div_rem_unit_tb.sv` | New self-checking testbench (replaces the old one). Fails with a non-zero exit so CI catches errors. |
| `verif/mutate_div.py` | Mutation gate: breaks the RTL 34 ways, testbench must notice. Requires `iverilog` and `vvp`. |

The RTL and verification changes are recorded in separate commits. The original Sarthak RV32M development commits are preserved in the integration history; the older unused divider wrapper modules are omitted from the final tree.

## How it works (one paragraph)
Slide the divisor left so its top bit sits under the dividend's top bit (leading-zero counts), then do shift-subtract steps, `STEPS` per clock. Before every step the remainder is less than twice the shifted divisor, so one compare per step is exact and no correction is needed. Quick exits: divide by zero or overflow (2 clocks), dividend smaller than divisor (3 clocks), or a power-of-two divisor (4 clocks). The power-of-two path shifts the magnitude for the quotient, masks for the remainder, and reuses FINISH to restore signed results. Otherwise the latency is 4 + ceil((s+1)/STEPS) clocks, where s = clz(divisor) - clz(dividend).

## Earlier sweep: cycles on the real core before the power-of-two fast path
| test | old (35-cycle) | STEPS=1 | STEPS=2 (default) | STEPS=3 | STEPS=4 |
|---|---|---|---|---|---|
| gcd-euclid | 273 | 102 | 95 | 94 | 93 |
| prime-check | 1291 | 397 | 373 | 367 | 363 |
| scale-average | 170 | 72 | 60 | 56 | 54 |
| division | 123 | 71 | 67 | 65 | 65 |
| div-branch-shadow | 57 | 31 | 29 | 28 | 28 |
| div-special | 103 | 39 | 39 | 39 | 39 |
| div-stall | 168 | 110 | 78 | 68 | 62 |
| load-use-mdu | 91 | 61 | 61 | 61 | 61 |
| mdu-to-store-branch | 128 | 76 | 72 | 70 | 70 |
| mdu-x0 | 86 | 56 | 56 | 56 | 56 |
| mixed-chain | 161 | 104 | 102 | 101 | 101 |
| mul-bypass | 52 | 52 | 52 | 52 | 52 |
| mul-high | 306 | 306 | 306 | 306 | 306 |
| mul-simple | 57 | 57 | 57 | 57 | 57 |

Multiply tests do not change because the multiplier is untouched (still 35 cycles per MUL).

## Power-of-two fast path: measured before and after on the same core
The before column uses the merged `main` commit `806b3e7`. The after column uses
the same core with only the divider fast path added. Each program checked its
expected register results and printed `Test Passed`.

| Program | Before cycles | After cycles | Saved |
|---|---:|---:|---:|
| `power-two-scale` (new, eight divides/remainders) | 93 | 65 | 28 (30.1%) |
| `div-stall` | 78 | 44 | 34 (43.6%) |
| `prime-check` | 373 | 362 | 11 (2.9%) |
| `gcd-euclid` | 95 | 95 | 0 |
| `scale-average` | 60 | 60 | 0 |

`verif/tests/divider_apps/power-two-scale.txt` is the readable processor
benchmark; regenerate its `.x` image with `python3 verif/tests/divider_apps/assemble.py`.
Run `python3 verif/bench_divider.py` to reproduce the cycle/stall comparison
against the recorded baseline in `baseline_cycles.json`. Add `--csv results.csv`
to save a table for the report. The script requires each program to pass before
it prints its metrics; the baseline numbers refer to commit `806b3e7` and are
not remeasured by the script.
`verif/tests/c_examples/power_two_division.c` is a separate C program that
passes through the C compiler and executes DIVU, REMU, DIV, and REM on the core.
Its volatile divisors keep those instructions in the generated program. Run it
with `python3 verif/run_c.py verif/tests/c_examples/power_two_division.c`.

## Verification done
- Testbench: 16,294 cases at 32 bits per setting, all 528 (dividend length, divisor length) pairs hit, exact result AND exact latency checked on every case, including the new power-of-two latency. Protocol checks cover a one-clock done pulse, ready low while done, a held request, back-to-back requests, reset mid-operation, and non-divide funct3 ignored.
- Processor programs: the 10 RV32M pipeline programs and all four divider applications pass with the fast path; both the existing C division example and the new power-of-two C program pass. The earlier full integration checkout also passed 13 legacy pipeline programs, 38 RV32I instruction benchmarks, and two sample benchmarks. The five focused divider, multiplier, M-control, pipeline-control, and hazard/forwarding testbenches passed before this fast path.
- Exhaustive: the updated design passed 270,182 total cases at WIDTH=8 and STEPS=2, including every operand pair for all four operations (262,144 pairs) and the directed/protocol cases, with 0 errors. The earlier design passed this sweep for STEPS 1, 2, 3, and 4.
- Mutation gate: 33 of 34 broken versions caught. The survivor ("clz of zero wrong") is equivalent: the zero case is only reached when the dividend is 0, which always takes the quick exit.
- The old divider also passes this testbench's result checks (independent reference agrees).
- Verilator `-Wall` reports an existing `UNUSEDPARAM` warning from `constants.svh` when linting the divider alone.

## Estimated (Yosys + abc, NOT static timing): treat differences of a few percent as noise
| Core variant | Area (um^2) | abc delay (ps) |
|---|---|---|
| old divider (earlier run, same flow) | 503,088 | 6,363 |
| STEPS=1 | 509,022 | 5,953 |
| STEPS=2 | 511,612 | 6,058 |
| STEPS=3 | 515,401 | 6,109 |
| STEPS=4 | 514,352 | 8,108 |

Divider alone: old 11,300 um^2 / 2.55 ns; STEPS=1 17,141 / 5.41; STEPS=2 20,408 / 5.30; STEPS=3 23,807 / 5.88; STEPS=4 25,016 / 8.13.

Reading: STEPS 1 to 3 do not visibly change the core's estimated critical path; STEPS=4 does (divider becomes critical). STEPS=3 saves under 2% more cycles than STEPS=2 for more area, so STEPS=2 is the default.

For the power-of-two change, a same-flow local Yosys/sky130 comparison of the
full core mapped area was 472,190.368 before and 474,600.179 um^2 after
(+2,409.811 um^2, about +0.51%). The standalone divider was 15,706.314 before
and 18,056.067 um^2 after in that flow. A local ABC path estimate for the
divider increased from about 9.19 to 9.42 ns. These are comparison estimates,
not the course static-timing results or a verified clock period. The school
`synthesis.ys` and `sta` flow remains the source for the final area, clock, and
critical-path screenshots.

## Not done / still to check
- Run your real flow (`synthesis.ys`, with yosys-slang) and `sta` on the EA machine; my numbers used Yosys's own Verilog reader and abc's estimate. This gives the Stage 2 vs latest screenshots.
- Review reset style across the full design against the Stage 4 rubric. The divider and several existing core modules currently use synchronous reset.
- Capture a short screenshot or excerpt from the program-level trace (`make -C verif sim TEST_DIR=divider_apps TEST=power-two-scale TRACE_MDU=1`). It exposes the SETUP-to-FINISH fast path, core stall, done, and result. The corresponding VCD is under `verif/Sim/`.
- The testbench `STEPS` parameter must equal the divider's default (both 2). Change both together.
- Multiplier (35 cycles) untouched. Other design-review items include the long process in `mul_iter.sv` and the remaining reset-style mix across the core.
- The Gantt/competition scoring is still unknown, so I did not go beyond STEPS=2 tuning.

## Interview notes
- Invariant: before each step, remainder < 2 x (shifted divisor). That is why the quotient is exact with no fix-up.
- Why not Newton-Raphson/Goldschmidt: they need about 7 to 8 dependent multiplies; on the 35-cycle multiplier that is slower than the old divider, and a fast multiplier is large and slow (about 54.7k um^2, 5.3 ns when I synthesized one).
- Why not radix-4 SRT: its benefit is clock speed, which is not limited by the divider here; it adds a digit table and carry-save logic to verify.
- Honest worst case: 20 clocks at STEPS=2 for a difficult non-power-of-two
  divisor such as unsigned 0xFFFFFFFF / 3, against 35 clocks for the original
  fixed-step divider. Division by 1 now takes the 4-clock power-of-two path.
- Related published work: Quick-radix-4 variable-latency divider (FCCM 2019 / ACM TRETS 2022); Angioli et al., IEEE Trans. Computers 2024 (dynamic iteration skipping).
