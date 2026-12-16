# Divider application tests

These six small RV32IM programs check the divider in a working processor,
including branches, data dependencies, stalls, and register writeback.

- `paired-division`: checks quotient and remainder for the same operands,
  signed inputs, and a changed operand pair. It exercises result reuse and
  cache replacement.
- `exact-division`: checks several exact multiples of 3 and a near-multiple.
  It exercises the early zero-remainder exit and guards against a false exit.
- `prime-check`: trial division identifies 29 as prime and 35 as composite,
  finding its factor 5. It repeatedly uses `REMU` in two loops.
- `scale-average`: calculates 73 / 5 as quotient 14, remainder 3, and rounded
  average 15; it also checks signed fixed-point scaling -1234 / 10 as quotient
  -123, remainder -4.
- `gcd-euclid`: Euclid's algorithm computes gcd(48, 18) = 6 and
  gcd(1071, 462) = 21. Each remainder feeds the next iteration.
- `power-two-scale`: checks `DIVU`, `REMU`, `DIV`, and `REM` with divisors
  1, 8, and 512, including a negative dividend. It exposes the fast path
  for powers of two while checking the exact architectural answers.

Each program sets x1 to 1 only after every expected result is checked. The
existing `top_tb` reports a pass if x1 is 1 when `ecall` completes.

Regenerate the `.x` images after editing the readable `.txt` programs:

```sh
python3 verif/tests/divider_apps/assemble.py
```

Run all six from the repository root (requires Verilator):

```sh
make sim TEST_DIR=divider_apps -C verif
```

For an individual test, add `TEST=paired-division`, `TEST=exact-division`,
`TEST=power-two-scale`, `TEST=prime-check`, `TEST=scale-average`, or
`TEST=gcd-euclid` to the command.

The [test strategy diagram](../../waveform_demos/divider-test-strategy.svg)
explains the direct divider testbench. The
[program test diagram](../../waveform_demos/divider-program-tests.svg) maps
these six programs to the architectural feature each tests.
