# Separate RV32M waveforms for the Stage 4 demo

These are two **raw Verilator VCD recordings** from passing processor-level
programs. The `.gtkw` files select useful signals in GTKWave. The text traces
are readable summaries sampled from those same VCDs, not separate test results.

| Presenter | Program | Waveform | GTKWave layout | What to point out |
| --- | --- | --- | --- | --- |
| Sarthak: multiplier | `verif/tests/m-pipeline_tests/mul-high.x` | `mul-high.vcd` | `multiplier-demo.gtkw` | `CALCULATE` handles one 4-bit group each clock; `FINISH` selects/corrects the product; `RESULT` asserts done and the core accepts it. |
| Aman: divider | `verif/tests/divider_apps/paired-division.x` | `paired-division.vcd` | `divider-demo.gtkw` | `RUN` makes two quotient decisions per clock; `DONE` returns 1000 / 7 = 142. The next REMU of the same operands uses the cached remainder 6. |

Both programs printed `Test Passed` in the local simulation. These recordings
are examples to explain the hardware, not evidence that every benchmark passes.

## Open on the EECS lab machine

From a clone of the repository on `main`:

```sh
cd verif/waveform_demos
gtkwave mul-high.vcd multiplier-demo.gtkw
```

Close GTKWave, then open the divider:

```sh
gtkwave paired-division.vcd divider-demo.gtkw
```

Use the zoom controls to focus on multiplier cycles 3–13 or divider cycles
4–13. `multiplier-trace.txt` and `divider-trace.txt` give the same interval in
plain language. The numeric state values in GTKWave follow the enum order in
`code/mul_iter.sv` and `code/div_rem_unit.sv`, respectively.

## Regenerate after RTL changes

Run these at the repository root with a working Verilator C++ compiler:

```sh
make -C verif sim TEST_DIR=m-pipeline_tests TEST=mul-high VERILATOR='verilator -Wno-fatal'
make -C verif sim TEST_DIR=divider_apps TEST=paired-division TRACE_MDU=1 VERILATOR='verilator -Wno-fatal'
```

The fresh VCDs will be in `verif/Sim/`. Copy them here if you want to update the
committed demonstration recordings. On the EECS lab machine, existing VCDs can
be viewed without rebuilding the simulator.
