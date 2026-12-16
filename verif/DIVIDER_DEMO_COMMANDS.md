# Divider viva: commands from the repository root

![Divider demo routes and special cases](waveform_demos/divider-demo-flow.svg)

For the complete architectural walkthrough with operands, a 1000 ÷ 7 dry run,
the 50 ÷ 8 bit picture, and edge cases, open the
[master divider diagram](waveform_demos/divider-master.svg).

First, enter the `eecs-4201-starter` repository folder. These commands use the
checked-in `main` design. A green `TB PASS` or `Test Passed` indicates that the
corresponding check completed successfully.

## 1. Type two numbers and an RV32M operation

The new one-pair test drives `code/div_rem_unit.sv` directly, independently
computes the expected RV32M result, checks it, and confirms that `done_o`
holds until `accept_i` is asserted.

```sh
make -C verif tb-div_rem_live_tb 'TB_ARGS=+OP=DIV +A=50 +B=0' 'VERILATOR=verilator -Wno-fatal'
```

After the first build, reuse its binary for different numbers in seconds:

```sh
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIVU +A=50 +B=0
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=REM +A=50 +B=0
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=REMU +A=50 +B=0
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIV +A=-2147483648 +B=-1
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=REM +A=-2147483648 +B=-1
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIV +A=1000 +B=7
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIVU +A=2 +B=7
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIVU +A=384 +B=3
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIV +A=-1000 +B=7
verif/obj_dir_div_rem_live_tb/Vdiv_rem_live_tb +OP=DIVU +A=50 +B=8
```

Change `OP` to `DIV`, `DIVU`, `REM`, or `REMU`; change `A` and `B` to decimal
32-bit values. The printed clock count is **execute-stage occupancy from
request through result**, inclusive. This test starts a fresh divider for each
command, so use the paired-division application to show result reuse.

### Special-case answers

| Inputs | Operation | Decimal result |
| --- | --- | ---: |
| 50, 0 | DIV | −1 |
| 50, 0 | DIVU | 4,294,967,295 |
| 50, 0 | REM | 50 |
| 50, 0 | REMU | 50 |
| −2,147,483,648, −1 | DIV | −2,147,483,648 |
| −2,147,483,648, −1 | REM | 0 |

DIV and DIVU both return the 32-bit all-ones pattern on division by zero;
their signed and unsigned decimal interpretations differ. Signed overflow
applies to DIV and REM. These instructions return defined values rather than
raising a hardware trap in this implementation.

## 2. Run the complete divider unit testbench

```sh
make -C verif tb-div_rem_unit_tb 'VERILATOR=verilator -Wno-fatal'
```

It checks directed boundaries, random operands, all relevant operand-length
pairs, exact-division exit, quotient/remainder reuse, reset, and the result
acceptance handshake. Look for `errors=0` and `TB PASS`.

## 3. Run programs on the whole processor

Run one program:

```sh
make -C verif sim TEST_DIR=divider_apps TEST=paired-division 'VERILATOR=verilator -Wno-fatal'
```

Run all six divider applications:

```sh
make -C verif sim TEST_DIR=divider_apps 'VERILATOR=verilator -Wno-fatal'
```

Other names: `exact-division`, `gcd-euclid`, `prime-check`, `scale-average`,
`power-two-scale`. These `.x` programs exercise the whole pipeline. Look for
`Test Passed`, `Total Cycles`, `Stalls`, `Squashes`, and `Final CPI`.

## 4. Compile and run a new C program

```sh
python3 verif/run_c.py verif/tests/c_examples/division.c
python3 verif/run_c.py /path/to/professors_program.c --expected 1
```

The C file must define `int main(void)`. The default expected return value is
1. The runner compiles a freestanding RV32IM program, creates a `.x` image,
and runs the same whole-processor testbench. It needs RISC-V bare-metal GCC,
objcopy, objdump, Verilator, and a C++ compiler. C division by zero and signed
overflow are undefined C expressions: use the direct divider test above for
those architectural cases.

To show a waveform from the paired-division processor run:

```sh
make -C verif sim TEST_DIR=divider_apps TEST=paired-division TRACE_MDU=1 'VERILATOR=verilator -Wno-fatal'
gtkwave verif/Sim/paired-division.vcd verif/waveform_demos/divider-demo.gtkw
```

The saved GTKWave layout displays the numeric buses in decimal.
