# Lab setup sketches

Schematic sketches of the data-collection setup. The laptop connects through a USB–Ethernet adapter to the Tektronix TBS2074B, and `capture.py` reads the waveforms over VXI-11.

| Configuration | Probes | Files |
| --- | --- | --- |
| Full-wave bridge (soldered, 120 Ω load) | CH3 on the generator output (bridge AC input); CH1 and CH2 on the bridge − and + outputs; load voltage = Math CH2 − CH1 | [PDF](lab_setup_full_wave.pdf), [SVG](lab_setup_full_wave.svg), [PNG](lab_setup_full_wave.png) |
| Half-wave rectifier (breadboard, 120 Ω load) | CH1 across the load | [PDF](lab_setup_half_wave.pdf), [SVG](lab_setup_half_wave.svg), [PNG](lab_setup_half_wave.png) |

![Full-wave setup](lab_setup_full_wave.png)

![Half-wave setup](lab_setup_half_wave.png)

To redraw both figures, run this from the repository root, after installing `requirements-analysis.txt` into `.venv`:

```bash
.venv/bin/python setup/lab_setup_sketch.py
```
