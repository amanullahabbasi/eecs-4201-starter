# Divider upgrade: design, evidence, and viva guide

## Scope and starting point

The baseline is `main` at `adf6d0e`, before this upgrade. It already has a
variable-latency restoring divider in `code/div_rem_unit.sv`: SETUP aligns the
divisor using leading-zero counts, RUN makes two quotient decisions per clock,
FINISH restores signs, and DONE reports the result. Division by zero, signed
overflow, a smaller dividend, and a power-of-two divisor have existing short
paths. None of those algorithms or paths was replaced.

This branch adds only (1) a one-entry quotient/remainder result buffer, (2)
early completion of exact divisions, and (3) a result-acceptance handshake.
The files changed for the architecture are `code/div_rem_unit.sv` and
`code/muldiv_unit.sv`. `verif/div_rem_unit_tb.sv` was extended,
`verif/muldiv_handshake_tb.sv` was added, and two application programs were
added under `verif/tests/divider_apps/`. The assembler for those programs gained
`lui` encoding. No other processor RTL was changed.

## Where this hardware sits

The processor has fetch, decode, execute, memory, and writeback stages.
Decode identifies the RISC-V M instruction. Forwarding chooses the actual
values of `rs1` and `rs2`. The wrapper `muldiv_unit` sends a request to either
`mul_iter` or `div_rem_unit` in execute. The core holds the relevant pipeline
stage until the wrapper reports `done_o`. When the answer can enter the next
pipeline register, the core asserts `accept_i`. The answer then follows the
ordinary writeback and forwarding paths.

```text
decode + forwarded rs1/rs2
            |
            v
     muldiv_unit wrapper -- selects multiplier or divider
            |                  |
            v                  v
        mul_iter         div_rem_unit
                              |
                   one-entry quotient/remainder buffer
            |                  |
            +-------- result --+ --> pipeline register --> writeback
                     done/accept handshake
```

There is one processor core and one divider instance. The result buffer is
inside that divider. It is not a general CPU cache or a queue of operations.

## 1. One-entry result buffer

**Why:** Programs often compute quotient and remainder for the same operands.
One division naturally produces both answers, but the baseline discarded the
unrequested one. Repeating the division wasted execute-stage cycles.

**Key:** the original 32-bit dividend, original 32-bit divisor, and signedness.
The quotient-versus-remainder choice is deliberately absent from the key, so
`DIV` can feed `REM`, and `DIVU` can feed `REMU`. Signed and unsigned operations
must have different keys because their answers can differ for the same bit
patterns.

**Value:** both sign-corrected 32-bit answers. A completed miss replaces the
single entry. A matching request returns the selected answer from a registered
result in two clocks, without SETUP or RUN. Reset invalidates the entry.
Special cases and existing fast paths also populate the entry. A new operand
pair misses and computes normally. The buffer does not speculate or affect
architectural results.

Example: `DIVU 1000,7` computes quotient 142 and remainder 6. A following
`REMU 1000,7` selects the stored remainder. A request with `1001,7`, or a
signed `DIV 1000,7`, is a miss.

## 2. Exact-division early completion

**Why:** The baseline continued through lower quotient positions even after
the partial remainder was zero. If a positive divisor no longer fits into
zero, every remaining quotient decision must be zero.

RUN still performs its existing two compare/subtract decisions in one clock.
After that group, if the partial remainder is zero and more positions remain,
the unit shifts the partial quotient left by the number of unprocessed
positions. This appends the known zero bits, sets the remaining-step count to
zero, and proceeds to FINISH. It never claims an early exit merely because
the final scheduled group completed.

Whiteboard example: `12 / 3`. SETUP aligns 3 to 12, with three quotient
positions to decide. In the first RUN clock the decisions for 12 and 6 are
`1,0`: subtracting 12 leaves remainder 0 and partial quotient `10` in binary.
The last position is necessarily 0, so shifting `10` left once gives `100`
(decimal 4). FINISH reports quotient 4 or remainder 0. This is an exact exit;
the power-of-two shortcut does not apply because the divisor is 3.

The same logic works for signed operations because RUN divides unsigned
magnitudes. FINISH then restores the quotient sign from the operand signs and
the remainder sign from the dividend. Division by zero and signed overflow
still use RISC-V's defined results; the divider does not raise an exception.

## 3. Result acceptance handshake

`start_i && ready_o` accepts a request. The wrapper records which engine owns
it and cannot accept a second request while it is busy. `done_o` means the
registered result is valid. `accept_i` means the downstream pipeline actually
took that result. DONE and its result now remain stable while `accept_i=0`.
After a clock with `done_o && accept_i`, the divider returns to IDLE. The
wrapper forwards the acceptance to the active engine only; the multiplier
already followed this convention. This fixes possible loss of a divider
answer if the downstream pipeline is blocked.

Normal processor execution accepts the answer immediately, so the handshake
does not add a cycle to the application benchmarks. It changes behavior only
under backpressure. Reset cancels an outstanding operation.

## Measured comparison

All full-core area and ABC timing numbers below used the same Yosys 0.71+220
binary, `synthesis/synthesis.ys` command sequence, `sky130nm.lib`, and ABC
mapping script. The unavailable `sta` invocation was omitted identically in
both runs. The baseline was frozen before RTL edits. These are mapped-core
estimates, including the processor and memory logic, not divider-only area.

| Build | Mapped area (library units) | Sequential area | ABC delay estimate (ns) |
| --- | ---: | ---: | ---: |
| Baseline `adf6d0e` | 518,175.72 | 295,783.68 | 7.725 |
| Result buffer `31d2c1a` | 525,740.48 | 298,386.18 | 8.018 |
| Buffer + exact exit `eebe2fa` | 528,371.75 | 298,386.18 | 8.123 |
| Combined design `4bca060` | 529,484.07 | 298,386.18 | 7.971 |

The combined design adds 11,308.35 area units (2.18%) and increases the ABC
delay estimate by 0.246 ns (3.18%) relative to baseline. ABC's `stime` result
is a combinational mapping estimate with `WireLoad = none`; it is **not** an
OpenSTA minimum clock period, WNS, or a proven maximum frequency. The tool
available on this Mac did not include `sta` during that earlier experiment.
A later full-core [EECS lab OpenSTA result](synthesis/comparison/README.md)
reports 22.07 ns for the final Stage 4 build. Its
[critical path](synthesis/experiments/memory_write_decode/final-critical-path.md)
runs from `mem_wb_rd[1]` through store-data forwarding to a memory data
flop. Do not use 7.971 ns
to claim that the core meets 100 MHz.
The small mapped-delay changes between intermediate builds can result from
ABC remapping; they do not prove that the handshake itself improved timing.

The six divider application programs were simulated with the same Verilator
5.052 settings before the changes, after the buffer, and after the exact exit.
The final handshake leaves their cycle counts unchanged.

| Program | Baseline cycles | Buffer cycles | Final cycles | What it exercises |
| --- | ---: | ---: | ---: | --- |
| `exact-division` | 119 | 119 | 73 | Distinct exact divisions by 3; isolates early exit |
| `paired-division` | 118 | 82 | 82 | DIV/REM pairs, signedness, replacement; isolates reuse |
| `power-two-scale` | 65 | 57 | 57 | Existing power-of-two path plus reuse |
| `scale-average` | 60 | 49 | 49 | Quotient/remainder reuse in a short application |
| `gcd-euclid` | 95 | 95 | 95 | Different operand pairs and dependent remainder loops |
| `prime-check` | 362 | 362 | 362 | Repeated division, mostly different operand pairs |

The exact program saved 46 cycles (38.7%); the paired program saved 36 cycles
(30.5%). The unchanged GCD and prime programs show that this optimization is
workload dependent. For programs without useful hits or exact exits, the
slightly higher mapped delay and area are costs. We kept the changes because
they preserve correctness, provide a large benefit for representative
quotient/remainder and exact-division workloads, and make result delivery
safe under backpressure. No claim of universal speedup is made.

## Verification and how to reproduce it

The divider testbench passed **16,303** 32-bit cases with zero errors and
528/528 operand-length combinations. It compares results with an independent
`/` and `%` reference plus RISC-V special-case rules. It checks cache hits,
misses, signedness, replacement, exact-exit latency, reset, invalid operation
selection, and a held result. The new wrapper testbench passed **33** checks
while holding both multiply and divide results under backpressure. The other
control, hazard, and multiplier testbenches passed. Full processor regression
passed **35/35** project/application programs and **38/38** official RV32I
instruction programs. The divider testbench also passed with `STEPS=1`,
`STEPS=3`, and `STEPS=4`; the processor still uses the original `STEPS=2`.

From the project root:

```sh
make -C verif tb-div_rem_unit_tb VERILATOR='verilator -Wno-fatal'
make -C verif tb-muldiv_handshake_tb VERILATOR='verilator -Wno-fatal'
make -C verif tb-mul_iter_tb VERILATOR='verilator -Wno-fatal'
make -C verif tb-m_control_tb VERILATOR='verilator -Wno-fatal'
make -C verif tb-hazard_forwarding_stall_tb VERILATOR='verilator -Wno-fatal'
make -C verif sim TEST_DIR=divider_apps VERILATOR='verilator -Wno-fatal'
make -C verif sim TEST_DIR=m-pipeline_tests VERILATOR='verilator -Wno-fatal'
make -C verif sim TEST_DIR=insn-bmarks VERILATOR='verilator -Wno-fatal'
```

The last three commands compile per program and may take several minutes.
For synthesis on a machine with Yosys slang and OpenSTA installed, run the
existing course script unchanged: `yosys -s synthesis/synthesis.ys` from the
project root. To reproduce the table above on a machine without OpenSTA,
remove only its final `exec ... sta ...` line from a copy of that script, then
run the copy for each frozen revision with identical library and tool versions.

For a live divider demo, run an application with `TRACE_MDU=1`, for example:

```sh
make -C verif sim TEST_DIR=divider_apps TEST=exact-division TRACE_MDU=1 VERILATOR='verilator -Wno-fatal'
```

The trace prints the request operands, divider state, aligned divisor,
remaining decisions, partial remainder, quotient, stall, done, and result.
Point to a RUN cycle where the remainder becomes zero, then the transition to
FINISH and DONE. For the buffer demo, use `paired-division` and point to the
second operation completing without SETUP/RUN. The `muldiv_handshake_tb` VCD
shows `done_o` and `result_o` held while `accept_i=0`.

For example, the first `exact-division` trace shows `0x00300000 / 3` in RUN
with 21 decisions remaining. One RUN clock later it is already in FINISH with
zero remainder and zero decisions remaining, then DONE reports `0x00100000`.

## Questions to be ready for

- **Why is signedness in the key?** The same 32-bit pattern can mean different
  signed and unsigned numbers; quotient and remainder can therefore differ.
- **Why is quotient/rem selection absent?** A single division computes both.
  Reusing the other answer is the point of this buffer.
- **Why only one entry?** It limits registers and comparison logic. A larger
  cache needs replacement policy and more area; no measured need justified it.
- **When is early exit safe?** Only after an entire RUN group has processed its
  scheduled positions and the partial remainder is zero. All lower quotient
  decisions are then zero, so they can be appended in one shift.
- **What does `done_o` mean?** The registered result is valid. It remains valid
  until the downstream stage asserts `accept_i` on a clock edge.
- **Does divide by zero trap?** No. RV32M specifies all-one quotient and
  dividend remainder. Signed most-negative divided by minus one yields the
  most-negative quotient and zero remainder.
- **Why retain a design with higher area/delay?** The buffer and exact exit
  reduce observed program cycles substantially for relevant workloads, while
  the handshake prevents an answer from being dropped under backpressure.
  Correctness and full-core regression passed. A course-tool STA run is still
  needed before making any clock-frequency claim.
