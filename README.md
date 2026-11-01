# Smartphone Battery Time-to-Empty Model (MCM Problem A)

> **⚠️ AI-generated recreation, made for presentation.**
> This is not the original code used for our paper. That code was not kept.
> The notebook was rebuilt with an AI assistant (Claude) from the finished
> paper: its equations, parameter values and figures. Its purpose is to show
> how the model works and to make the figures reproducible. It matches the
> paper's figures closely, but small differences from the original
> implementation are expected.

The model predicts smartphone battery state of charge (SoC) and time-to-empty
(TTE). It accounts for a constant power load, the battery's internal resistance,
and ambient temperature.

## Contents

[`battery_tte.ipynb`](battery_tte.ipynb) runs top to bottom:

1. Test case (Samsung Galaxy S3: 2.1 Ah, 0.8 W, 70 mΩ)
2. Open-circuit voltage vs SoC fit (Wang et al., 2017)
3. Constant-power TTE integral, compared with ideal discharge
4. Temperature capacity factor r(T): Gaussian fit + linear correction
5. Sensitivity to resistance, capacity and power
6. Notes where the recreation differs from the paper's text

## Model

```
t = C_N · r(T) / 2P · ∫₀^SoC ( V_OC(S) + sqrt(V_OC(S)² − 4RP) ) dS
r(T) = 4/9 · f(T) + 5/9,   f = Gaussian fit to capacity vs temperature
```

Units: `C_N` in Ah, `P` in W, `R` in Ω, so `t` comes out in hours.

## Running

```bash
python -m venv .venv && . .venv/bin/activate
pip install -r requirements.txt
jupyter notebook battery_tte.ipynb
```
