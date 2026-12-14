### Design capacities per room (worst case across scenarios and all three modes, 15 % margin included)

| Room | Heating kW | Sensible cooling kW | Latent kW | Total cooling kW | Supply air m³/h | Outdoor air m³/h | Radiant heat kW | Radiant cool kW | Dehum. dewpoint °C | Water L/s heat / cool | Electric kW heat / cool |
|---|---|---|---|---|---|---|---|---|---|---|---|
| E15 | 24.68 | 47.22 | 5.93 | 53.16 | 11747 | 630 | 0.00 | 0.00 | -8.2 | 1.18 / 2.54 | 4.89 / 11.53 |
| E12 | 7.27 | 11.24 | 1.08 | 12.32 | 2664 | 144 | 0.89 | 0.54 | 4.7 | 0.35 / 0.59 | 1.24 / 1.17 |
| F12 | 10.78 | 10.69 | 1.08 | 11.77 | 2509 | 144 | 1.01 | 0.61 | 4.7 | 0.51 / 0.56 | 1.84 / 1.12 |

### Sun-on setpoint change (third mode)

| Room | Scenario | Leg | Rate K/h | Mass kW | Heating kW | Cooling kW | Against hold/ramp design | Fastest rate within hold/ramp design, K/h |
|---|---|---|---|---|---|---|---|---|
| E15 | sun_on | 0 -> 15 C, 06:00-12:00 | +2.50 | 2.70 | 0.00 | 0.00 | within hold/ramp | 35.07 |
| E15 | sun_on | 15 -> 5 C, 12:00-18:00 | -1.67 | 1.80 | 0.00 | 46.58 | within hold/ramp | 2.18 |
| E12 | glazing_g0.80_sun1200 | 15 -> 30 C, 06:00-12:00 (assumed profile) | +2.50 | 1.71 | 2.31 | 0.00 | within hold/ramp | 8.80 |
| E12 | glazing_g0.80_sun1200 | 30 -> 20 C, 12:00-18:00 (assumed profile) | -1.67 | 1.14 | 0.00 | 11.24 | **sets the size** | 0.45 |
| E12 | etics_albedo0.05_sun1200 | 15 -> 30 C, 06:00-12:00 (assumed profile) | +2.50 | 1.71 | 1.95 | 0.00 | within hold/ramp | 9.26 |
| E12 | etics_albedo0.05_sun1200 | 30 -> 20 C, 12:00-18:00 (assumed profile) | -1.67 | 1.14 | 0.00 | 2.44 | within hold/ramp | 11.62 |

### Load components and modes per scenario (kW)

Components are unmargined; mode totals include the 15 % margin. Ramp is evaluated with the Sun off and nobody inside.

| Room | Scenario | Envelope heat | Envelope cool | of which Sun/solar | Internal | Outdoor air heat | Outdoor air cool | Mass charging | Heating operating | Heating ramp | Cooling operating | Cooling ramp |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| E15 | Sun on (300 W/m2 incl. Sun), reflective facade | 13.74 | 15.53 | 3.86 | 21.73 | 5.70 | 3.80 | 2.03 | 0.00 | 23.15 | 47.22 | 26.09 |
| E15 | Sun off, no equipment credited | 13.74 | 15.53 | 3.86 | 0.00 | 5.70 | 3.80 | 2.03 | 22.35 | 24.68 | 22.23 | 24.56 |
| E12 | Glazing panel, U 1.6, g 0.80, Sun 1200 W/m2 on facade | 0.52 | 8.12 | 7.74 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 10.28 | 6.93 |
| E12 | Glazing panel, U 1.6, g 0.10, Sun 1200 W/m2 on facade | 0.52 | 1.35 | 0.97 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 2.50 | 6.93 |
| E12 | ETICS, U 0.3, albedo 0.05, Sun 1200 W/m2 on facade | 0.10 | 0.42 | 0.34 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.42 | 6.56 |
| E12 | ETICS, U 0.3, albedo 0.95, Sun 1200 W/m2 on facade | 0.10 | 0.09 | 0.02 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.04 | 6.56 |
| E12 | Glazing panel, U 1.6, g 0.80, Sun 500 W/m2 on facade | 0.52 | 3.61 | 3.22 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 5.09 | 6.93 |
| E12 | Glazing panel, U 1.6, g 0.10, Sun 500 W/m2 on facade | 0.52 | 0.79 | 0.40 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 1.85 | 6.93 |
| E12 | ETICS, U 0.3, albedo 0.05, Sun 500 W/m2 on facade | 0.10 | 0.22 | 0.14 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.19 | 6.56 |
| E12 | ETICS, U 0.3, albedo 0.95, Sun 500 W/m2 on facade | 0.10 | 0.08 | 0.01 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.03 | 6.56 |
| E12 | Glazing panel, U 1.6, g 0.80, Sun off | 0.52 | 0.39 | 0.00 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 1.38 | 6.93 |
| E12 | Glazing panel, U 1.6, g 0.10, Sun off | 0.52 | 0.39 | 0.00 | 0.67 | 1.06 | 0.14 | 5.12 | 1.04 | 7.27 | 1.38 | 6.93 |
| E12 | ETICS, U 0.3, albedo 0.05, Sun off | 0.10 | 0.07 | 0.00 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.02 | 6.56 |
| E12 | ETICS, U 0.3, albedo 0.95, Sun off | 0.10 | 0.07 | 0.00 | 0.67 | 1.06 | 0.14 | 5.12 | 0.56 | 6.79 | 1.02 | 6.56 |
| F12 | Adiabatic all round | 0.00 | 0.00 | 0.00 | 0.72 | 1.06 | 0.14 | 8.73 | 0.39 | 10.78 | 1.00 | 10.69 |

### Can each module-room system run the room alone?

Air alone carries the full design load at a 12 K supply ΔT; the 10 ACH recirculation is compared against that. Radiant alone is the panels at 60 W/m² cooling and 100 W/m² heating over 60 % of the ceiling.

| Room | Scenario | Air-only flow m³/h | Air-only ACH | 10 ACH enough? | Radiant holds heating? | Radiant holds cooling? | Radiant-only 15→40 °C ramp, h |
|---|---|---|---|---|---|---|---|
| E12 | Glazing panel, U 1.6, g 0.80, Sun 1200 W/m2 on facade | 2558 | 66.1 | **no** | **no** | **no** | never |
| E12 | Glazing panel, U 1.6, g 0.10, Sun 1200 W/m2 on facade | 1809 | 46.8 | **no** | **no** | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.05, Sun 1200 W/m2 on facade | 1689 | 43.7 | **no** | yes | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.95, Sun 1200 W/m2 on facade | 1689 | 43.7 | **no** | yes | **no** | never |
| E12 | Glazing panel, U 1.6, g 0.80, Sun 500 W/m2 on facade | 1809 | 46.8 | **no** | **no** | **no** | never |
| E12 | Glazing panel, U 1.6, g 0.10, Sun 500 W/m2 on facade | 1809 | 46.8 | **no** | **no** | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.05, Sun 500 W/m2 on facade | 1689 | 43.7 | **no** | yes | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.95, Sun 500 W/m2 on facade | 1689 | 43.7 | **no** | yes | **no** | never |
| E12 | Glazing panel, U 1.6, g 0.80, Sun off | 1809 | 46.8 | **no** | **no** | **no** | never |
| E12 | Glazing panel, U 1.6, g 0.10, Sun off | 1809 | 46.8 | **no** | **no** | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.05, Sun off | 1689 | 43.7 | **no** | yes | **no** | never |
| E12 | ETICS, U 0.3, albedo 0.95, Sun off | 1689 | 43.7 | **no** | yes | **no** | never |
| F12 | Adiabatic all round | 2681 | 30.5 | **no** | yes | **no** | 264.8 |

### Operating envelope of the module rooms

| Room | Systems running | Heating kW | Cooling kW | Fastest 15↔40 °C ramp | Sun on the facade |
|---|---|---|---|---|---|
| E12 | Both together (design) | 7.27 | 11.24 | 2.0 h | any facade, incl. the evening cool-down |
| E12 | Air alone (2664 m³/h, 69 ACH) | 6.38 | 10.71 | 2.7 h up / 0.8 h down | holds up to 1006 W/m² transmitted (g × irradiance) |
| E12 | Radiant alone (60 % of ceiling) | 0.89 | 0.54 | never up / never down | no; cooling only below 59-64 % RH and 0.54 kW of gains |
| F12 | Both together (design) | 10.78 | 10.69 | 2.0 h | any facade, incl. the evening cool-down |
| F12 | Air alone (2509 m³/h, 29 ACH) | 9.76 | 10.09 | 2.4 h up / 2.2 h down | n/a |
| F12 | Radiant alone (60 % of ceiling) | 1.01 | 0.61 | 264.8 h up / never down | no; cooling only below 59-64 % RH and 0.61 kW of gains |

### Highest room RH at which the panels may cool without condensing

Chilled-water supply taken 8 K below room air at full output.

| Room °C | Max RH % |
|---|---|
| 15 | 59 |
| 20 | 60 |
| 25 | 61 |
| 30 | 62 |
| 35 | 63 |
| 40 | 64 |
