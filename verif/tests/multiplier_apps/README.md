# Multiplier tests

Four RV32IM programs that test `mul_iter` and `muldiv_unit` inside the full pipeline:

- `matmul-3x3`: 3x3 signed matrix multiply (`C = A * B`) using loads, stores, nested loops, and `mul`.
- `fibonacci-matrix`: computes `F(10) = 55`, `F(15) = 610`, and `F(20) = 6765` using 2x2 matrix multiply.
- `mul-edge-64bit`: checks `mul`, `mulh`, `mulhsu`, and `mulhu` on `INT_MIN`, `INT_MAX`, `-1`, and `0`, plus a polynomial calculation.
- `factorial-dot`: computes `12! = 479,001,600` and a 6-element signed dot product.

Each program puts `1` in `x1` if all checks pass and then runs `ecall`.

Rebuild `.x` files after editing any `.txt` file:

```sh
python3 verif/tests/multiplier_apps/assemble.py
```

Run all four:

```sh
make sim TEST_DIR=multiplier_apps -C verif
```
