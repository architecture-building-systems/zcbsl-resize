"""Generate every table in the technical appendix from the model.

    PYTHONPATH=src python appendix/build_appendix.py

Writes ``appendix/results.csv`` (every scenario, every output) and
``appendix/tables.md`` (the tables as they appear in the appendix).  Nothing in
the appendix is typed by hand: if a number there disagrees with this script's
output, the appendix is stale.
"""

from __future__ import annotations

import csv
import math
from pathlib import Path

from zcbsl_resize import appendix as a

OUT = Path(__file__).resolve().parent


def kw(w: float) -> str:
    return f"{w / 1000:.2f}"


def yn(b: bool) -> str:
    return "yes" if b else "**no**"


def num(x: float, d: int = 1) -> str:
    if isinstance(x, float) and math.isinf(x):
        return "never"
    if isinstance(x, float) and math.isnan(x):
        return "n/a"
    return f"{x:.{d}f}"


def table(header: list[str], rows: list[list[str]]) -> str:
    lines = ["| " + " | ".join(header) + " |", "|" + "|".join("---" for _ in header) + "|"]
    lines += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(lines)


def governing(results: list[dict], changes: list[dict], room: str) -> dict:
    """Worst case per room across hold, ramp and the Sun-on setpoint change."""
    rs = [r for r in results if r["room"] == room]
    g = dict(rs[0])
    for key in ("heating_design", "cooling_design", "latent_design"):
        g[key] = max(r[key] for r in rs)
    cs = [c for c in changes if c["room"] == room]
    g["heating_set_by"] = "hold/ramp"
    g["cooling_set_by"] = "hold/ramp"
    for c in cs:
        if c["heating"] > g["heating_design"]:
            g["heating_design"], g["heating_set_by"] = c["heating"], "Sun-on change " + c["leg"]
        if c["cooling"] > g["cooling_design"]:
            g["cooling_design"], g["cooling_set_by"] = c["cooling"], "Sun-on change " + c["leg"]
    # Everything derived from the design duty follows it. At the extremes the
    # panels and the air run together (decided 2026-12-14), so the air side
    # carries the design less the panels' capacity.
    rho_cp_dt = 1.2 * 1005.0 * a.SUPPLY_DT
    g["air_only_flow_m3h"] = max(g["heating_design"] - g["radiant_capacity_heat"],
                                 g["cooling_design"] - g["radiant_capacity_cool"]) / rho_cp_dt * 3600.0
    g["supply_air_design_m3h"] = max(g["air_only_flow_m3h"], g["recirc_m3h"], g["outdoor_air_m3h"])
    g["electric_heating"] = g["heating_design"] / g["cop_heating"]
    g["electric_cooling"] = (g["cooling_design"] + g["latent_design"]) / g["cop_cooling"]
    g["water_ls_heating"] = g["heating_design"] / (4186.0 * a.WATER_DT)
    g["water_ls_cooling"] = (g["cooling_design"] + g["latent_design"]) / (4186.0 * a.WATER_DT)
    return g


def main() -> None:
    results = a.run()
    changes = a.sun_on_changes()

    with (OUT / "results.csv").open("w", newline="", encoding="utf-8") as fh:
        writer = csv.DictWriter(fh, fieldnames=list(results[0]))
        writer.writeheader()
        writer.writerows(results)

    parts: list[str] = []

    # ---- design summary ----------------------------------------------------
    rows = []
    for room in ("E15", "E12", "F12"):
        g = governing(results, changes, room)
        rows.append([
            room, kw(g["heating_design"]), kw(g["cooling_design"]), kw(g["latent_design"]),
            kw(g["cooling_design"] + g["latent_design"]),
            f"{g['supply_air_design_m3h']:.0f}", f"{g['outdoor_air_m3h']:.0f}",
            kw(g["radiant_capacity_heat"]), kw(g["radiant_capacity_cool"]),
            f"{g['room_dewpoint_c']:.1f}",
            f"{g['water_ls_heating']:.2f} / {g['water_ls_cooling']:.2f}",
            kw(g["electric_heating"]) + " / " + kw(g["electric_cooling"]),
        ])
    parts.append("### Design capacities per room (worst case across scenarios and all three modes, 15 % margin included)\n\n" + table(
        ["Room", "Heating kW", "Sensible cooling kW", "Latent kW", "Total cooling kW",
         "Supply air m³/h", "Outdoor air m³/h", "Radiant heat kW", "Radiant cool kW",
         "Dehum. dewpoint °C", "Water L/s heat / cool", "Electric kW heat / cool"], rows))

    rows = [[c["room"], c["scenario"], c["leg"] + (" (assumed profile)" if c["profile_tag"] == "Assumed" else ""),
             f"{c['rate_k_h']:+.2f}", kw(c["mass_w"]), kw(c["heating"]), kw(c["cooling"]),
             yn(not c["sets_size"]).replace("yes", "within hold/ramp").replace("**no**", "**sets the size**"),
             f"{c['max_rate_within_design_k_h']:.2f}"] for c in changes]
    parts.append("### Sun-on setpoint change (third mode)\n\n" + table(
        ["Room", "Scenario", "Leg", "Rate K/h", "Mass kW", "Heating kW", "Cooling kW",
         "Against hold/ramp design", "Fastest rate within hold/ramp design, K/h"], rows))

    # ---- per-scenario breakdown -------------------------------------------
    rows = []
    for r in results:
        rows.append([
            r["room"], r["label"],
            kw(r["envelope_heat"]), kw(r["envelope_cool"]), kw(r["solar_or_sun_gain"]),
            kw(r["internal_sensible"]), kw(r["vent_sensible_heat"]), kw(r["vent_sensible_cool"]),
            kw(r["mass_charging"]),
            kw(r["heating_operating"]), kw(r["heating_ramp"]),
            kw(r["cooling_operating"]), kw(r["cooling_ramp"]),
        ])
    parts.append("### Load components and modes per scenario (kW)\n\nComponents are unmargined; mode totals include the 15 % margin. Ramp is evaluated with the Sun off and nobody inside.\n\n" + table(
        ["Room", "Scenario", "Envelope heat", "Envelope cool", "of which Sun/solar",
         "Internal", "Outdoor air heat", "Outdoor air cool", "Mass charging",
         "Heating operating", "Heating ramp", "Cooling operating", "Cooling ramp"], rows))

    # ---- independence -----------------------------------------------------
    rows = []
    for r in results:
        if r["room"] == "E15":
            continue
        rows.append([
            r["room"], r["label"],
            f"{r['air_only_flow_m3h']:.0f}", f"{r['air_only_ach']:.1f}", yn(r["recirc_covers_air_only"]),
            yn(r["radiant_only_holds_heating"]), yn(r["radiant_only_holds_cooling"]),
            num(r["radiant_only_ramp_h"]),
        ])
    parts.append("### Can each module-room system run the room alone?\n\nAir alone carries the full design load at a "
                 f"{a.SUPPLY_DT:.0f} K supply ΔT; the 10 ACH recirculation is compared against that. Radiant alone is the "
                 f"panels at {a.RADIANT_COOL_LIMIT:.0f} W/m² cooling and {a.RADIANT_HEAT_LIMIT:.0f} W/m² heating over 60 % of the ceiling.\n\n" + table(
        ["Room", "Scenario", "Air-only flow m³/h", "Air-only ACH", "10 ACH enough?",
         "Radiant holds heating?", "Radiant holds cooling?", "Radiant-only 15→40 °C ramp, h"], rows))

    env = a.operating_envelope()
    def h(x):
        return "never" if math.isinf(x) else f"{x:.1f} h"
    rows = []
    for e in env:
        rows += [
            [e["room"], "Both together (design)", kw(e["radiant_heat"] + e["air_heat"]), kw(e["radiant_cool"] + e["air_cool"]),
             "2.0 h", "any facade, incl. the evening cool-down"],
            [e["room"], f"Air alone ({e['air_flow_m3h']:.0f} m³/h, {e['air_ach']:.0f} ACH)", kw(e["air_heat"]), kw(e["air_cool"]),
             f"{h(e['ramp_air_heat_h'])} up / {h(e['ramp_air_cool_h'])} down",
             (f"holds up to {e['sun_transmitted_air_alone_w_m2']:.0f} W/m² transmitted (g × irradiance)" if e["room"] == "E12" else "n/a")],
            [e["room"], "Radiant alone (60 % of ceiling)", kw(e["radiant_heat"]), kw(e["radiant_cool"]),
             f"{h(e['ramp_radiant_heat_h'])} up / {h(e['ramp_radiant_cool_h'])} down",
             f"no; cooling only below {e['radiant_cool_max_rh_15']:.0f}-{e['radiant_cool_max_rh_40']:.0f} % RH and "
             f"{kw(e['radiant_cool'])} kW of gains"],
        ]
    parts.append("### Operating envelope of the module rooms\n\n" + table(
        ["Room", "Systems running", "Heating kW", "Cooling kW", "Fastest 15↔40 °C ramp", "Sun on the facade"], rows))

    rh = [[f"{t:.0f}", f"{a.max_rh_for_radiant_cooling(t):.0f}"] for t in (15.0, 20.0, 25.0, 30.0, 35.0, 40.0)]
    parts.append("### Highest room RH at which the panels may cool without condensing\n\nChilled-water supply taken "
                 f"{a.RADIANT_SUPPLY_BELOW_ROOM_K:.0f} K below room air at full output.\n\n" + table(["Room °C", "Max RH %"], rh))

    (OUT / "tables.md").write_text("\n\n".join(parts) + "\n", encoding="utf-8")
    print(f"wrote {OUT / 'results.csv'} and {OUT / 'tables.md'}")


if __name__ == "__main__":
    main()
