# Divider upgrade: results and how to use

## What changed
| File | Change |
|---|---|
| `code/div_rem_unit.sv` | New variable-latency restoring divider (`WIDTH`=32, `STEPS`=2 quotient bits per clock). It chains two binary compare/subtract steps per clock; it is not an SRT divider. Same ports as before. Synchronous reset. |
| `code/constants.svh` | Three added macros for the divide funct3 bits. Nothing removed. |
| `code/fetch.sv` | Removed the `pc = BASEADDR` initial value (rubric: not synthesizable). Reset already sets `pc`. |
| `verif/div_rem_unit_tb.sv` | New self-checking testbench (replaces the old one). Fails with a non-zero exit so CI catches errors. |
| `verif/mutate_div.py` | Mutation gate: breaks the RTL 34 ways, testbench must notice. Requires `iverilog` and `vvp`. |

The RTL and verification changes are recorded in separate commits. The original Sarthak RV32M development commits are preserved in the integration history; the older unused divider wrapper modules are omitted from the final tree.

## How it works (one paragraph)
Slide the divisor left so its top bit sits under the dividend's top bit (leading-zero counts), then do shift-subtract steps, `STEPS` per clock. Before every step the remainder is less than twice the shifted divisor, so one compare per step is exact and no correction is needed. Quick exits: divide by zero or overflow (2 clocks), dividend smaller than divisor (3 clocks). Otherwise 4 + ceil((s+1)/STEPS) clocks, where s = clz(divisor) - clz(dividend).

## Measured: cycles on the real core (Verilator, all tests PASS)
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

## Verification done
- Testbench: 16,294 cases at 32 bits per setting, all 528 (dividend length, divisor length) pairs hit, exact result AND exact latency checked on every case, plus protocol checks (one-clock done pulse, ready low while done, held request does not launch twice, back-to-back requests, reset mid-operation, non-divide funct3 ignored).
- Processor programs: 13 legacy pipeline programs, 10 RV32M pipeline programs, three divider applications, one generated C division program, 38 RV32I instruction benchmarks, and two sample benchmarks passed in the local integration checkout. The five focused divider, multiplier, M-control, pipeline-control, and hazard/forwarding testbenches passed.
- Exhaustive: every operand pair for all four operations at WIDTH=8 (262,144 cases) for STEPS 1, 2, 3, 4: 0 errors.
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

## Not done / still to check
- Run your real flow (`synthesis.ys`, with yosys-slang) and `sta` on the EA machine; my numbers used Yosys's own Verilog reader and abc's estimate. This gives the Stage 2 vs latest screenshots.
- Review reset style across the full design against the Stage 4 rubric. The divider and several existing core modules currently use synchronous reset.
- Capture a short screenshot or excerpt from the program-level trace (`make -C verif sim TEST_DIR=divider_apps TEST=scale-average TRACE_MDU=1`). It exposes alignment, remaining steps, partial remainder, quotient, core stall, done, and result. The corresponding VCD is under `verif/Sim/`.
- The testbench `STEPS` parameter must equal the divider's default (both 2). Change both together.
- Multiplier (35 cycles) untouched. Other design-review items include the long process in `mul_iter.sv` and the remaining reset-style mix across the core.
- The Gantt/competition scoring is still unknown, so I did not go beyond STEPS=2 tuning.

## Interview notes
- Invariant: before each step, remainder < 2 x (shifted divisor). That is why the quotient is exact with no fix-up.
- Why not Newton-Raphson/Goldschmidt: they need about 7 to 8 dependent multiplies; on the 35-cycle multiplier that is slower than the old divider, and a fast multiplier is large and slow (about 54.7k um^2, 5.3 ns when I synthesized one).
- Why not radix-4 SRT: its benefit is clock speed, which is not limited by the divider here; it adds a digit table and carry-save logic to verify.
- Honest worst case: 20 clocks at STEPS=2 (0xFFFFFFFF / 1), against 35 before.
- Related published work: Quick-radix-4 variable-latency divider (FCCM 2019 / ACM TRETS 2022); Angioli et al., IEEE Trans. Computers 2024 (dynamic iteration skipping).
