# Multi-Output Linear Power Supply

A six-rail linear supply (±5 V, ±12 V, ±15 V), revised from an earlier personal Proteus design. The Rev H layout prioritizes straightforward routing, accessible terminals and mechanical spacing over single-sided fabrication.

![Complete directly wired circuit schematic](docs/schematic_wired.png)

**Release:** Rev H — portfolio design review (not a fabrication release).

## Design overview

- External isolated, center-tapped 18-0-18 VAC secondary in the behavioral model; no direct mains connection.
- 78xx/79xx linear regulators, bridge rectification, reservoir and local bypass capacitors, protection diodes.
- 170 × 110 mm two-layer board; 35 µm copper assumed for preliminary sizing.
- All seven cable entry faces point outward. Four M3 mounting holes and six provisional heatsink envelopes.
- Fixed trace widths: 2.0 mm AC1/AC2; 1.3 mm raw DC and GND; 1.2 mm regulated outputs.
- Top layer carries GND and one short raw-positive supply link; bottom layer carries the remaining power and output connections. No vias or jumpers; plated through-holes are required.

## Layout and checks

| Metric | Rev G | Rev H |
|---|---:|---:|
| Board dimensions (mm) | 180 × 120 | 170 × 110 |
| Total trace length (mm) | 2187.26 | 1855.56 |
| GND trace length (mm) | 1046.36 | 679.65 |
| Trace segments | 253 | 233 |
| Track–pad clearance (mm) | 0.925 | 0.925 |
| Track–track clearance (mm) | 0.950 | 1.210 |
| Minimum courtyard spacing (mm) | 3.684 | 3.185 |
| Heatsink reservation clearance (mm) | 3.800 | 3.800 |

The final publication review aligns both schematic revision titles with the PCB and moves the six output terminal captions inside the board as individually mapped pin labels. Copper geometry and electrical connectivity are unchanged.

Both schematic variants agree on 106 pin assignments (one nonphysical power flag). The independent checker verifies 105 physical pads, 11 connected nets, constant widths and mechanical/copper spacing. The modeled pad-to-pad minimum is 0.690 mm. The native KiCad checks have not been run.

## Open and reproduce

Open `kicad/MultiOutputPowerSupply.kicad_pro` in KiCad 9 (native opening still pending verification). Both labeled and directly wired schematics and local libraries are included. J1: pin 1 CT/GND, pin 2 AC1, pin 3 AC2. CAD geometry previews are not native KiCad or 3D renders.

```sh
python -m pip install -r requirements.txt
python tools/check_schematics.py
python tools/verify_revF.py kicad/MultiOutputPowerSupply.kicad_pcb analysis/revH_metrics.json
python simulation/simulate.py
```

The six behavioral simulation scenarios were rerun with unchanged results. Nominal 50 mA/output is a screening scenario, not a certified current rating. Stress at 100 mA/output and 12 VAC comparison cases do not meet all criteria. The SPICE behavioral netlist is provided but has not been executed in a SPICE engine. The model does not include PCB parasitics or vendor regulator loop dynamics.

## Status and remaining validation

**CAD review candidate; not production-ready.** Local land patterns are not verified manufacturer footprints. STEP paths are references only. Native KiCad ERC/DRC, real part dimensions, solder mask/silkscreen, heatsink fit and tab isolation, fusing/surge, thermal coupling, regulator stability and physical tests remain pending. No fabrication files supplied. Connect only to an isolated low-voltage secondary, never directly to mains. The bridge rectifier’s actual marked polarity, component pinouts, lead diameters and protection requirements must be verified before fabrication. Verify publication rights before sharing any source or third-party content. Prior revisions and the original Proteus source are retained separately.

## References

- [Vishay WOG bridge rectifier](https://www.vishay.com/docs/88528/2w005g.pdf)
- [ST L78](https://www.st.com/resource/en/datasheet/l78.pdf)
- [ST L79](https://www.st.com/resource/en/datasheet/l79.pdf)
- [KiCad footprint library](https://kicad.github.io/footprints/)
- [KiCad 3D library](https://kicad.github.io/packages3d/)
- [Legacy IPC-2221 sizing equation](https://resources.altium.com/p/ipc-2221-calculator-pcb-trace-current-and-heating)
