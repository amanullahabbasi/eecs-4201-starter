# EECS-4201-project

**Stage 4/5 meeting guide:** [STAGE4_STAGE5_READINESS.md](STAGE4_STAGE5_READINESS.md)
maps the design, tests, synthesis evidence, live commands, and remaining
limitations to the marking rubrics. The current full-core lab result is
517,577.6480 µm² mapped Sky130 area and a 22.07 ns OpenSTA minimum period;
see the [synthesis comparison](synthesis/comparison/README.md). The 10 ns
target is not met. The starter instructions in the latter half of this README
are historical course guidance.

This repository began with the YorkU EECS 4201 starter code. The current design is a five-stage, in-order RV32I core extended with the RV32M multiply and divide instructions. SystemVerilog describes the hardware; Verilator simulates it for verification.

## Current RV32M design

`code/rv_core.sv` connects fetch, decode, execute, memory, and writeback through pipeline registers. `code/control.sv` recognizes RV32M instructions, and the execute stage sends forwarded operands to `code/muldiv_unit.sv`, a wrapper that passes each instruction to `code/mul_iter.sv` or `code/div_rem_unit.sv`. The multiplier is radix-16 shift-and-add: it processes 4 multiplier bits per cycle, so a multiply takes 8 calculation cycles plus 1 to fix the sign. The divider aligns the operands and performs two compare/subtract quotient decisions per RUN cycle by default. Power-of-two divisors take an exact shift-and-mask path. `code/stall_flush_logic.sv` holds a multiply or divide instruction in execute until its result is ready; the completed result follows the ordinary writeback and forwarding paths.

The divider supports `DIV`, `DIVU`, `REM`, and `REMU`, including divide-by-zero and signed-overflow results. Its implementation and cycle-count rationale are documented in `DIVIDER_UPGRADE.md`.

Run focused and processor-level checks from the repository root:

```sh
make -C verif tb-div_rem_unit_tb
make -C verif tb-mul_iter_tb
make -C verif tb-m_control_tb
make -C verif sim TEST_DIR=m-pipeline_tests
make -C verif sim TEST_DIR=divider_apps
make -C verif sim TEST_DIR=pipeline_tests
make -C verif sim TEST_DIR=insn-bmarks
python3 verif/run_c.py verif/tests/c_examples/division.c --expected 1
```

The C runner needs a RISC-V bare-metal GCC toolchain. Its generated files stay under the ignored `verif/tests/generated_c/` directory. Full-core Stage 4 synthesis and timing were rerun on the EECS lab; [measured results and limits](synthesis/comparison/README.md) are checked in.

For a short program-level divider demonstration, run `make -C verif sim TEST_DIR=divider_apps TEST=power-two-scale TRACE_MDU=1`. The optional `DIV_TRACE` lines show the execute-stage instruction, divider state, aligned divisor, remaining steps, partial remainder, quotient, pipeline stall, done flag, and result. The test also saves a VCD waveform under `verif/Sim/`. Run `python3 verif/bench_divider.py` for a checked before/after cycle comparison on five programs.

## Quick commands

Run these from the top folder of the project.

Multiplier testbench:
```sh
make tb-mul_iter_tb -C verif/
```

Hazards, forwarding and stalls:
```sh
make tb-hazard_forwarding_stall_tb -C verif/
```

Control signals moving through the pipeline:
```sh
make tb-control_pipeline_tb -C verif/
```

Multiply programs on the full core (matrix multiply, Fibonacci, factorial and dot product, edge values):
```sh
make sim TEST_DIR=multiplier_apps -C verif/
```

Just one program:
```sh
make sim TEST_DIR=multiplier_apps TEST=matmul-3x3 -C verif/
```

Each program prints pass/fail, total cycles, stalls and CPI. A summary is saved in `verif/_results.txt`.

### Waveforms

Every run saves a waveform in `verif/Sim/`. Open one with Surfer (or GTKWave):
```sh
surfer verif/Sim/mul_iter_tb.vcd
```
```sh
surfer verif/Sim/matmul-3x3.vcd
```

For the multiplier, go to `mul_iter_tb` then `dut` and add `clk`, `start_i`, `state`, `total`, `done_o` and `accept_i`.

## Project structure
There are three main directories: `code`, `verif` and `synthesis`.
The `code` directory houses the main hardware logic design, the `verif` holds the build scripts and sample tests to verify and simulate your design, and the `synthesis` holds the synthesis scripts and cell library.

## Code structure
The following files are present in the `code` directory:
- `rv_core.sv`: This is the top level design that instantiates all the logic modules. The top level design is called `rv_core`
- `fetch.sv`: Implements the fetch stage logic
- `decode.sv`: Implements the decode stage logic
- `igen.sv`: Implements the immediate value generator logic
- `control.sv`: Implements the control path.
- `branch_control.sv`: Implements the branching control path
- `execute.sv`: Implements the execute stage (ALU implementation)
- `memory.sv`: Top level memory stage that instantiates `memory_controller` and `main_memory`
- `memory_controller.sv`: Implements the memory controller logic that interfaces with the main memory
- `main_memory.sv`: Implements the memory module
- `register_file.sv`: Implements the register file data path component
- `writeback.sv`: Implements the writeback stage
- `stall_flush_logic.sv`: Implements the stall and flush logic
- `muldiv_unit.sv`: Wrapper around the multiplier and divider
- `mul_iter.sv`: Radix-16 iterative RV32M multiplier
- `div_rem_unit.sv`: Variable-latency RV32M divider and remainder unit
- `forwarding_unit.sv`, `hazard_detection_unit.sv`, `control_pipeline.sv`: Pipeline forwarding, hazards, and control registers

## Synthesis
The course synthesis scripts map the complete core to Sky130 cells. On an EECS lab machine, enter the `librelane` shell, then from the repository root run `yosys -s synthesis/synthesis.ys`. See the [matched comparison](synthesis/experiments/memory_write_decode/README.md) for the completed run and reproducible commands.

## Getting started
Note that the below steps assume a linux environment with ModelSim or Verilator installed.

### Step 0: Setup your workstation
You will need a workstation (duh) to do the project. You may either use your personal computer or use one of the linux remote machines [EA machines](https://remotelab.eecs.yorku.ca/#/) provided by the department. We will use  [Verilator](https://verilator.org/) to build and simulate the design and use [gtkwave](https://gtkwave.sourceforge.net/) to view the VCD waveforms. Both of these are available on the EA machines.

The below steps have been tested on a EA linux machine provided by the department and on a personal linux workstation. If you would like to develop on a windows system, then you will have to develop your own scripts and methodologies to load and test your designs.

### Step 1: Get the starter code
------------------------------------

### Step 2: Check your environment
------------------------------------

Open a terminal and execute the following:
- `verilator --version` : This should return a string displaying the verilator version
- `gtkwave --version`: This should return a string displaying the gtkwave version

### Step 3: Compiling the code
------------------------------------
- In the current directory, invoke the following command to build your hardware model using verilator: `make compile-tb -C verif/`.
  This will compile your hardware design and output any syntax or hardware design bugs. Pay close attention to the errors.
  I recommend to use `make compile-tb WARN=1 -C verif/` and pay close attention to the warnings.

- Once the design is compiled, you can invoke the following command to run the sample testbench using `make tb-template_tb -C verif/`
- You can also run your design on a test benchmark by invoking the following command: `make run -C verif/ TEST_DIR=test-bmarks TEST=test1`.
  If you want to run all the benchmarks in a directory, do not include the `TEST` command line argument

## Step 4: Testing the code
------------------------------------
- You **must** write your own testbenches (TB) to test your design. A sample TB is available for you to extend in `verif/template_tb.sv`.
- I strongly suggest first checking your logic using custom TBs and corresponding waveforms using gtkwave and then running the sample benchmarks in `verif/tests`
- On running a benchmark in `verif/tests`, one of three outputs are possible:
     - `Test Passed`: Your design successfully passed the test
     - `Test Failed`: Your design failed the test
     - `Simulation TIMEOUT`: Your test took a long time to execute on the hardware

- For the `Test Failed` and `Simulation TIMEOUT` cases, you can open the waveforms located in the `Sim` directory using `gtkwave Sim/<name of .vcd file>`.

### Step 5: Submitting code to eclass
------------------------------------
- After you have verified your design, zip up the `code/` directory and submit on eclass.

### Acknowledgements
------------------------------------
Many thanks to the Fall 2025 students of EECS 4201 who caught bugs and suggested improvements to this project (Hussein, Salwan, Abdulbasit, Minhyeok, Areeba, Nitant, Anthony, Vikram, Steven, Cheuk, Clarence, Patrick, Dylan, Aadi, Paavan, Harman, Arnav, Salim, Salman, Manya, Artin, Yousif, Anagha, Kiet, Colin, Kaibin, Jackie, Quardin, Mavra, Kosy, Kanwarpartap, Paramkumar, Mateo, Taha, Sara, Abdullah, Ariana, and Erwin).

