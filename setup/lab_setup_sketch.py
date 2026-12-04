"""Schematic sketches of the diode-rectifier data-collection setups.

Laptop --USB--> USB-Ethernet adapter --LAN--> Tektronix TBS2074B.

Full wave (soldered bridge, 120 ohm load inside the bridge):
    CH3 = generator output (= bridge AC input)
    CH1 / CH2 = bridge DC output terminals (- / +); V_L = Math CH2 - CH1
Half wave (breadboard, single diode, 120 ohm load to ground):
    CH1 = voltage across the load (V_L); CH2-CH4 unused

Run from the repository root, after installing requirements-analysis.txt:
    .venv/bin/python setup/lab_setup_sketch.py
Writes lab_setup_full_wave.{pdf,svg,png} and lab_setup_half_wave.{pdf,svg,png}
next to this script.
"""
from pathlib import Path

import numpy as np
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Polygon

plt.rcParams.update({
    "font.family": "sans-serif",
    "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
    "font.size": 7,
    "pdf.fonttype": 42,
    "svg.fonttype": "none",
})

OUT = Path(__file__).resolve().parent
W, H = 7.0, 4.4            # inches; axes use inch coordinates
LW = 1.0                   # circuit wire width
INK = "#1a1a1a"
GREY = "#8c8c8c"
CH = {                     # Tektronix channel colours, darkened for print
    "CH1": "#c9a000",
    "CH2": "#1e88c8",
    "CH3": "#c2185b",
    "CH4": "#b0b0b0",
}
SCREEN = {"CH1": "#ffd54f", "CH3": "#f06292", "MATH": "#ff7043"}
BNC_X = {"CH1": 5.30, "CH2": 5.70, "CH3": 6.10, "CH4": 6.50}
BNC_Y = 3.22


# ------------------------------------------------------------ primitives
def new_axes():
    fig = plt.figure(figsize=(W, H))
    ax = fig.add_axes([0, 0, 1, 1])
    ax.set_xlim(0, W)
    ax.set_ylim(0, H)
    ax.set_aspect("equal")
    ax.axis("off")
    return fig, ax


def wire(ax, xs, ys, color=INK, lw=LW, z=2):
    ax.plot(xs, ys, color=color, lw=lw, solid_capstyle="round",
            solid_joinstyle="round", zorder=z)


def dot(ax, x, y, color=INK, r=0.028, z=5):
    ax.add_patch(Circle((x, y), r, fc=color, ec=color, zorder=z))


def diode(ax, a, k, size=0.095):
    """Diode from anode point a to cathode point k (leads included)."""
    a, k = np.asarray(a, float), np.asarray(k, float)
    d = k - a
    u = d / np.hypot(*d)
    n = np.array([-u[1], u[0]])
    mid = a + d / 2
    b0, b1 = mid - u * size, mid + u * size
    wire(ax, [a[0], b0[0]], [a[1], b0[1]])
    wire(ax, [b1[0], k[0]], [b1[1], k[1]])
    ax.add_patch(Polygon([b0 + n * size, b0 - n * size, b1], closed=True,
                         fc=INK, ec=INK, lw=0.6, zorder=3))
    bar = [b1 + n * size, b1 - n * size]
    wire(ax, [bar[0][0], bar[1][0]], [bar[0][1], bar[1][1]], lw=1.3, z=3)


def resistor_v(ax, x, y0, y1, zigs=6, amp=0.07):
    ys = np.linspace(y0, y1, 2 * zigs + 1)
    xs = [x] + [x + amp * (1 if i % 2 else -1) for i in range(1, 2 * zigs)] + [x]
    wire(ax, xs, ys, z=3)


def ground(ax, x, y, drop=0.18):
    wire(ax, [x, x], [y, y - drop])
    yb = y - drop
    for i, half in enumerate((0.12, 0.08, 0.04)):
        wire(ax, [x - half, x + half], [yb - i * 0.045] * 2)


def source(ax, x, y, r=0.26):
    ax.add_patch(Circle((x, y), r, fc="white", ec=INK, lw=LW, zorder=3))
    sv = np.linspace(-1, 1, 100)
    wire(ax, x + 0.15 * sv, y + 0.08 * np.sin(np.pi * sv), lw=0.9, z=4)
    ax.text(x - r - 0.08, y + 0.04, "Function\ngenerator", ha="right",
            va="center", fontsize=7, weight="bold", linespacing=1.05)
    ax.text(x - r - 0.08, y - 0.20, "5 kHz sine", ha="right", va="center",
            fontsize=6, color="#444")


def probe_tip(ax, x, y, color):
    ax.add_patch(Circle((x, y), 0.05, fc="white", ec=color, lw=1.4, zorder=6))
    ax.add_patch(Circle((x, y), 0.022, fc=color, ec=color, zorder=7))


def lead(ax, pts, color):
    xs, ys = zip(*pts)
    ax.plot(xs, ys, color=color, lw=1.6, solid_joinstyle="round",
            solid_capstyle="round", zorder=4)


# ------------------------------------------------------------ top row
def acquisition_chain(ax, used, traces):
    """Laptop, adapter, cable and oscilloscope.

    used   -- channels with a probe attached
    traces -- list of (label, colour, function of phase, y-offset, amp)
    """
    # Laptop
    ax.add_patch(FancyBboxPatch((0.28, 3.40), 1.14, 0.74,
                 boxstyle="round,pad=0,rounding_size=0.05",
                 fc="#f4f6f8", ec=INK, lw=1.0, zorder=2))
    ax.add_patch(FancyBboxPatch((0.36, 3.48), 0.98, 0.58,
                 boxstyle="round,pad=0,rounding_size=0.02",
                 fc="#263238", ec="none", zorder=3))
    ax.text(0.85, 3.77, "$ python capture.py", color="#a5d6a7",
            family="monospace", fontsize=5.6, ha="center", va="center",
            zorder=4)
    ax.add_patch(Polygon([(0.14, 3.24), (1.56, 3.24), (1.44, 3.40),
                          (0.26, 3.40)],
                 closed=True, fc="#dfe3e8", ec=INK, lw=1.0, zorder=2))
    ax.text(0.85, 3.10, "Laptop", ha="center", va="center",
            fontsize=7.5, weight="bold")
    ax.text(0.85, 2.97, "Python 3.12 + python-vxi11", ha="center",
            va="center", fontsize=6, color="#444")

    # USB cable -> adapter
    wire(ax, [1.53, 1.75, 1.75, 1.98], [3.30, 3.30, 3.60, 3.60],
         color="#555", lw=1.8)
    ax.text(1.865, 3.64, "USB", ha="center", va="bottom", fontsize=6,
            color="#444")
    ax.add_patch(FancyBboxPatch((1.98, 3.46), 0.78, 0.28,
                 boxstyle="round,pad=0,rounding_size=0.04",
                 fc="#eceff1", ec=INK, lw=1.0, zorder=3))
    ax.text(2.37, 3.60, "USB–Ethernet\nadapter", ha="center", va="center",
            fontsize=6, linespacing=1.05, zorder=4)

    # Ethernet cable -> scope (rear LAN port)
    wire(ax, [2.76, 3.40], [3.60, 3.60], color="#4f6d8a", lw=2.4)
    ax.text(3.08, 3.66, "Ethernet", ha="center", va="bottom", fontsize=6,
            color="#4f6d8a")
    ax.text(3.08, 3.54, "VXI-11", ha="center", va="top", fontsize=6,
            color="#4f6d8a")

    # Oscilloscope body
    ax.add_patch(FancyBboxPatch((3.40, 2.92), 3.48, 1.30,
                 boxstyle="round,pad=0,rounding_size=0.06",
                 fc="#f1f2f3", ec=INK, lw=1.1, zorder=2))
    ax.text(3.55, 4.10, "Tektronix TBS2074B", fontsize=7.5, weight="bold",
            va="center")
    ax.text(5.05, 4.10, "digital oscilloscope", fontsize=6.5, va="center",
            color="#444")
    ax.text(3.46, 3.47, "LAN\n(rear)", fontsize=5, va="center", ha="left",
            color="#4f6d8a", linespacing=1.0)

    # Screen
    sx0, sy0, sw, sh = 3.82, 3.08, 1.20, 0.90
    ax.add_patch(FancyBboxPatch((sx0, sy0), sw, sh,
                 boxstyle="round,pad=0,rounding_size=0.02",
                 fc="#10161c", ec="#333", lw=0.8, zorder=3))
    for gx in np.linspace(sx0, sx0 + sw, 9)[1:-1]:
        wire(ax, [gx, gx], [sy0, sy0 + sh], color="#2c3640", lw=0.35, z=3)
    for gy in np.linspace(sy0, sy0 + sh, 7)[1:-1]:
        wire(ax, [sx0, sx0 + sw], [gy, gy], color="#2c3640", lw=0.35, z=3)
    t = np.linspace(0, 1, 400)
    xs = sx0 + 0.04 + t * (sw - 0.08)
    ph = 2 * np.pi * 2.5 * t
    for label, color, f, y0, amp, ly in traces:
        wire(ax, xs, sy0 + y0 + amp * f(ph), color=color, lw=0.9, z=4)
        ax.text(sx0 + 0.05, sy0 + ly, label, color=color, fontsize=5,
                va="center", zorder=5)

    # Decorative knobs
    for kx in (5.30, 5.62, 5.94, 6.26, 6.58):
        ax.add_patch(Circle((kx, 3.80), 0.075, fc="#d9dcdf", ec="#777",
                            lw=0.7, zorder=3))

    # BNC inputs
    for name, bx in BNC_X.items():
        c = CH[name] if name in used else CH["CH4"]
        ax.add_patch(Circle((bx, BNC_Y), 0.105, fc="#cfd3d6", ec=c, lw=2.0,
                            zorder=4))
        ax.add_patch(Circle((bx, BNC_Y), 0.035, fc="#444", ec="none",
                            zorder=5))
        ax.text(bx, BNC_Y + 0.19, name, ha="center", va="center",
                fontsize=6, weight="bold", color=c if name in used else GREY)
    unused = [n for n in BNC_X if n not in used]
    if unused:
        xu = np.mean([BNC_X[n] for n in unused])
        ax.text(xu, BNC_Y - 0.19, "unused", ha="center", va="center",
                fontsize=5, color=GREY)


def save(fig, stem):
    paths = [OUT / f"{stem}.{ext}" for ext in ("pdf", "svg", "png")]
    for p in paths:
        fig.savefig(p, dpi=300)
    plt.close(fig)
    print("wrote", *paths)


# ------------------------------------------------------------ full wave
def full_wave():
    fig, ax = new_axes()
    acquisition_chain(
        ax, used={"CH1", "CH2", "CH3"},
        traces=[
            ("CH3", SCREEN["CH3"], np.sin, 0.60, 0.17, 0.84),
            ("M = CH2 − CH1", SCREEN["MATH"], lambda p: np.abs(np.sin(p)),
             0.12, 0.20, 0.40),
        ])

    cx, cy, h = 2.40, 1.15, 0.75
    P = (cx, cy + h)        # DC +  (cathodes)
    N = (cx, cy - h)        # DC −  (anodes)
    A = (cx + h, cy)        # AC input, generator output
    B = (cx - h, cy)        # AC input, generator ground

    diode(ax, A, P)
    diode(ax, B, P)
    diode(ax, N, A)
    diode(ax, N, B)

    # Load resistor across the DC terminals (soldered inside the bridge)
    resistor_v(ax, cx, cy - 0.30, cy + 0.30)
    wire(ax, [cx, cx], [N[1], cy - 0.30])
    wire(ax, [cx, cx], [cy + 0.30, P[1]])
    ax.text(cx + 0.12, cy, "$R_L$\n120 Ω", ha="left", va="center",
            fontsize=6.5, linespacing=1.1)

    for node in (P, N, A, B):
        dot(ax, *node)
    ax.text(P[0] - 0.10, P[1] + 0.05, "+", ha="right", va="bottom",
            fontsize=9, weight="bold")
    ax.text(N[0] - 0.10, N[1] - 0.04, "−", ha="right", va="top",
            fontsize=9, weight="bold")
    ax.text(A[0] + 0.06, A[1] - 0.07, "AC in", ha="left", va="top",
            fontsize=5.5, color="#444")
    ax.text(B[0] - 0.06, B[1] + 0.07, "AC in", ha="right", va="bottom",
            fontsize=5.5, color="#444")
    ground(ax, *B, drop=0.30)

    fx, fy, fr = 6.50, 0.76, 0.26
    source(ax, fx, fy, fr)
    wire(ax, [A[0], fx, fx], [cy, cy, fy + fr])
    ground(ax, fx, fy - fr, drop=0.10)

    ax.text(A[0] + 0.20, 0.60, "Full-wave diode bridge", ha="left",
            va="center", fontsize=7, weight="bold")
    ax.text(A[0] + 0.20, 0.45, "1N5817, 1N4007 or RGP15D", ha="left",
            va="center", fontsize=6, color="#444")
    ax.text(A[0] + 0.20, 0.22, "Load voltage  $V_L$ = CH2 − CH1  (scope Math)",
            ha="left", va="center", fontsize=6, color="#333")

    # Probes
    y_ch1, y_ch2 = 2.62, 2.42
    xL = B[0] - 0.42
    yB = N[1] - 0.22
    lead(ax, [(BNC_X["CH1"], BNC_Y - 0.1), (BNC_X["CH1"], y_ch1),
              (xL, y_ch1), (xL, yB), (cx, yB), (cx, N[1] - 0.05)], CH["CH1"])
    probe_tip(ax, cx, N[1] - 0.05, CH["CH1"])
    ax.text(xL - 0.06, 1.50, "CH1\nbridge −", ha="right", va="center",
            fontsize=6.5, color=CH["CH1"], weight="bold", linespacing=1.1)

    lead(ax, [(BNC_X["CH2"], BNC_Y - 0.1), (BNC_X["CH2"], y_ch2),
              (cx, y_ch2), (cx, P[1] + 0.05)], CH["CH2"])
    probe_tip(ax, cx, P[1] + 0.05, CH["CH2"])
    ax.text(cx + 0.08, 2.18, "CH2  bridge +", ha="left", va="center",
            fontsize=6.5, color=CH["CH2"], weight="bold")

    lead(ax, [(BNC_X["CH3"], BNC_Y - 0.1), (BNC_X["CH3"], cy + 0.05)],
         CH["CH3"])
    probe_tip(ax, BNC_X["CH3"], cy + 0.05, CH["CH3"])
    ax.text(BNC_X["CH3"] - 0.08, 1.62, "CH3\ngenerator", ha="right",
            va="center", fontsize=6.5, color=CH["CH3"], weight="bold",
            linespacing=1.1)

    save(fig, "lab_setup_full_wave")


# ------------------------------------------------------------ half wave
def half_wave():
    fig, ax = new_axes()
    acquisition_chain(
        ax, used={"CH1"},
        traces=[
            ("CH1 = $V_L$", SCREEN["CH1"],
             lambda p: np.clip(np.sin(p), 0, None), 0.22, 0.42, 0.78),
        ])

    yh = 1.55                       # signal rail
    xo = 2.60                       # output node / load
    fx, fy, fr = 6.50, 0.95, 0.26   # generator

    # Generator -> diode -> output node
    source(ax, fx, fy, fr)
    wire(ax, [fx, fx], [fy + fr, yh])
    diode(ax, (fx, yh), (xo, yh), size=0.12)
    ax.text((fx + xo) / 2, yh + 0.20, "D", ha="center", va="center",
            fontsize=7, style="italic")
    ground(ax, fx, fy - fr, drop=0.12)

    # Load resistor to ground
    dot(ax, xo, yh)
    resistor_v(ax, xo, 0.85, 1.30)
    wire(ax, [xo, xo], [1.30, yh])
    ground(ax, xo, 0.85, drop=0.20)
    ax.text(xo + 0.14, 1.075, "$R_L$\n120 Ω", ha="left", va="center",
            fontsize=6.5, linespacing=1.1)

    ax.text(3.35, 0.90, "Half-wave rectifier (breadboard)", ha="left",
            va="center", fontsize=7, weight="bold")
    ax.text(3.35, 0.75, "1N5817, 1N4007 or RGP15D", ha="left",
            va="center", fontsize=6, color="#444")
    ax.text(3.35, 0.52, "Load voltage  $V_L$ = CH1", ha="left",
            va="center", fontsize=6, color="#333")

    # Probe across the load
    y_ch1 = 2.42
    lead(ax, [(BNC_X["CH1"], BNC_Y - 0.1), (BNC_X["CH1"], y_ch1),
              (xo, y_ch1), (xo, yh + 0.05)], CH["CH1"])
    probe_tip(ax, xo, yh + 0.05, CH["CH1"])
    ax.text(xo - 0.10, 2.00, "CH1\nload", ha="right", va="center",
            fontsize=6.5, color=CH["CH1"], weight="bold", linespacing=1.1)

    save(fig, "lab_setup_half_wave")


if __name__ == "__main__":
    full_wave()
    half_wave()
