# Stage 4 and Stage 5 meeting guide

This guide maps the final checked-in RV32IM core to the supplied marking
rubrics and professor's oral-demo instructions. Use source code and measured
reports as evidence. The meeting is oral: use the circuit diagrams and live
simulation rather than a slide presentation.

## Five-minute design explanation

1. Draw the [five-stage core](verif/waveform_demos/rv32im-lecture-schematic.svg):
   fetch, decode, execute, memory, writeback. Point out the IF/ID, ID/EX,
   EX/MEM and MEM/WB registers. `code/rv_core.sv` wires them together.
2. Decode the eight RV32M instructions in `code/control.sv`. Forwarded
   operands enter `code/muldiv_unit.sv` from execute. The wrapper sends a
   request to `mul_iter.sv` or `div_rem_unit.sv` and remembers which owns it.
3. The [divider datapath](verif/waveform_demos/divider-hardware-datapath.svg)
   aligns operands by their leading bits, then makes two compare/subtract
   quotient decisions per RUN clock. It keeps the partial remainder, quotient,
   shifted divisor, and steps left in registers. Zero-divisor/overflow,
   smaller dividend, and power-of-two divisor have defined shorter paths.
   Exact division can stop when its remainder becomes zero. A one-entry
   buffer keeps quotient **and** remainder for the last operand pair, so
   the matching paired instruction can reuse the result.
4. `ready_o && start_i` accepts a request. `busy_o` shows the unit is active.
   `done_o` means `result_o` is valid and stays valid until `accept_i`.
   `rv_core.sv` stalls the execute instruction while `x_mdusel && !mdu_done`;
   it accepts the answer only when EX/MEM can take it. This avoids duplicate
   starts and losing an answer during a stall.
5. Show [tests](verif/waveform_demos/divider-test-strategy.svg),
   [waveform](verif/waveform_demos/paired-division.vcd), and
   [synthesis comparison](synthesis/comparison/stage2-vs-stage4.svg).

## Where to open the code

| Question | Files and signal to explain |
| --- | --- |
| How is DIV/REM selected? | `code/control.sv`, `code/constants.svh`, `code/rv_core.sv` (`x_mdusel`, `funct3`) |
| What computes multiply/divide? | `code/muldiv_unit.sv` (`active_is_div`, `take_request`, `send_result`), `code/mul_iter.sv`, `code/div_rem_unit.sv` |
| What tells division to stop? | `code/div_rem_unit.sv`: `left_q` counts remaining decisions; `leave_run` and `exact_done` exit RUN; the state machine enters FINISH then DONE. `done_o` is high in DONE. |
| What is returned? | `result_o` holds the requested quotient for DIV/DIVU or remainder for REM/REMU. The buffer holds both for operand-pair reuse. |
| Why does the pipeline stall? | `code/rv_core.sv` (`mdu_stall`, `mdu_accept`), `code/stall_flush_logic.sv` (PC and pipeline enables), `code/muldiv_unit.sv` (`done_o`, `accept_i`) |
| What changed timing? | `code/main_memory.sv`: explicit write selection for 256 synthesis words reduced a high-fanout memory write path. The larger simulation memory uses indexed writes. |

The divider implements RISC-V's defined DIV/DIVU/REM/REMU results for a zero
divisor and signed overflow. These operations do **not** raise a trap here.
For signed overflow, `−2^31 / −1` returns quotient `−2^31` and remainder
zero. C expressions for those cases are undefined; demonstrate them with
the direct divider test, not the C runner.

## Verification to show

| Level | Purpose | Command |
| --- | --- | --- |
| Divider unit | Directed arithmetic, random pairs, operand lengths, exact exit, reuse, reset, handshake | `make -C verif tb-div_rem_unit_tb VERILATOR='verilator -Wno-fatal'` |
| Wrapper handshake | Result held until receiver accepts it | `make -C verif tb-muldiv_handshake_tb VERILATOR='verilator -Wno-fatal'` |
| Multiplier unit | Low/high product and signed variants | `make -C verif tb-mul_iter_tb VERILATOR='verilator -Wno-fatal'` |
| Memory | 256-word synthesized path and larger simulation path; masked and invalid writes | `make -C verif tb-memory_write_decode_tb VERILATOR='verilator -Wno-fatal'` |
| Pipeline | Multiply/divide integration, hazards, forwarding, stalls | `make -C verif sim TEST_DIR=m-pipeline_tests VERILATOR='verilator -Wno-fatal'` |
| Applications | Six divider and four multiplier programs | `make -C verif sim TEST_DIR=divider_apps VERILATOR='verilator -Wno-fatal'` then `make -C verif sim TEST_DIR=multiplier_apps VERILATOR='verilator -Wno-fatal'` |
| New C source | Compile freestanding RV32IM C and run on the processor | `python3 verif/run_c.py /path/to/program.c --expected 1` |

For a fast live number test:

```sh
make -C verif tb-div_rem_live_tb 'TB_ARGS=+OP=DIV +A=1000 +B=7' 'VERILATOR=verilator -Wno-fatal'
```

For a processor waveform and text trace:

```sh
make -C verif sim TEST_DIR=divider_apps TEST=paired-division TRACE_MDU=1 'VERILATOR=verilator -Wno-fatal'
gtkwave verif/Sim/paired-division.vcd verif/waveform_demos/divider-demo.gtkw
```

The pre-recorded [divider](verif/waveform_demos/paired-division.vcd) and
[multiplier](verif/waveform_demos/mul-high.vcd) VCDs, their `.gtkw` layouts,
and readable traces are in `verif/waveform_demos/`. They remain usable if
the live C++ compiler or display fails. The course simulator and VCD are
the actual hardware evidence; the SVGs are explanatory drawings.

## Synthesis answer

The [submitted Stage 2 report](synthesis/Stage%202%20Synthesis%20and%20Timing%20Report.pdf)
shows 463,774.7968 µm² mapped area and a 22.32 ns minimum period. The
[final Stage 4 lab run](synthesis/experiments/memory_write_decode/README.md)
shows 517,577.6480 µm² and 22.07 ns. Added RV32M arithmetic and registers
explain the larger *whole-core* area, but the report does not quantify each
unit's individual contribution. The earlier Stage 4 build had a 79.02 ns
path caused by a 2,053-fanout memory write control network; explicit word
write selects brought the reported period down to 22.07 ns using the same
lab flow. Neither Stage 2 nor Stage 4 satisfies the 10 ns target. Stage 4
WNS is −12.07 ns and TNS is −34,457.05 ns at that target. The current
critical path is [traced](synthesis/experiments/memory_write_decode/final-critical-path.md)
from `mem_wb_rd[1]` through store-data forwarding to memory word 0 bit 21.

Avoid calling the older STEPS sweep's ABC delay an OpenSTA clock period.
Avoid attributing the full-core period or area to the divider alone.
Stage 4 sequential/combinational area was not preserved in the screenshot.

## Rubric evidence and open items

- **Stage 4 code structure:** `code/*.sv` uses synthesizable combinational
  assignments and `always_comb`/`always_ff`; the full core lints without
  inferred latch errors. Constants are centralized in `constants.svh`.
  Program loading in `main_memory.sv` is simulation-only under
  `ifndef SYNTHESIS`. The existing design uses synchronous reset, so do not
  claim the rubric's top-row asynchronous-reset criterion is met.
- **Stage 4 testbench design:** the self-checking divider test covers trivial,
  boundary, random, invalid-request, reset, and timing/handshake cases;
  processor applications check behavior across the pipeline. GitHub CI also
  runs the C examples and both memory configurations after these updates.
- **Stage 4 code revisioning and contributions:** main has an incremental
  commit and PR history. Use `git log --oneline --all --graph` and
  `git shortlog -sne main` in the meeting; explain your own commits, and let
  each teammate explain theirs. Team delegation and morale are assessed in
  the meeting and cannot be established by an RTL file.
- **Stage 5 oral/presentation:** rehearse the five-minute explanation, then
  be ready to derive `1000 = 7 × 142 + 6` and answer questions on each state,
  mux, register, control signal, special case, test and timing trade-off.
  Stage 5 scores depend on the live explanation and demo, not merely on the
  presence of these files.

The remaining measurable limitation is the missed 10 ns target. The final
Stage 4 sequential/combinational split still requires the complete mapped
netlist or area report from the EECS lab.
