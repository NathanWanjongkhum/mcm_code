"""Regenerate every model figure in the paper into figures/."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

from battery_tte import model as m

OUT = Path(__file__).parent / "figures"

# Samsung Galaxy S3 test case from the paper.
C_N = 2.1   # Ah
P = 0.8     # W
R = 0.07    # ohm


def _discharge_axes(title):
    fig, ax = plt.subplots()
    ax.set_title(title)
    ax.set_xlabel("State of Charge (SoC)")
    ax.set_ylabel("Time Remaining (Hours)")
    ax.invert_xaxis()
    ax.grid(alpha=0.3)
    return fig, ax


def _save(fig, name):
    fig.savefig(OUT / name, dpi=150, bbox_inches="tight")
    plt.close(fig)
    print("wrote", OUT / name)


def ocv_curve():
    s = np.linspace(0, 1, 500)
    fig, ax = plt.subplots()
    ax.plot(s, m.v_oc(s), "b-", label="Voltage vs SoC")
    ax.plot(m.OCV_SOC, m.OCV_VOLTS, "o", ms=3, color="k", alpha=0.5, label="Data points")
    ax.axhline(m.nominal_voltage(), color="r", ls="--", label="Nominal Voltage")
    ax.set(title="Battery Voltage Curve", xlabel="State of Charge (SoC)", ylabel="Voltage (V)")
    ax.grid(alpha=0.3)
    ax.legend()
    _save(fig, "ocv_fit.png")


def gaussian_fit():
    a, b, c = m.fit_gaussian()
    T = np.linspace(-20, 60, 400)
    fig, ax = plt.subplots()
    ax.scatter(m.TEMP_C, m.REL_CAPACITY, color="orange", label="Data Points", zorder=3)
    ax.plot(T, m.gaussian(T, a, b, c), "g-", lw=2, label="Gaussian Fit")
    ax.plot(T, m.capacity_factor(T), "k--", label="r(T) (linear-corrected)")
    ax.set(title="Gaussian Fit to Battery Capacity vs Temperature",
           xlabel="Temperature (°C)", ylabel="Relative Capacity")
    ax.grid(alpha=0.3)
    ax.legend()
    _save(fig, "gaussian_fit.png")


def ideal_vs_expected():
    fig, ax = _discharge_axes("Battery Discharge Curve")
    ax.plot(*m.ideal_tte_curve(C_N, P), "r--", label="Ideal Linear Discharge")
    ax.plot(*m.tte_curve(C_N, P, R), "g-", label="Corrected Discharge Curve")
    ax.legend()
    _save(fig, "ideal_vs_expected.png")


def temperature(method):
    fig, ax = _discharge_axes("Battery Discharge Curves at Different Temperatures")
    temps = range(-20, 61, 10)
    colors = plt.cm.coolwarm(np.linspace(0, 1, len(temps)))
    for T, col in zip(temps, colors):
        ax.plot(*m.tte_curve(C_N, P, R, T=T, temp_method=method), color=col, label=f"Temp: {T}°C")
    ax.legend()
    _save(fig, f"temperature_{method}.png")


def sweep(param, values, unit, fmt, C=C_N):
    fig, ax = _discharge_axes(f"Battery Discharge Curves with Different {param}")
    for v in values:
        kw = {"C_N": C, "P": P, "R": R}
        kw[{"Resistances": "R", "Capacities": "C_N", "Power": "P"}[param]] = v
        ax.plot(*m.tte_curve(**kw), label=fmt.format(v) + f" {unit}")
    ax.legend()
    _save(fig, f"sweep_{param.lower()}.png")


if __name__ == "__main__":
    OUT.mkdir(exist_ok=True)
    ocv_curve()
    gaussian_fit()
    ideal_vs_expected()
    temperature("gaussian")
    temperature("data")
    sweep("Resistances", [0.5, 1, 2, 3, 4, 5], "Ohms", "R={:g}")
    sweep("Capacities", [1, 2, 4, 6, 8, 10], "Ah", "Cn={:g}")
    # The paper's power sweep was run with C_N = 10 Ah.
    sweep("Power", [0.5, 0.8, 1.2, 1.6, 2.0, 2.4], "W", "P={:g}", C=10)
