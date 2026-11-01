"""Smartphone battery time-to-empty (TTE) model.

Implements the continuous-time state-of-charge model from the paper:

    dS/dt = -I(t) / C_N
    V_term = V_OC(S) - I R,   P = V_term * I    (constant-power load)
    =>  I = (V_OC - sqrt(V_OC^2 - 4RP)) / (2R)

Rationalising the denominator (stable as R -> 0) and integrating from the
current SoC down to empty gives

    t = C_N * r(T) / (2P) * Integral_0^SoC ( V_OC(S) + sqrt(V_OC(S)^2 - 4RP) ) dS

Units: C_N in Ah, P in W, R in ohms, V in volts  ->  t in hours.
"""

from __future__ import annotations

import numpy as np
from scipy.integrate import cumulative_trapezoid
from scipy.interpolate import PchipInterpolator
from scipy.optimize import curve_fit

# ---------------------------------------------------------------------------
# Open-circuit voltage vs SoC
# ---------------------------------------------------------------------------

# Li-ion OCV-SoC points read from Wang et al. (2017), Fig. "OCV versus SoC".
# The 0.0 and 1.0 end points are extrapolations so the curve covers [0, 1].
OCV_SOC = np.array([0.00, 0.05, 0.10, 0.15, 0.20, 0.25, 0.30, 0.35, 0.40, 0.45,
                    0.50, 0.55, 0.60, 0.65, 0.70, 0.75, 0.80, 0.85, 0.90, 0.95,
                    0.97, 1.00])
OCV_VOLTS = np.array([3.19, 3.42, 3.59, 3.63, 3.65, 3.66, 3.67, 3.68, 3.70, 3.72,
                      3.74, 3.76, 3.78, 3.80, 3.83, 3.86, 3.90, 3.94, 3.99, 4.10,
                      4.19, 4.30])

_ocv = PchipInterpolator(OCV_SOC, OCV_VOLTS)


def v_oc(soc):
    """Open-circuit voltage (V) at state of charge ``soc`` in [0, 1]."""
    return _ocv(np.clip(soc, 0.0, 1.0))


def nominal_voltage(n: int = 1001) -> float:
    """Average OCV over a full discharge (the 'nominal voltage' line)."""
    s = np.linspace(0.0, 1.0, n)
    return float(np.trapezoid(v_oc(s), s))


# ---------------------------------------------------------------------------
# Temperature -> capacity factor r(T)
# ---------------------------------------------------------------------------

# Relative capacity sampled from the EBL "Battery Capacity vs Temperature"
# curve (normalised so the -20 C point is 0 and the 25 C peak is 1).
TEMP_C = np.array([-20, -10, 0, 10, 20, 25, 30, 40, 50, 60], dtype=float)
REL_CAPACITY = np.array([0.0, 0.11, 0.39, 0.78, 0.945, 1.0, 0.945, 0.78, 0.39, 0.11])

# Gaussian fit to the samples above (see fit_gaussian), in the
# a*exp(-(T-b)^2 / (2c^2)) form. The paper reports c ~= 25.44, which is
# actually c*sqrt(2) (the fit's exp(-(T-b)^2 / c'^2) width); its printed
# denominator 2*25.44^2 = 1294.38 should be 25.44^2 ~= 647.
GAUSS_A, GAUSS_B, GAUSS_C = 1.015, 25.05, 18.0


def gaussian(T, a, b, c):
    return a * np.exp(-((T - b) ** 2) / (2 * c ** 2))


def fit_gaussian(temps=TEMP_C, caps=REL_CAPACITY):
    """Least-squares Gaussian fit to the capacity samples -> (a, b, c)."""
    popt, _ = curve_fit(gaussian, temps, caps, p0=(1.0, 25.0, 20.0))
    return tuple(popt)


def linear_correction(y):
    """P(y) = 4/9 y + 5/9.

    Maps the Gaussian's ~0.1 at -20 C to 0.6 (the ~40% loss reported by EBL)
    while keeping 1 -> 1.
    """
    return 4.0 / 9.0 * y + 5.0 / 9.0


def capacity_factor(T, method: str = "gaussian"):
    """Effective fraction of nominal capacity at temperature ``T`` (deg C).

    method="gaussian": r(T) = P(f(T)), the closed form given in the paper.
    method="data":     P applied to the sampled capacity points, linearly
                       interpolated. This is what the paper's temperature
                       figure (and its -44% at -20 C figure) were made with.
    """
    if method == "gaussian":
        f = gaussian(np.asarray(T, dtype=float), GAUSS_A, GAUSS_B, GAUSS_C)
    elif method == "data":
        f = np.interp(T, TEMP_C, REL_CAPACITY)
    else:
        raise ValueError(f"unknown method {method!r}")
    return linear_correction(f)


# ---------------------------------------------------------------------------
# Time to empty
# ---------------------------------------------------------------------------

def _integrand(soc, R, P):
    v = v_oc(soc)
    # If 4RP > V^2 the battery cannot deliver P at all; clip so the curve
    # degrades to V/2 instead of going NaN (matches the paper's R sweep).
    return v + np.sqrt(np.maximum(v ** 2 - 4 * R * P, 0.0))


def tte_curve(C_N: float, P: float, R: float, T: float | None = None,
              n: int = 1001, temp_method: str = "gaussian"):
    """Hours remaining as a function of SoC.

    Returns ``(soc, hours)`` with ``soc`` ascending from 0 to 1.
    ``T`` is the (constant) temperature in deg C; ``None`` means nominal
    (25 C, no capacity correction).
    """
    soc = np.linspace(0.0, 1.0, n)
    scale = 1.0 if T is None else float(capacity_factor(T, temp_method))
    hours = C_N * scale / (2 * P) * cumulative_trapezoid(_integrand(soc, R, P), soc, initial=0.0)
    return soc, hours


def tte(soc: float, C_N: float, P: float, R: float, T: float | None = None,
        n: int = 1001, temp_method: str = "gaussian") -> float:
    """Time to empty (hours) starting from state of charge ``soc``."""
    s, h = tte_curve(C_N, P, R, T, n, temp_method)
    return float(np.interp(soc, s, h))


def ideal_tte_curve(C_N: float, P: float, n: int = 1001):
    """Ideal linear discharge t = C_N * V_nom / P * SoC (no internal resistance)."""
    soc = np.linspace(0.0, 1.0, n)
    return soc, C_N * nominal_voltage() / P * soc
