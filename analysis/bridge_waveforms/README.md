# Bridge voltage waveforms

Two comparison figures, each with all three measured diode outputs, exported as PNG, PDF, and SVG:

| Configuration | Preview | PDF | Measured outputs |
| --- | --- | --- | --- |
| Half-wave | [PNG](half_wave_waveforms.png) | [PDF](half_wave_waveforms.pdf) | Schottky, fast-recovery, silicon |
| Full-wave | [PNG](full_wave_waveforms.png) | [PDF](full_wave_waveforms.pdf) | Schottky, fast-recovery, silicon |

Both figures use the **5 kHz, 5 Vpp recordings**, as requested by the user. Voltage is on the vertical axis and time in milliseconds on the horizontal axis. Diode colors and symbols are consistent between figures. The user confirmed that the `vishay` dataset is the **fast-recovery** diode. The `half wave in4007 data` and `full wave diode RGP voltage` datasets provide the silicon half-wave and fast-recovery full-wave outputs, respectively. The legend entries are `Input (nominal)`, `Schottky`, `fast-recovery`, and `silicon`. The figures have no bottom input-equality disclaimer; verification details remain here and in the audit record.

Silicon and fast-recovery outputs overlap closely at this setting. Silicon uses short green dashes, and the three output markers appear at staggered sample indices so coincident traces remain visible. No display offsets are added to the voltages.

## Input verification

**The available data do not confirm that the measured input waveform was identical across all three diodes.** All six selected captures have matching nominal frequency and amplitude labels. Half-wave outputs are CH1 load voltages; full-wave outputs are the instrument MATH trace, configured as CH2 − CH1.

The fast-recovery full-wave 5 Vpp dataset also includes an earlier CH3 input recording. Its saved samples and native oscilloscope reading both give **4.24 Vpp**, and the native frequency reading is **5000 Hz**. This is **0.76 Vpp (15.2%) below the nominal 5 Vpp label**. The other five selected datasets have no recorded input. Consequently, equal generator labels do not establish equal measured inputs. This single CH3 record is preserved and audited, but is not presented as the common measured input for the other diodes. The input was retrieved at 13:50:31 and the selected MATH output at 13:53:36 on November 19, from separate acquisitions. The MATH record is in the `math_20261119_135322` subfolder; its original samples are plotted directly.

The black dashed input is explicitly a **nominal reference**:

`V_in(t) = 2.5 sin(2π × 5000 × t) V`, with `t` in seconds.

Its sinusoidal shape and zero DC offset are assumptions; it is not a measured input or an input reconstructed from the output. Using the same formula in both figures establishes a common visual reference, not experimental proof of equal inputs. Input captures for the remaining diode/configuration combinations are needed to check actual amplitude, frequency, offset, and shape. The unrelated locally saved silicon full-wave input at nominal 1 V is not substituted for an input at 5 Vpp.

## Time alignment and source data

These were separate acquisitions. Each output receives a constant horizontal shift so that its periodic peaks align with the nominal reference. A least-squares sine/cosine fit at 5 kHz for half-wave or 10 kHz for full-wave estimates that shift; the fitted curve is **not** plotted. The original measured voltages and sample spacing remain unchanged. The figures show the shifted samples within 0–0.4 ms, without smoothing, interpolation, averaging, or amplitude adjustment. Measured input/output phase delay cannot be inferred from these aligned figures.

The silicon half-wave capture has 3.2 μs sample spacing, giving 125 plotted samples in the window. The other five outputs have 0.8 μs sample spacing and 500 plotted samples each. Each complete source record contains 2000 samples.

`input_verification.json` records the shifts, sample counts, raw voltage ranges, measured CH3 input statistics, and unverified input equality. `manifest.json` records the original capture paths, Git commits, source hashes, channel identities, and nominal settings. `sources/` preserves exact copies of all six selected output CSVs and their acquisition metadata, plus the fast-recovery full-wave CH3 input, its separate metadata, and native measurements.

The original Schottky and fast-recovery half-wave records came from commit `7fae5b91a02c6c3391f71c59b1ca83085fb92000`. Schottky and silicon full-wave records came from `1009179f46a10056619a0850875a1414882041d4`. Silicon half-wave and fast-recovery full-wave records were added from updated `main` commit `01cf2f24c90dfcc6f2d72331f0769739bee2e9c5`, merged into the `waveforms` branch. All source selections are at nominal 5 kHz and 5 Vpp; no summary amplitudes were used to invent waveforms.

## Reproduce

From the repository root with the analysis dependencies installed:

```bash
.venv/bin/python analysis/bridge_waveforms/plot_waveforms.py
```

This regenerates exactly two graph designs, each in three export formats, and the input verification record. Source hashes, acquisition completeness, sample counts, units, sample spacing, and nominal settings are checked before plotting. All three diode outputs are present in each figure. The nominal-input labels remain because equality of the measured inputs is still unverified.
