# Final Stage 4 critical path traced to RTL

This is the **post-decoder** full-core Sky130/OpenSTA run in
`/tmp/eecs4201-memory-compare.o7rCp4/candidate` on the EECS lab machine.
The synthesis experiment fixed that candidate at commit `12bd69a`. The
startpoint, endpoint, and path numbers below were read from that run's
`synth.v` and `synthesis.log`, not inferred from the summary screenshot. A
[terminal excerpt](final-critical-path-evidence.txt) preserves the reported
cell ports and timing steps in the repository.

| Timing endpoint | Mapped instance | Synthesized net or register | RTL location |
| --- | --- | --- | --- |
| Launch `Q` | `_117962_`, `dfxtp_1` | `mem_wb_rd[1]` | `code/rv_core.sv`, MEM/WB register, line 474 in the synthesized revision |
| Capture `D` | `_107781_`, `edfxtp_1` | `memory1.ram.data_i[21]`; flop `Q` is `memory1.ram.main_memory[0][21]` | `code/main_memory.sv`, word 0 byte lane 2 write |

The source-level route is:

```text
MEM/WB destination register mem_wb_rd[1]
  → store-data forwarding comparison against ex_mem_rs2
  → m_store_data mux (wb_data or ex_mem_store_data)
  → memory1.mem_con write_data / wdata_o
  → memory1.ram.data_i[21]
  → memory word 0, bit 21, D input
```

The comparison and mux are the `m_store_data` assignment in
[`rv_core.sv`](../../../code/rv_core.sv). The processor passes that signal to
`memory1.data_i`; [`memory_controller.sv`](../../../code/memory_controller.sv)
selects/replicates bytes for store width; [`main_memory.sv`](../../../code/main_memory.sv)
writes the selected byte lane. This is a **store-data forwarding path**, not
the old memory write-enable path and not a divider-internal path. The
OpenSTA endpoint is the memory flop's **D** input, not its **DE** (enable).

| OpenSTA quantity | Reported value |
| --- | ---: |
| Launch clock-to-Q | 0.71 ns |
| Data arrival at capture D | 19.87 ns |
| Capture setup time | 2.19 ns |
| Required arrival at 10 ns target | 7.81 ns |
| Worst negative slack | −12.07 ns |
| Minimum clock period | 22.07 ns |
| Estimated maximum frequency | 45.31 MHz |

The largest individual cell increments in the path report are 9.49 ns at
`_106411_/Y` (`nor2_1`), 2.54 ns at `_106490_/Y` (`o21ai_0`), and 5.33 ns at
`_106491_/Y` (`nand2_1`). The excerpt does not include fanout, capacitance,
or slew, so it does not establish *why* those mapped cells are slow. The
19.87 ns arrival plus about 2.19 ns setup explains the approximately
22.07 ns minimum period; rounding in the printed path accounts for the
0.01 ns difference. At a 10 ns target, the path fails setup by 12.07 ns.

To recheck this mapping on the same lab machine:

```sh
cd /tmp/eecs4201-memory-compare.o7rCp4/candidate
grep -n -B 4 -A 8 -F ' _117962_ (' synth.v
grep -n -B 4 -A 8 -F ' _107781_ (' synth.v
sed -n '/Startpoint: _117962_/,/slack (VIOLATED)/p' synthesis.log | head -n 100
```

The original 79.02 ns path launched at `ex_mem_result[31]` and ended at a
memory write-enable input. Explicit word write selection removed that
high-fanout bottleneck. The slowest remaining mapped path now follows the
forwarded store data. This timing estimate describes synthesized cells; it
is not a placed-and-routed chip measurement.
