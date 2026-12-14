"""Rooms and scenarios for the retrofit proposal's technical appendix.

Three rooms, as defined in ``docs/zcbsl_details.xlsx`` (sheet "room
definitions", 2026-12-14) and the decisions recorded with it:

* **E15** Climate Chamber (Klimakammer).  Houses the Artificial Sun.  Air only.
* **E12** Module Room (Facade).  Its north wall is the test facade, which
  faces E15 and takes the Sun.
* **F12** Module Room (Plenum).

Nothing here changes the physics in :mod:`zcbsl_resize.physics`.  Each room is
an ordinary :class:`~zcbsl_resize.params.ChamberParams`, and the coupling and
the independence checks are composed on top of :func:`compute`.  The baselines
in :mod:`zcbsl_resize.rooms` (the web app and ``study/rooms.yaml``) are left
alone.

How the coupling is represented
-------------------------------
E12 has no outdoor surface: every wall, the roof and the floor are adiabatic.
Its only boundary is the north wall, which faces the climate chamber.  So E12's
"outdoor design condition" *is* E15's air temperature: ``boundary_temp_winter``
is E15's minimum and ``boundary_temp_summer`` its maximum, and the north wall
has ``exposure = 1``.  Worst-case pairing falls out of that directly: E12
heating at its warmest setpoint against E15 at its coldest, cooling at its
coldest against E15 at its warmest.

The Sun's light on that facade enters E12 through ``north_irradiance`` and
``north_shgc``.  For the opaque ETICS variant the same slot carries the
standard opaque solar factor ``g = alpha * U / h_e`` (EN ISO 52016-1), which is
exact for steady state, with ``alpha = 1 - albedo``.

E15 is sized without crediting any light that crosses into E12: the reflective
facade is E15's worst case, and the appendix states the credit separately.

Consequences of that representation: with the tanks switched off the heat pump
model would treat E15's air as outdoor air for E12, so the appendix reports the
tank-connected plant only.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Any

import numpy as np

from . import psychro
from .params import ChamberParams
from .physics import CP_AIR, CP_WATER, RHO_AIR, compute, fastest_ramp_minutes

# --------------------------------------------------------------------------
# Inputs.  Each carries its provenance: GIVEN (from the room sheet or a
# decision in the thread), MEASURED (installed construction), or ASSUMED.
# --------------------------------------------------------------------------

#: E15 interior lining: aluminium bonded to insulated panels. MEASURED
#: (rooms.py), confirmed for E15 on 2026-12-14.
SHELL_KJ_M2K = 7.0

#: Module rooms (E12, F12): CLT interior finish on every surface, adiabatic
#: behind. GIVEN 2026-12-14. Properties ASSUMED as typical spruce CLT:
#: rho ~470 kg/m3, c ~1600 J/kgK, k 0.12 W/mK. Thickness ASSUMED 100 mm; it
#: does not matter for a 2 h ramp, which reaches only ~35 mm into the timber.
CLT_RHO_C = 750.0      # kJ/m3K
CLT_K = 0.12           # W/mK
CLT_THICKNESS = 0.10   # m
#: Whatever sits in front of the CLT (fixtures, panels), kJ/m2K. The model's
#: floor value, not a measurement; the CLT carries the room's capacity.
MODULE_SHELL_KJ_M2K = 1.0

#: Artificial Sun: 1200 W/m2 over a 17 m2 source. GIVEN 2026-12-14.
SUN_SOURCE_W_M2 = 1200.0
SUN_SOURCE_AREA_M2 = 17.0
SUN_LIGHT_W = SUN_SOURCE_W_M2 * SUN_SOURCE_AREA_M2  # 20 400 W

#: Irradiance the Sun puts on E12's facade. ASSUMED: the source intensity, as
#: an upper bound (a collimated beam loses nothing on the way). 500 W/m2 is run
#: as the lower case.
SUN_ON_FACADE_W_M2 = (1200.0, 500.0)

#: E15 equipment including the Sun, per m2 of floor. GIVEN (room sheet).
E15_EQUIPMENT_W_M2 = 300.0

#: Exterior film on E12's facade, inside E15. ASSUMED: still air, as the
#: model's own interior film.
FACADE_FILM_H = 8.0

#: Facade property ranges. GIVEN 2026-12-14: albedo 5-95 %, g across the
#: reasonable spectrum (taken as 0.10-0.80).
GLAZING_U = 1.6
ETICS_U = 0.3
G_RANGE = (0.10, 0.80)
ALBEDO_RANGE = (0.05, 0.95)

#: Winter outdoor design, C. GIVEN (confirmed -8 C).
WINTER_DESIGN_C = -8.0
#: Summer outdoor design temperature used by the model for exterior surfaces,
#: C (rooms.py). MEASURED/rooms.py baseline.
SUMMER_DESIGN_C = 45.0
#: Lab hall around the rooms, C (rooms.py).
LAB_C = 21.0

#: Outdoor-air moisture for the dehumidification design, kg/kg. ASSUMED
#: 12 g/kg pending the SIA 2028 Zurich value (confirmed as the source to use).
OUTDOOR_W_DESIGN = 0.012
#: Outdoor air arrives tempered to 18 C. GIVEN (confirmed).
VENT_SUPPLY_C = 18.0
#: Outdoor air per person, m3/h. GIVEN 2026-12-14 (36 m3/h/person accepted).
OA_PER_PERSON_M3H = 36.0
#: E15 outdoor air, 1/h. ASSUMED: the 2026-09-18 "standing refresh" decision,
#: since the sheet's 1 ACH is recirculation.
E15_OA_ACH = 1.0

#: Atmospheric pressure at Zurich, Pa (rooms.py default).
PRESSURE_PA = 96500.0

#: Radiant panels: 60 % of the ceiling is active. GIVEN. The model expresses
#: radiant area as a share of floor + roof, so 60 % of the ceiling is 30 %.
RADIANT_SHARE_OF_CEILING = 60.0
#: Flux limits, W/m2 of active panel (rooms.yaml: EN 1264 / ISO 11855).
RADIANT_HEAT_LIMIT = 100.0
RADIANT_COOL_LIMIT = 60.0
#: Chilled-water supply below room air at full radiant cooling output, K.
#: ASSUMED: ~6.5 K room-to-panel at 60 W/m2 plus ~1.5 K panel-to-supply.
RADIANT_SUPPLY_BELOW_ROOM_K = 8.0

#: Supply-air temperature difference, K (model default, swept 8-20 in the study).
SUPPLY_DT = 12.0
#: Water-side temperature difference used to state water flows, K. ASSUMED.
WATER_DT = 5.0
#: Safety margin on capacities, % (model default).
MARGIN_PCT = 15.0

VENT_SUPPLY_RH = float(psychro.relative_humidity(VENT_SUPPLY_C, OUTDOOR_W_DESIGN, PRESSURE_PA))


def _adiabatic(params: ChamberParams) -> ChamberParams:
    for wall in ("north", "east", "south", "west", "roof", "floor"):
        params = params.with_surface(
            wall, u_opaque=0.0, u_glazing=0.0, wwr=0.0, shgc=0.0, irradiance=0.0, exposure=0.0,
        )
    return params


def _module_common(width: float, depth: float, height: float) -> ChamberParams:
    volume = width * depth * height
    p = ChamberParams(
        width=width, depth=depth, height=height,
        base_shell_capacity=MODULE_SHELL_KJ_M2K,
        # CLT on every interior surface, with only the depth heat reaches
        # within the ramp counted (mass.py).
        added_mass_coverage=100.0,
        added_mass_rho_c=CLT_RHO_C,
        added_mass_k=CLT_K,
        added_mass_thickness=CLT_THICKNESS,
        boundary_temp_winter=WINTER_DESIGN_C,
        boundary_temp_summer=SUMMER_DESIGN_C,
        surrounding_temp=LAB_C,
        setpoint_min=15.0, setpoint_max=40.0,      # GIVEN (sheet)
        ramp_minutes=120.0,                        # GIVEN (sheet): 2 h
        margin_pct=MARGIN_PCT,
        ach=4 * OA_PER_PERSON_M3H / volume,        # outdoor air for 4 people
        vent_supply_temp=VENT_SUPPLY_C,
        vent_supply_rh=VENT_SUPPLY_RH,
        target_rh=50.0,                            # GIVEN: dehumidification to min RH
        occupants=4.0,                             # GIVEN (sheet)
        equipment_w_per_m2=25.0,                   # GIVEN (sheet), W/m2
        ramp_equipment_pct=100.0,
        radiant_fraction=RADIANT_SHARE_OF_CEILING / 2.0,
        radiant_heat_limit=RADIANT_HEAT_LIMIT,
        radiant_cool_limit=RADIANT_COOL_LIMIT,
        supply_dt=SUPPLY_DT,
        pressure_pa=PRESSURE_PA,
    )
    return _adiabatic(p)


@dataclass(frozen=True)
class Facade:
    """One configuration of E12's test facade."""

    key: str
    label: str
    u: float
    g: float  # glazing SHGC, or the opaque solar factor alpha*U/h_e
    note: str

    @classmethod
    def glazing(cls, g: float) -> "Facade":
        return cls(f"glazing_g{g:.2f}", f"Glazing panel, U {GLAZING_U}, g {g:.2f}", GLAZING_U, g,
                   "Lightweight glazing panel.")

    @classmethod
    def etics(cls, albedo: float) -> "Facade":
        alpha = 1.0 - albedo
        g = alpha * ETICS_U / FACADE_FILM_H
        return cls(f"etics_albedo{albedo:.2f}", f"ETICS, U {ETICS_U}, albedo {albedo:.2f}", ETICS_U, g,
                   f"Opaque: g = (1 - albedo) x U / h_e = {alpha:.2f} x {ETICS_U} / {FACADE_FILM_H} = {g:.4f}.")


FACADES: tuple[Facade, ...] = (
    Facade.glazing(G_RANGE[1]),
    Facade.glazing(G_RANGE[0]),
    Facade.etics(ALBEDO_RANGE[0]),
    Facade.etics(ALBEDO_RANGE[1]),
)


def e15(*, sun_on: bool = True) -> ChamberParams:
    """E15 Climate Chamber. 10.5 x 6.9 x 8.7 m, 0-45 C, 24 h ramp, air only."""
    w, d, h = 10.5, 6.9, 8.7
    floor = w * d
    sun_w_m2 = SUN_LIGHT_W / floor
    other_w_m2 = max(E15_EQUIPMENT_W_M2 - sun_w_m2, 0.0)
    p = ChamberParams(
        width=w, depth=d, height=h,
        base_shell_capacity=SHELL_KJ_M2K,
        added_mass_coverage=0.0,
        boundary_temp_winter=WINTER_DESIGN_C,
        boundary_temp_summer=SUMMER_DESIGN_C,
        surrounding_temp=LAB_C,
        setpoint_min=0.0, setpoint_max=45.0,       # GIVEN (sheet)
        ramp_minutes=24 * 60.0,                    # GIVEN (sheet): 24 h
        margin_pct=MARGIN_PCT,
        ach=E15_OA_ACH,
        vent_supply_temp=VENT_SUPPLY_C,
        vent_supply_rh=VENT_SUPPLY_RH,
        target_rh=50.0,
        occupants=0.0,                             # GIVEN (sheet)
        sensible_per_person=75.0, latent_per_person=45.0,
        # Sun on: the sheet's 300 W/m2, which includes the Sun. Sun off: the
        # heating case credits nothing (conservative).
        equipment_w_per_m2=E15_EQUIPMENT_W_M2 if sun_on else 0.0,
        # During a ramp the Sun is off; the rest of the equipment stays on.
        ramp_equipment_pct=100.0 * other_w_m2 / E15_EQUIPMENT_W_M2 if sun_on else 0.0,
        radiant_fraction=0.0,                      # GIVEN: no radiant system
        supply_dt=SUPPLY_DT,
        pressure_pa=PRESSURE_PA,
    )
    # North, east, west: exterior, 40 % glazed (sheet; rooms.py). North
    # irradiance 400 W/m2 (given in rooms.py); east/west 500 (confirmed).
    for wall, irr in (("north", 400.0), ("east", 500.0), ("west", 500.0)):
        p = p.with_surface(wall, u_opaque=0.9, u_glazing=1.2, wwr=40.0, shgc=0.10,
                           irradiance=irr, exposure=1.0)
    # South: adiabatic except E12's facade (3.1 x 2.6 m). Carried at the
    # glazing panel's U and against the outdoor extremes, which overstates
    # the real swing to E12's 15-40 C by at most ~0.3 kW: conservative.
    south_area = w * h
    interface_pct = 100.0 * (3.1 * 2.6) / south_area
    p = p.with_surface("south", u_opaque=0.0, u_glazing=GLAZING_U, wwr=interface_pct, shgc=0.0,
                       irradiance=0.0, exposure=1.0)
    # Roof exterior and floor on the lab (web app defaults, rooms.py).
    p = p.with_surface("roof", u_opaque=0.40, u_glazing=0.0, wwr=0.0, shgc=0.0, irradiance=0.0, exposure=1.0)
    return p.with_surface("floor", u_opaque=0.05, u_glazing=0.0, wwr=0.0, shgc=0.0, irradiance=0.0, exposure=0.0)


def e12(facade: Facade, *, sun_w_m2: float) -> ChamberParams:
    """E12 Module Room (Facade). 3.1 x 4.8 x 2.6 m. North wall faces E15."""
    p = _module_common(3.1, 4.8, 2.6)
    # E12's "outdoors" is E15: its full 0-45 C range.
    p = p.replace(boundary_temp_winter=0.0, boundary_temp_summer=45.0)
    return p.with_surface("north", u_opaque=0.0, u_glazing=facade.u, wwr=100.0, shgc=facade.g,
                          irradiance=sun_w_m2, exposure=1.0)


def f12() -> ChamberParams:
    """F12 Module Room (Plenum). 3.75 x 4.5 x 5.2 m, adiabatic all round."""
    return _module_common(3.75, 4.5, 5.2)


#: Recirculated air, 1/h. GIVEN (sheet): a floor on supply airflow.
RECIRC_ACH = {"E15": 1.0, "E12": 10.0, "F12": 10.0}


# --------------------------------------------------------------------------
# Composing a scenario
# --------------------------------------------------------------------------

def _f(x: Any) -> float:
    return float(np.asarray(x))


def _water_ls(watts: float) -> float:
    return watts / (CP_WATER * WATER_DT)  # kg/s ~ L/s


def max_rh_for_radiant_cooling(room_c: float) -> float:
    """Highest room RH at which the panels can cool without condensing, %."""
    supply = room_c - RADIANT_SUPPLY_BELOW_ROOM_K
    w = psychro.humidity_ratio(supply, 100.0, PRESSURE_PA)
    return float(psychro.relative_humidity(room_c, w, PRESSURE_PA))


@dataclass
class Scenario:
    """One room in one configuration, with operating and ramp evaluated."""

    room: str
    key: str
    label: str
    operating: ChamberParams          # the experiment: Sun as stated
    ramp: ChamberParams               # the ramp: Sun off, nobody inside
    notes: list[str] = field(default_factory=list)

    def results(self) -> dict[str, Any]:
        op = compute(self.operating)
        rp = compute(self.ramp)
        m = 1.0 + MARGIN_PCT / 100.0
        volume = _f(op["volume"])

        heating_operating = _f(op["heating_operating"])
        cooling_operating = _f(op["cooling_operating"])
        heating_ramp = _f(rp["heating_ramp"])
        cooling_ramp = _f(rp["cooling_ramp"])
        heating_design = max(heating_operating, heating_ramp)
        cooling_design = max(cooling_operating, cooling_ramp)

        # Air alone: the air system carries the full design load.
        rho_cp_dt = RHO_AIR * CP_AIR * SUPPLY_DT
        air_only_flow_m3h = max(heating_design, cooling_design) / rho_cp_dt * 3600.0
        recirc_m3h = RECIRC_ACH[self.room] * volume
        supply_m3h = max(air_only_flow_m3h, recirc_m3h, _f(op["flow_from_ach"]) * 3600.0)

        # Radiant alone.
        rad_heat = _f(op["radiant_capacity_heat"])
        rad_cool = _f(op["radiant_capacity_cool"])
        heating_hold = _f(op["heating_hold"])
        cooling_hold = _f(op["cooling_hold"])
        # Shortest full-span ramp the panels manage alone, with the CLT's
        # participating depth re-evaluated at that longer ramp.
        radiant_only_ramp_h = (_bisect_ramp_hours(self.ramp, rad_heat, "heating_ramp")
                               if rad_heat > 0 else float("nan"))

        latent = _f(op["latent_design"])
        moisture_kg_h = _f(op["latent_hold"]) / 2.45e6 * 3600.0

        return {
            "room": self.room, "scenario": self.key, "label": self.label,
            "volume_m3": volume, "floor_m2": _f(op["floor_area"]),
            "setpoint_min": _f(op["setpoint_min"]), "setpoint_max": _f(op["setpoint_max"]),
            "ramp_h": _f(rp["ramp_minutes"]) / 60.0,
            # components, W, unmargined
            "envelope_heat": _f(op["envelope_heat"]),
            "envelope_cool": _f(op["envelope_cool"]),
            "solar_or_sun_gain": _f(op["solar_gain"]),
            "internal_sensible": _f(op["internal_sensible"]),
            "vent_sensible_heat": _f(op["vent_sensible_heat"]),
            "vent_sensible_cool": _f(op["vent_sensible_cool"]),
            "mass_charging": _f(rp["power_mass"]),
            "c_total_kj_k": _f(rp["c_total"]) / 1000.0,
            # capacities, W, with margin
            "heating_operating": heating_operating, "heating_ramp": heating_ramp,
            "cooling_operating": cooling_operating, "cooling_ramp": cooling_ramp,
            "heating_design": heating_design, "cooling_design": cooling_design,
            "latent_design": latent, "moisture_kg_h": moisture_kg_h,
            "room_dewpoint_c": _f(op["dew_point_c"]),
            "outdoor_air_m3h": _f(op["flow_from_ach"]) * 3600.0,
            # air alone
            "air_only_flow_m3h": air_only_flow_m3h,
            "air_only_ach": air_only_flow_m3h / volume,
            "recirc_m3h": recirc_m3h,
            "recirc_covers_air_only": recirc_m3h >= air_only_flow_m3h,
            "supply_air_design_m3h": supply_m3h,
            "supply_air_heating_c": _f(op["setpoint_max"]) + SUPPLY_DT,
            "supply_air_cooling_c": _f(op["setpoint_min"]) - SUPPLY_DT,
            # radiant alone
            "radiant_area_m2": _f(op["radiant_area_actual"]),
            "radiant_capacity_heat": rad_heat, "radiant_capacity_cool": rad_cool,
            "radiant_only_holds_heating": rad_heat > 0 and heating_hold <= rad_heat,
            "radiant_only_holds_cooling": rad_cool > 0 and cooling_hold <= rad_cool,
            "radiant_only_ramp_h": radiant_only_ramp_h,
            "radiant_cool_max_rh_at_min": max_rh_for_radiant_cooling(_f(op["setpoint_min"])),
            "radiant_cool_max_rh_at_max": max_rh_for_radiant_cooling(_f(op["setpoint_max"])),
            # film
            "film_dt_required": _f(rp["required_air_surface_dt"]),
            "film_ok": bool(np.asarray(rp["film_ok"])),
            "fastest_ramp_h": float(fastest_ramp_minutes(self.ramp)) / 60.0,
            "effective_interior_kj_m2k": (_f(rp["c_shell"]) + _f(rp["c_added"])) / 1000.0 / _f(rp["interior_area"]),
            # plant (tanks on)
            "cop_heating": _f(op["cop_heating"]), "cop_cooling": _f(op["cop_cooling"]),
            "electric_heating": heating_design / _f(op["cop_heating"]),
            # The cooling machine carries sensible and latent together.
            "electric_cooling": (cooling_design + latent) / _f(op["cop_cooling"]),
            # water side at WATER_DT
            "water_ls_heating": _water_ls(heating_design),
            "water_ls_cooling": _water_ls(cooling_design + latent),
            "water_ls_radiant_heat": _water_ls(rad_heat),
            "water_ls_radiant_cool": _water_ls(rad_cool),
        }


def scenarios() -> list[Scenario]:
    out: list[Scenario] = []
    out.append(Scenario("E15", "sun_on", "Sun on (300 W/m2 incl. Sun), reflective facade",
                        e15(sun_on=True), e15(sun_on=True)))
    out.append(Scenario("E15", "sun_off", "Sun off, no equipment credited",
                        e15(sun_on=False), e15(sun_on=False)))
    for irr in SUN_ON_FACADE_W_M2:
        for fac in FACADES:
            out.append(Scenario("E12", f"{fac.key}_sun{int(irr)}",
                                f"{fac.label}, Sun {int(irr)} W/m2 on facade",
                                e12(fac, sun_w_m2=irr), e12(fac, sun_w_m2=0.0), [fac.note]))
    for fac in FACADES:
        out.append(Scenario("E12", f"{fac.key}_sun0", f"{fac.label}, Sun off",
                            e12(fac, sun_w_m2=0.0), e12(fac, sun_w_m2=0.0), [fac.note]))
    out.append(Scenario("F12", "base", "Adiabatic all round", f12(), f12()))
    return out


def run() -> list[dict[str, Any]]:
    return [s.results() for s in scenarios()]


# --------------------------------------------------------------------------
# Third mode: a setpoint change with the Sun on
# --------------------------------------------------------------------------
#
# Hold and ramp leave a gap: during an experiment the chamber air follows a
# daily profile while the Sun is on. On a falling leg the stored heat in the
# room comes out on top of the Sun, so the cooling duty is the hold at the
# leg's end plus the mass discharge. On a rising leg the mass absorbs heat; the
# heating duty is that charge minus whatever the gains already supply.
#
# Lumped model, as in physics.compute: P = C dT/dt + hold(T). The CLT's
# participating depth is evaluated at each leg's own duration.


@dataclass(frozen=True)
class DailyProfile:
    """Chamber air temperature through an experiment day, as (hour, C) points."""

    key: str
    label: str
    points: tuple[tuple[float, float], ...]
    tag: str = "Given"

    def legs(self):
        for (t0, a), (t1, b) in zip(self.points, self.points[1:]):
            yield t0, t1, a, b


#: GIVEN 2026-12-14, as Justin's example day for E15: 0 C at sunrise, 15 C by
#: midday, 5 C by evening. Times 06:00 / 12:00 / 18:00 confirmed 2026-12-14.
E15_DAY = DailyProfile("e15_day", "E15 example day: 0 C at 06:00, 15 C at 12:00, 5 C at 18:00",
                       ((6.0, 0.0), (12.0, 15.0), (18.0, 5.0)))

#: ASSUMED: E12's example day, the same timing and rates within its own
#: 15-40 C range. Accepted as the E12 design day on 2026-12-14.
E12_DAY = DailyProfile("e12_day", "E12 example day (assumed): 15 C at 06:00, 30 C at 12:00, 20 C at 18:00",
                       ((6.0, 15.0), (12.0, 30.0), (18.0, 20.0)), tag="Assumed")


def sun_on_change(room: str, params: ChamberParams, profile: DailyProfile,
                  design: dict[str, float], scenario: str = "") -> list[dict[str, Any]]:
    """Duty on each leg of ``profile`` with every gain on, as the room is run.

    ``design`` carries the room's hold/ramp design heating and cooling, W, so
    each leg can say whether it sets the size.
    """
    m = 1.0 + MARGIN_PCT / 100.0
    rows = []
    for t0, t1, a, b in profile.legs():
        hours = t1 - t0
        lo, hi = min(a, b), max(a, b)
        r = compute(params.replace(setpoint_min=lo, setpoint_max=hi, ramp_minutes=hours * 60.0))
        mass_w = _f(r["power_mass"])                       # C(t) * |dT| / t
        c_j_k = _f(r["c_total"])
        rate = (b - a) / hours                             # K/h, signed
        if b < a:
            # Falling: hold at the cold end with the Sun on, plus the discharge.
            cooling = (_f(r["cooling_hold"]) + mass_w) * m
            heating = 0.0
            spare = design["cooling"] / m - _f(r["cooling_hold"])
            limit_k_h = spare / c_j_k * 3600.0 if spare > 0 else 0.0
        else:
            # Rising: the charge, less what the gains already supply, at the
            # warm end (where losses are largest).
            net = (_f(r["envelope_heat"]) + _f(r["vent_sensible_heat"])
                   - _f(r["internal_sensible"]) + mass_w)
            heating = max(net, 0.0) * m
            cooling = 0.0
            spare = design["heating"] / m - (_f(r["envelope_heat"]) + _f(r["vent_sensible_heat"])
                                             - _f(r["internal_sensible"]))
            limit_k_h = spare / c_j_k * 3600.0 if spare > 0 else 0.0
        rows.append({
            "room": room, "scenario": scenario, "profile": profile.key, "profile_tag": profile.tag,
            "leg": f"{a:g} -> {b:g} C, {t0:02.0f}:00-{t1:02.0f}:00",
            "rate_k_h": rate, "mass_w": mass_w,
            "heating": heating, "cooling": cooling,
            "design_heating": design["heating"], "design_cooling": design["cooling"],
            "sets_size": (heating > design["heating"]) or (cooling > design["cooling"]),
            "max_rate_within_design_k_h": limit_k_h,
        })
    return rows


def sun_on_changes() -> list[dict[str, Any]]:
    """The third mode for E15 (Sun on) and E12 (Sun on its worst facade)."""
    results = run()
    def design(room):
        rs = [r for r in results if r["room"] == room]
        return {"heating": max(r["heating_design"] for r in rs),
                "cooling": max(r["cooling_design"] for r in rs)}
    out = sun_on_change("E15", e15(sun_on=True), E15_DAY, design("E15"), "sun_on")
    for fac in (FACADES[0], FACADES[2]):
        out += sun_on_change("E12", e12(fac, sun_w_m2=SUN_ON_FACADE_W_M2[0]), E12_DAY, design("E12"),
                             f"{fac.key}_sun{int(SUN_ON_FACADE_W_M2[0])}")
    return out


# --------------------------------------------------------------------------
# Operating envelope: what each module-room system can do on its own
# --------------------------------------------------------------------------
#
# Decided 2026-12-14: at the extremes the radiant panels and the air system run
# together, so the air side is sized for the design load less what the panels
# carry. Each system alone then has a smaller envelope, and that envelope is
# part of what the lab offers as a research facility. Capacities here carry
# the same 15 % margin as the design figures.


def _bisect_ramp_hours(params: ChamberParams, capacity_w: float, key: str) -> float:
    """Shortest 15->40 C ramp (h) whose margined demand fits ``capacity_w``."""
    def need(hours):
        return _f(compute(params.replace(ramp_minutes=hours * 60.0))[key])
    lo, hi = 0.05, 500.0
    if need(hi) > capacity_w:
        return float("inf")
    for _ in range(60):
        mid = (lo * hi) ** 0.5
        if need(mid) > capacity_w:
            lo = mid
        else:
            hi = mid
    return hi


def operating_envelope() -> list[dict[str, Any]]:
    """Per module room: the air side sized for simultaneous operation, and what
    each system can do alone."""
    m = 1.0 + MARGIN_PCT / 100.0
    results = run()
    changes = sun_on_changes()
    out = []
    for room, ramp_params, sun_params in (
        ("E12", e12(FACADES[0], sun_w_m2=0.0), e12(FACADES[0], sun_w_m2=SUN_ON_FACADE_W_M2[0])),
        ("F12", f12(), f12()),
    ):
        rs = [r for r in results if r["room"] == room]
        heat = max(r["heating_design"] for r in rs)
        cool = max([r["cooling_design"] for r in rs] + [c["cooling"] for c in changes if c["room"] == room])
        rad_h, rad_c = rs[0]["radiant_capacity_heat"], rs[0]["radiant_capacity_cool"]
        air_h, air_c = heat - rad_h, cool - rad_c
        rho_cp_dt = RHO_AIR * CP_AIR * SUPPLY_DT
        air_flow = max(air_h, air_c) / rho_cp_dt * 3600.0
        volume = rs[0]["volume_m3"]

        # Fastest full-span ramp on each system alone (Sun off, as any ramp).
        ramp_air_h = _bisect_ramp_hours(ramp_params, air_h, "heating_ramp")
        ramp_air_c = _bisect_ramp_hours(ramp_params, air_c, "cooling_ramp")
        ramp_rad_h = _bisect_ramp_hours(ramp_params, rad_h, "heating_ramp")
        ramp_rad_c = _bisect_ramp_hours(ramp_params, rad_c, "cooling_ramp")

        # Largest Sun gain through the facade the air alone can hold at 15 C.
        base = compute(sun_params.replace(north_irradiance=0.0))
        base_cool = _f(base["cooling_operating"])
        facade = 3.1 * 2.6 if room == "E12" else 0.0
        sun_air_w_m2 = max(air_c - base_cool, 0.0) / m / facade if facade else float("nan")
        both_c = air_c + rad_c
        sun_both_w_m2 = max(both_c - base_cool, 0.0) / m / facade if facade else float("nan")

        hold_cool_sun_off = _f(base["cooling_hold"])
        out.append({
            "room": room, "volume_m3": volume,
            "design_heating": heat, "design_cooling": cool,
            "radiant_heat": rad_h, "radiant_cool": rad_c,
            "air_heat": air_h, "air_cool": air_c,
            "air_flow_m3h": air_flow, "air_ach": air_flow / volume,
            "ramp_both_h": a_ramp(rs),
            "ramp_air_heat_h": ramp_air_h, "ramp_air_cool_h": ramp_air_c,
            "ramp_radiant_heat_h": ramp_rad_h, "ramp_radiant_cool_h": ramp_rad_c,
            "radiant_holds_sun_off_cooling": hold_cool_sun_off * m <= rad_c,
            "radiant_cool_spare_w": rad_c - hold_cool_sun_off * m,
            "sun_transmitted_air_alone_w_m2": sun_air_w_m2,
            "sun_transmitted_both_w_m2": sun_both_w_m2,
            "radiant_cool_max_rh_15": max_rh_for_radiant_cooling(15.0),
            "radiant_cool_max_rh_40": max_rh_for_radiant_cooling(40.0),
        })
    return out


def a_ramp(rs: list[dict[str, Any]]) -> float:
    return rs[0]["ramp_h"]
