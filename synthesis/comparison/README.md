# Synthesis evidence for the oral meeting

Open the [critical-path visual](critical-path-improvement.png) ([editable SVG](critical-path-improvement.svg))
for the controlled Stage 4 before/after decoder experiment. The
[Stage 2 versus Stage 4 diagram](stage2-vs-stage4.svg) and
[synthesis explanation](synthesis-explained.svg) show the **final** Stage 4
memory-decoder build. The [divider trade-off diagram](divider-architecture-tradeoffs.svg)
includes an older STEPS sweep based on ABC delay, not OpenSTA timing.

## Measured Stage 4 improvement

We changed the 256-word synthesis memory from a variable-indexed write to
explicit word write selects. In a controlled **full-processor** comparison,
the minimum clock period fell from **79.02 ns to 22.07 ns**: 56.95 ns shorter,
or a **72.07% reduction**. The estimated maximum frequency rose from
**12.66 MHz to 45.31 MHz** (about 3.58×). Mapped cell area also fell from
**526,763.9584 µm² to 517,577.6480 µm²**, a reduction of 9,186.3104 µm²
(1.74%). These results include the processor, multiplier, divider, and
memory logic; they are not a measurement of divider latency alone.

The old worst path started at `ex_mem_result[31]` and drove the memory
write-enable network; the launch signal had a reported fanout of 2,053.
After the write-select change, the worst path starts at `mem_wb_rd[1]`,
passes through store-data forwarding, and ends at the data input of memory
word 0, bit 21. The bottleneck therefore moved from memory write control
to store data. The [mapped RTL path trace](../experiments/memory_write_decode/final-critical-path.md)
shows the exact registers and signals.

At the same 10 ns target, worst negative slack improved from **−69.02 ns
to −12.07 ns**, and total negative slack improved from **−600,845.50 ns to
−34,457.05 ns**. **The final design still misses the 10 ns target.** These
are Sky130 mapped-cell OpenSTA estimates, with no placed-and-routed timing
claim. The comparison used fixed commits `e141cbf` and `12bd69a` and
identical Yosys, Slang, ABC, Sky130, and OpenSTA settings; see the
[experiment record](../experiments/memory_write_decode/README.md).

![Measured Stage 4 critical-path improvement](critical-path-improvement.png)

## Stage 2 context

| Full `rv_core` result | Submitted Stage 2 | Stage 4 before memory decoder | Final Stage 4 |
| --- | ---: | ---: | ---: |
| Mapped Sky130 cell area (µm²) | 463,774.7968 | 526,763.9584 | 517,577.6480 |
| Minimum clock period (ns) | 22.32 | 79.02 | 22.07 |
| Estimated maximum frequency (MHz) | 44.81 | 12.66 | 45.31 |
| WNS at 10 ns (ns) | −12.32 | −69.02 | −12.07 |
| TNS at 10 ns (ns) | −33,525.84 | −600,845.50 | −34,457.05 |
| Max-path startpoint | `_94409_` | `_118973_` | `_117962_` |
| Max-path endpoint | `_85199_` | `_109351_` | `_107781_` |

The final Stage 4 area is 53,802.8512 µm² (11.60%) above the submitted
Stage 2 report. Its reported minimum period is 0.25 ns shorter. **Both
reports fail the 10 ns target.** These are mapped-cell estimates, not
physical chip measurements. The [final path trace](../experiments/memory_write_decode/final-critical-path.md)
maps the launch to `mem_wb_rd[1]` and the capture to memory word 0 bit 21.

The submitted [Stage 2 PDF](../Stage%202%20Synthesis%20and%20Timing%20Report.pdf)
reports sequential-element area 287,615.8464 µm². Stage 4 sequential and
combinational area are unavailable from the preserved screenshot, so no
corresponding comparison is claimed. The separate archived Stage 2 log
reports 479,444.8256 µm² area from another run; do not mix it with the
submitted Stage 2 baseline. The screenshots do not establish that every
Stage 2 setting matched Stage 4.

Evidence: [Stage 2 report image](stage2-report.png),
[predecoder Stage 4 area](stage4-summary.png),
[predecoder Stage 4 timing](stage4-timing-detail.png), and
[final matched lab result](../experiments/memory_write_decode/lab-synthesis-comparison.png).
The older [PNG explanation](synthesis-explained.png) records the predecoder
Stage 4 run; use the critical-path visual above for the controlled comparison.

Regenerate the current SVG diagrams with:

```sh
python3 synthesis/comparison/make_comparison.py
python3 synthesis/comparison/make_synthesis_explainers.py
python3 synthesis/comparison/make_critical_path_visual.py
```
