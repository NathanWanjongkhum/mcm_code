# Smartphone Battery Time-to-Empty Model (MCM Problem A)

Code for our MCM paper modelling smartphone battery state of charge (SoC) and
time-to-empty (TTE) under a constant power load, internal resistance, and
ambient temperature.

## Model

The phone draws a constant power `P` from a Li-ion cell with open-circuit
voltage `V_OC(S)` and internal resistance `R`:

```
dS/dt = -I / C_N,     V_term = V_OC(S) - I R,     P = V_term I
I = (V_OC - sqrt(V_OC² - 4RP)) / 2R
```

Rationalising the denominator and integrating from the current SoC to empty:

```
t = C_N · r(T) / 2P · ∫₀^SoC ( V_OC(S) + sqrt(V_OC(S)² - 4RP) ) dS
```

* `V_OC(S)` is a monotone (PCHIP) fit to Li-ion OCV–SoC data (Wang et al., 2017).
* `r(T) = 4/9 · f(T) + 5/9` is the temperature capacity factor: `f` is a
  Gaussian fit to the EBL capacity-vs-temperature curve, and the linear map
  makes −20 °C a ~40% loss instead of the Gaussian's ~95%.

Units: `C_N` in Ah, `P` in W, `R` in Ω, so `t` comes out in hours.

## Usage

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt

python make_figures.py      # writes every paper figure to figures/
pytest                      # sanity checks against the paper's numbers
```

```python
from battery_tte import tte
tte(soc=1.0, C_N=2.1, P=0.8, R=0.07)          # Galaxy S3, 25 °C -> ~9.83 h
tte(soc=1.0, C_N=2.1, P=0.8, R=0.07, T=-20)   # at -20 °C        -> ~5.65 h
```

## Figures

| File | Paper figure |
| --- | --- |
| `ocv_fit.png` | Fitted OCV vs SoC |
| `gaussian_fit.png` | Approximated battery data (Gaussian fit) |
| `ideal_vs_expected.png` | Ideal vs Expected Discharge |
| `temperature_data.png` | Temperature's effect on TTE (as in the paper) |
| `temperature_gaussian.png` | Same, using the closed-form `r(T)` |
| `sweep_resistances.png` | Comparison of Resistances |
| `sweep_capacities.png` | Comparison of Capacities |
| `sweep_power.png` | Comparison of Power (run with `C_N = 10 Ah`, like the paper) |

## Notes on reproducing the paper

This repo was rebuilt from the paper. The numbers agree with the paper's
figures, with a few differences in the text:

* **Gaussian width.** The fit gives a ≈ 1.015, b ≈ 25.05, σ ≈ 18.0. The
  paper's "c ≈ 25.44" is σ·√2, so the paper's denominator `2(25.44)² = 1294.38`
  should be ≈ 647. The code uses the fitted σ, which matches the plotted curve.
* **Temperature figure.** The paper's temperature plot (and its −44% at
  −20 °C) applies the linear correction to the *sampled data points*, not to
  the Gaussian. Pass `temp_method="data"` to get that, or use the default
  `"gaussian"`, which gives a 42.5% loss at −20 °C.
* **Full-charge TTE.** The model gives 9.83 h for the S3 case. The 9.87 h
  quoted in the paper is the ideal line, `C_N · V̄_OC / P`.
* **Large R.** When `4RP > V_OC²` the cell can't deliver `P` at all; the square
  root is clipped at 0, which is how the R = 4–5 Ω curves in the sweep were drawn.
