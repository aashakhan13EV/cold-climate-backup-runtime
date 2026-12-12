"""Backup runtime of a battery that also powers its own enclosure heater.

During a grid outage the battery feeds constant-power loads (DC-DC converters), auxiliary
loads and a thermostat-controlled heater that keeps the battery compartment at its setpoint.
Heat given off inside the enclosure (converter losses, electronics, battery I^2R) reduces
what the heater has to supply. Available capacity and internal resistance depend on the cell
temperature. The battery is disconnected when its terminal voltage falls below the
low-voltage disconnect (LVD).
"""
from dataclasses import dataclass, field
import numpy as np

SOC = [0, 2.5, 5, 7.5, 10, 15, 20, 25, 30, 35, 40, 45, 50, 55, 60, 65, 70, 75, 80, 85, 90, 95, 97.5, 100]
OCV = [2.700, 2.950, 3.080, 3.150, 3.195, 3.225, 3.248, 3.266, 3.280, 3.287, 3.291, 3.294, 3.296,
       3.298, 3.301, 3.318, 3.329, 3.331, 3.332, 3.333, 3.334, 3.336, 3.345, 3.400]
T_TAB = [-20, -10, 0, 10, 25]
CAP_FACTOR = [0.62, 0.76, 0.86, 0.93, 1.00]
R_TAB_MOHM = [62.0, 38.0, 24.0, 17.0, 12.0]


@dataclass
class Site:
    capacity_ah: float = 400.0
    cells: int = 16
    soh: float = 1.0                 # measured capacity / rated capacity
    r_factor: float = 1.0            # measured resistance / new resistance
    setpoint_c: float = 10.0
    ua_w_per_k: float = 9.0
    outside_c: float = -35.0
    radio_w: float = 1700.0
    converter_eff: float = 0.94
    aux_inside_w: float = 53.0       # controller, network terminal (inside the enclosure)
    aux_outside_w: float = 60.0      # e.g. tower light (outside)
    lvd_v: float = 46.0
    heater_rated_w: float = 450.0
    heater_rated_v: float = 48.0


def runtime(s: Site, include_heater=True, dt=10.0):
    q = s.capacity_ah * s.soh * np.interp(s.setpoint_c, T_TAB, CAP_FACTOR)
    r = np.interp(s.setpoint_c, T_TAB, R_TAB_MOHM) * s.r_factor / 1000
    r_heater = s.heater_rated_v ** 2 / s.heater_rated_w
    soc, t, e_kwh, i, heater_energy = 100.0, 0.0, 0.0, 0.0, 0.0
    p_conv = s.radio_w / s.converter_eff
    while True:
        e = s.cells * np.interp(soc, SOC, OCV)
        gains = (p_conv - s.radio_w) + s.aux_inside_w + i * i * r
        need = max(0.0, s.ua_w_per_k * (s.setpoint_c - s.outside_c) - gains) if include_heater else 0.0
        p = p_conv + s.aux_inside_w + s.aux_outside_w + need
        disc = e * e - 4 * r * p
        if disc < 0:
            break
        i = (e - np.sqrt(disc)) / (2 * r)
        v = e - i * r
        if v < s.lvd_v or need > v * v / r_heater:
            break
        soc -= i * dt / 3600 / q * 100
        t += dt
        e_kwh += v * i * dt / 3.6e6
        heater_energy += need * dt
    return dict(hours=t / 3600, energy_kwh=e_kwh, mean_heater_w=heater_energy / max(t, 1), end_soc=soc)


if __name__ == "__main__":
    import os
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    os.makedirs("figures", exist_ok=True)
    base = Site()
    nameplate = base.capacity_ah * 51.2 / base.radio_w
    full = runtime(base)
    no_heat = runtime(base, include_heater=False)
    print(f"nameplate estimate     : {nameplate:.2f} h")
    print(f"ignoring heater draw   : {no_heat['hours']:.2f} h")
    print(f"full coupled model     : {full['hours']:.2f} h, {full['energy_kwh']:.2f} kWh, "
          f"mean heater {full['mean_heater_w']:.0f} W")

    outs = np.arange(-40, 1, 5)
    hours = [runtime(Site(outside_c=float(o)))["hours"] for o in outs]
    fig, ax = plt.subplots(figsize=(7, 4))
    ax.plot(outs, hours, marker="o", label="coupled model")
    ax.axhline(nameplate, ls="--", color="grey", label="nameplate estimate")
    ax.set_xlabel("outside temperature (C)")
    ax.set_ylabel("runtime to LVD (h)")
    ax.set_title("Backup runtime against outside temperature")
    ax.legend()
    fig.tight_layout()
    fig.savefig("figures/runtime_vs_temperature.png", dpi=130)
