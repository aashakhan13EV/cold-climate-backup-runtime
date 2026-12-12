# Backup runtime of a battery that heats its own enclosure

A quick check of "battery capacity divided by load" can badly overestimate how long a battery carries a remote site through a winter outage. This model couples the effects that a simple estimate misses:
- the enclosure heater is powered by the same battery, but only has to supply the heat that the equipment does not already give off (converter losses, electronics, battery I²R);
- DC-DC converters draw constant power, so current rises as the battery voltage falls;
- available capacity and internal resistance depend on the cell temperature;
- the battery disconnects at a terminal-voltage limit, not at zero charge;
- small auxiliary loads.

## Result of the demo (400 Ah LFP, 1.7 kW radios, -35 C outside, +10 C compartment)

| Estimate | Runtime |
|---|---|
| nameplate energy / radio load | 12.05 h |
| full model but ignoring the heater | 9.83 h |
| full coupled model | 8.82 h (18.85 kWh, heater 215 W average) |

![Runtime against outside temperature](figures/runtime_vs_temperature.png)

## Run
```
pip install -r requirements.txt
python backup_runtime.py
```
Edit the `Site` dataclass for your own battery, enclosure heat-loss coefficient (UA), loads and climate. Use `soh` and `r_factor` for an aged battery.
