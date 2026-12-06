#!/usr/bin/env python3
"""Plot all three diode outputs against an explicitly nominal input.

Run from the repository root with .venv/bin/python. Audit any recorded input
separately: a capture for one diode cannot verify the inputs for all three.
"""

import csv
import hashlib
import json
import os
from pathlib import Path

HERE = Path(__file__).resolve().parent
os.environ.setdefault("MPLCONFIGDIR", str(HERE / ".matplotlib"))

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
import numpy as np


COLORS = {"Schottky": "#0072B2", "fast-recovery": "#D55E00", "silicon": "#009E73"}
MARKERS = {"Schottky": "o", "fast-recovery": "s", "silicon": "^"}
LINESTYLES = {"Schottky": "-", "fast-recovery": "-", "silicon": (0, (2, 1.8))}
MARKER_OFFSETS_S = {"Schottky": 0, "fast-recovery": 12e-6, "silicon": 24e-6}
BRIDGES = {"half_wave": "Half-wave bridge", "full_wave": "Full-wave bridge"}


def checked_source(source):
    path = HERE / source["path"]
    if hashlib.sha256(path.read_bytes()).hexdigest() != source["sha256"]:
        raise ValueError(f"Source checksum changed: {path}")
    return path


def load_capture(capture):
    """Check archived bytes, then read the original times and voltages."""
    for key in ("waveform", "metadata"):
        checked_source(capture[key])
    metadata = json.loads((HERE / capture["metadata"]["path"]).read_text())
    if not metadata["complete"]:
        raise ValueError("Incomplete acquisition")
    with (HERE / capture["waveform"]["path"]).open(newline="") as handle:
        rows = list(csv.DictReader(handle))
    time = np.array([float(row["time_s"]) for row in rows])
    voltage = np.array([float(row["voltage_v"]) for row in rows])
    channel = metadata.get("channels", {}).get(capture["channel"], metadata)
    preamble = channel["preamble"]
    if len(rows) != preamble["point_count"]:
        raise ValueError("Waveform length does not match its acquisition metadata")
    if not (np.isfinite(time).all() and np.isfinite(voltage).all()):
        raise ValueError("Nonfinite samples")
    if not np.all(np.diff(time) > 0):
        raise ValueError("Time must be strictly increasing")
    if preamble["x_unit"] != "s" or preamble["y_unit"] != "V":
        raise ValueError("Expected seconds and volts")
    if not np.allclose(np.diff(time), preamble["x_increment"], rtol=1e-8, atol=1e-15):
        raise ValueError("Sample spacing does not match metadata")
    for key, expected in (("nominal_input_vpp", capture["nominal_input_vpp_v"]),
                          ("nominal_input_frequency_hz", capture["nominal_frequency_hz"])):
        if key in metadata and metadata[key] != expected:
            raise ValueError(f"Nominal setting mismatch: {key}")
    return time, voltage


def audit_measured_input(capture):
    """Report the available input without substituting it for other diodes."""
    source = capture["measured_input"]
    input_metadata = source.get("metadata", capture["metadata"])
    time, voltage = load_capture({**capture, "channel": source["channel"],
                                  "waveform": source["waveform"], "metadata": input_metadata})
    measurements_path = checked_source(source["measurements"])
    with measurements_path.open(newline="") as handle:
        measurements = {row["measurement"]: row for row in csv.DictReader(handle)
                        if row["channel"] == source["channel"]}
    readings = {}
    for name, unit in (("frequency", "Hz"), ("peak_to_peak", "V")):
        row = measurements[name]
        if row["status"] != "valid" or row["unit"] != unit:
            raise ValueError(f"Invalid measured input {name}")
        value = float(row["value"])
        if not np.isfinite(value):
            raise ValueError(f"Nonfinite measured input {name}")
        readings[name] = value
    metadata = json.loads((HERE / input_metadata["path"]).read_text())
    input_vpp = float(np.ptp(voltage))
    nominal_vpp = capture["nominal_input_vpp_v"]
    return {
        "bridge": capture["bridge"], "diode": capture["diode"],
        "channel": source["channel"], "source_waveform": source["waveform"]["path"],
        "total_samples": len(time), "minimum_v": float(voltage.min()),
        "maximum_v": float(voltage.max()), "waveform_vpp_v": input_vpp,
        "mean_v": float(voltage.mean()), "rms_v": float(np.sqrt(np.mean(voltage ** 2))),
        "scope_frequency_hz": readings["frequency"], "scope_vpp_v": readings["peak_to_peak"],
        "nominal_input_vpp_v": nominal_vpp,
        "vpp_difference_from_nominal_v": input_vpp - nominal_vpp,
        "vpp_difference_from_nominal_percent": 100 * (input_vpp / nominal_vpp - 1),
        "record_status": metadata["record_status"],
        "capture_relation": source.get("capture_relation", "Same capture directory; sequential channel transfers."),
        "used_as_shared_input": False,
    }


def phase_shift(time, voltage, input_frequency, bridge):
    """Align output peaks for comparison; do not infer a measured input phase.

    The half-wave fundamental is f; the full-wave fundamental is 2f. A
    sinusoidal least-squares fit estimates only a constant horizontal shift.
    All plotted voltages and sample intervals remain unchanged.
    """
    output_frequency = input_frequency * (2 if bridge == "full_wave" else 1)
    omega = 2 * np.pi * output_frequency
    design = np.column_stack((np.sin(omega * time), np.cos(omega * time), np.ones_like(time)))
    sine, cosine, _ = np.linalg.lstsq(design, voltage, rcond=None)[0]
    phase = np.arctan2(cosine, sine)
    shift = phase / omega + 1 / (4 * input_frequency) - 1 / (4 * output_frequency)
    period = 1 / output_frequency
    return float((shift + period / 2) % period - period / 2)


def main():
    manifest = json.loads((HERE / "manifest.json").read_text())
    frequency = manifest["nominal_frequency_hz"]
    vpp = manifest["nominal_input_vpp_v"]
    duration = manifest["duration_ms"] / 1000
    order = manifest["diode_order"]
    traces = {}
    audit = {
        "status": "incomplete" if any(manifest["missing"].values()) else "outputs complete; input unverified",
        "input_equality_across_all_three_diodes": "not verifiable from the available captures",
        "input_trace_kind": "nominal reference, not measured",
        "input_formula": f"({vpp:g} V / 2) * sin(2*pi*{frequency:g} Hz*t); zero DC offset assumed",
        "input_phase": "chosen reference; output traces independently phase-aligned",
        "nominal_settings_match_for_available_captures": True,
        "missing_outputs": manifest["missing"],
        "processing": f"Constant time shifts and a 0–{duration * 1000:g} ms crop only; no voltage scaling, smoothing, or interpolation.",
        "matplotlib_version": matplotlib.__version__,
        "numpy_version": np.__version__,
        "captures": [],
        "measured_inputs": [],
    }
    for capture in manifest["captures"]:
        if (capture["nominal_frequency_hz"], capture["nominal_input_vpp_v"]) != (frequency, vpp):
            raise ValueError("Select captures with matching nominal settings")
        time, voltage = load_capture(capture)
        shift = phase_shift(time, voltage, frequency, capture["bridge"])
        aligned = time + shift
        if aligned[0] > 0 or aligned[-1] < duration:
            raise ValueError("The selected record does not cover the plotting window")
        keep = (aligned >= 0) & (aligned <= duration)
        key = (capture["bridge"], capture["diode"])
        if key in traces:
            raise ValueError(f"Duplicate selected capture: {key}")
        traces[key] = (aligned[keep], voltage[keep])
        audit["captures"].append({
            "bridge": capture["bridge"], "diode": capture["diode"],
            "source_waveform": capture["waveform"]["path"],
            "channel": capture["channel"], "time_shift_s": shift,
            "total_samples": len(time), "plotted_samples": int(keep.sum()),
            "raw_minimum_v": float(voltage.min()), "raw_maximum_v": float(voltage.max()),
            "measured_input_available": capture["measured_input_available"],
        })
        if capture["measured_input_available"]:
            audit["measured_inputs"].append(audit_measured_input(capture))
    for bridge in BRIDGES:
        absent = [diode for diode in order if (bridge, diode) not in traces]
        if absent != manifest["missing"][bridge]:
            raise ValueError(f"Update the explicit missing-data list for {bridge}")

    plt.rcParams.update({
        "font.family": "DejaVu Sans", "font.size": 11,
        "axes.labelsize": 12, "axes.spines.top": False, "axes.spines.right": False,
        "axes.linewidth": 0.8, "svg.fonttype": "none", "pdf.fonttype": 42,
        "savefig.dpi": 300,
    })
    reference_time = np.linspace(0, duration, 1601)
    reference_voltage = vpp / 2 * np.sin(2 * np.pi * frequency * reference_time)
    for bridge, title in BRIDGES.items():
        fig, ax = plt.subplots(figsize=(8, 5))
        fig.subplots_adjust(left=0.105, right=0.975, bottom=0.15, top=0.73)
        fig.text(0.105, 0.96, title, fontsize=17, fontweight="bold", va="top")
        fig.text(0.105, 0.89, f"{frequency / 1000:g} kHz  |  {vpp:g} Vpp nominal input",
                 color="#555555", va="top")
        reference, = ax.plot(reference_time * 1000, reference_voltage, color="#303030",
                             linestyle=(0, (5, 3)), linewidth=1.5, label="Input (nominal)")
        handles = [reference]
        for diode in order:
            if (bridge, diode) in traces:
                time, voltage = traces[bridge, diode]
                sample_interval = float(np.median(np.diff(time)))
                marker_stride = max(1, round(36e-6 / sample_interval))
                marker_offset = round(MARKER_OFFSETS_S[diode] / sample_interval) % marker_stride
                line, = ax.plot(time * 1000, voltage, color=COLORS[diode], linewidth=1.4,
                                linestyle=LINESTYLES[diode], marker=MARKERS[diode],
                                markevery=(marker_offset, marker_stride), markersize=3.2,
                                markerfacecolor="white", markeredgewidth=0.9,
                                label=diode)
                handles.append(line)
            else:
                # Text-only legend entry: do not imply a missing trace was measured.
                handles.append(Line2D([], [], linestyle="none", label=f"{diode} (unavailable)"))
        ax.axhline(0, color="#C5C5C5", linewidth=0.7, zorder=0)
        voltage_limit = vpp * 0.6
        ax.set(xlim=(0, duration * 1000), ylim=(-voltage_limit, voltage_limit),
               xlabel="Time (ms; outputs phase-aligned)", ylabel="Voltage (V)")
        ax.set_xticks(np.arange(0, duration * 1000 + 0.025, 0.05))
        ax.set_yticks(np.linspace(-voltage_limit, voltage_limit, 7))
        ax.grid(axis="y", color="#E9E9E9", linewidth=0.6)
        ax.set_axisbelow(True)
        legend = fig.legend(handles=handles, loc="upper left", bbox_to_anchor=(0.095, 0.835),
                            ncol=2, frameon=False, fontsize=10, handlelength=3, columnspacing=2)
        for entry in legend.get_texts():
            if "unavailable" in entry.get_text():
                entry.set_color("#777777")
        missing = ", ".join(manifest["missing"][bridge])
        if missing:
            fig.text(0.105, 0.055, f"INCOMPLETE: missing {missing} output waveform.",
                     fontsize=10, color="#8A3E13", weight="bold")
        for extension in ("png", "pdf", "svg"):
            fig.savefig(HERE / f"{bridge}_waveforms.{extension}", facecolor="white")
        plt.close(fig)
    (HERE / "input_verification.json").write_text(json.dumps(audit, indent=2) + "\n")
    print(f"Saved two waveform figures (PNG, PDF, SVG). Status: {audit['status']}.")
    print("The common input is nominal. Measured input equality cannot be verified.")
    for measured in audit["measured_inputs"]:
        print(f"Recorded {measured['bridge']} {measured['diode']} input: "
              f"{measured['waveform_vpp_v']:g} Vpp at {measured['scope_frequency_hz']:g} Hz "
              f"(nominal {measured['nominal_input_vpp_v']:g} Vpp).")


if __name__ == "__main__":
    main()
