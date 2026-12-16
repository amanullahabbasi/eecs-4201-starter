# Stage 2 and Stage 4 synthesis comparison

Open [stage2-vs-stage4.svg](stage2-vs-stage4.svg) for the oral walkthrough.
The three images in this folder are the underlying evidence:

- [Stage 2 submitted report, rendered as an image](stage2-report.png). The
  original PDF remains at `synthesis/Stage 2 Synthesis and Timing Report.pdf`.
- [Latest Stage 4 area and timing summary](stage4-summary.png).
- [Latest Stage 4 timing detail](stage4-timing-detail.png).

For a beginner-friendly explanation, use
[Synthesis explained](synthesis-explained.svg) ([PNG](synthesis-explained.png)).
It shows the RTL-to-cell-to-timing flow, the measured whole-core comparison,
WNS/TNS, and the limits of what the reports prove. The companion
[divider architecture trade-offs](divider-architecture-tradeoffs.svg)
([PNG](divider-architecture-tradeoffs.png)) shows the benefit and hardware cost
of each divider feature, along with an **older** STEPS sweep. That sweep used
ABC delay estimates and must not be presented as the latest OpenSTA timing.
Both explanatory diagrams can be regenerated with
`python3 synthesis/comparison/make_synthesis_explainers.py`.

For the oral explanation: synthesis maps the RTL to Sky130 cells; the cell
areas add up to the mapped core area; static timing checks paths between
registers against a clock target. Stage 4 adds RV32M hardware, so more area
is expected. Its reported minimum period is longer, but the archived path
endpoints are mapped flip-flop IDs and do not prove which RTL block caused it.

| Full `rv_core` measurement | Stage 2 report | Latest Stage 4 lab screenshot |
| --- | ---: | ---: |
| Mapped cell area | 463,774.7968 µm² | 526,763.9584 µm² |
| Sequential-element area | 287,615.8464 µm² | Not shown |
| Minimum clock period | 22.32 ns | 79.02 ns |
| Estimated maximum frequency | 44.81 MHz | 12.66 MHz |
| WNS at 10 ns target | −12.32 ns | −69.02 ns |
| TNS at 10 ns target | −33,525.84 ns | −600,845.50 ns |
| Reported max-path startpoint | `_94409_` | `_118973_` |
| Reported max-path endpoint | `_85199_` | `_109351_` |

The Stage 4 area is 62,989.1616 µm² (13.58%) higher. Its reported minimum
period is 3.54 times the Stage 2 value. Both designs miss the 10 ns constraint
in these reports. The Stage 4 screenshot does not show sequential area or the
complete synthesis log, so those cannot be compared or independently audited
here. Both reports refer to the course Yosys/Sky130/OpenSTA flow, but the
screenshots alone do not prove every synthesis setting was identical.

The separate archived `synthesis/yosys_stage2.log` reports area
479,444.8256 for another Stage 2 run. This visual uses the **submitted Stage 2
report** value above; do not mix the two baselines. A fresh matched-settings
rerun is needed for a strict same-flow comparison.

The mapped flip-flop IDs identify endpoints in a gate-level timing report;
they do not identify the corresponding RTL signals. The change in timing is
for the whole RV32IM core and **cannot be attributed to the divider alone**
from these summaries. The result is an estimate from synthesized standard
cells, not a measured physical chip frequency.

To update the visual after getting a new Stage 4 log, edit the measured values
in `make_comparison.py`, keep a copy of the source report, and run:

```sh
python3 synthesis/comparison/make_comparison.py
```
