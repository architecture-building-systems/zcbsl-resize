"""Hand checks of the appendix rooms: one scenario per room, from first principles.

Each number here is worked out on paper from the room sheet, without calling
into physics.py, so a change in the model that moves an appendix figure fails
here rather than silently changing the proposal.
"""

import math

import pytest

from zcbsl_resize import appendix as a

RHO_CP = 1.2 * 1005.0
M = 1.15


def _by(room, scenario):
    return next(r for r in a.run() if r["room"] == room and r["scenario"] == scenario)


def test_f12_heating_ramp_by_hand():
    w, d, h = 3.75, 4.5, 5.2
    vol = w * d * h
    area = 2 * (w * h + d * h + w * d)
    # CLT: participating depth for a linear ramp, 4/(3 sqrt(pi)) sqrt(alpha t)
    alpha = 0.12 / 750e3
    depth = 4.0 / (3.0 * math.sqrt(math.pi)) * math.sqrt(alpha * 7200.0)
    c = RHO_CP * vol + (1000.0 + 750e3 * depth) * area   # J/K
    mass = c * (40 - 15) / 7200.0                        # W
    vent = 144.0 / 3600.0 * RHO_CP * (40 - 18)           # outdoor air at 18 C to 40 C
    equipment = 25.0 * w * d                             # stays on during a ramp
    expected = (mass + vent - equipment) * M
    assert _by("F12", "base")["heating_ramp"] == pytest.approx(expected, rel=1e-6)


def test_e12_worst_glazed_cooling_by_hand():
    facade = 3.1 * 2.6
    conduction = 1.6 * facade * (45 - 15)                # E15 at 45 C, E12 at 15 C
    sun = 0.80 * facade * 1200.0
    internal = 4 * 75.0 + 25.0 * 3.1 * 4.8
    vent = 144.0 / 3600.0 * RHO_CP * (18 - 15)
    expected = (conduction + sun + internal + vent) * M
    assert _by("E12", "glazing_g0.80_sun1200")["cooling_operating"] == pytest.approx(expected, rel=1e-6)
    assert expected == pytest.approx(10282.4, abs=1.0)


def test_etics_solar_factor_is_alpha_u_over_h():
    f = a.Facade.etics(0.05)
    assert f.g == pytest.approx(0.95 * 0.3 / 8.0)


def test_e15_sun_on_cooling_by_hand():
    w, d, h = 10.5, 6.9, 8.7
    ext = 0.0
    solar = 0.0
    for length, irr in ((w, 400.0), (d, 500.0), (d, 500.0)):
        area = length * h
        glazed, opaque = 0.4 * area, 0.6 * area
        ext += (0.9 * opaque + 1.2 * glazed) * (45 - 0)
        solar += 0.10 * glazed * irr
    interface = 1.6 * 3.1 * 2.6 * (45 - 0)
    roof = 0.40 * w * d * (45 - 0)
    floor = 0.05 * w * d * (21 - 0)
    internal = 300.0 * w * d
    vent = 1.0 * w * d * h / 3600.0 * RHO_CP * (18 - 0)
    expected = (ext + solar + interface + roof + floor + internal + vent) * M
    assert _by("E15", "sun_on")["cooling_operating"] == pytest.approx(expected, rel=1e-6)


def test_e15_is_air_only():
    for r in a.run():
        if r["room"] == "E15":
            assert r["radiant_capacity_heat"] == 0.0
            assert r["radiant_capacity_cool"] == 0.0


def test_module_radiant_area_is_sixty_percent_of_the_ceiling():
    r = _by("F12", "base")
    assert r["radiant_area_m2"] == pytest.approx(0.6 * 3.75 * 4.5)


def test_outdoor_air_is_36_m3h_per_person():
    assert _by("F12", "base")["outdoor_air_m3h"] == pytest.approx(144.0)
    assert _by("E12", "glazing_g0.80_sun0")["outdoor_air_m3h"] == pytest.approx(144.0)


def test_supply_air_is_never_below_recirculation():
    for r in a.run():
        assert r["supply_air_design_m3h"] >= r["recirc_m3h"] - 1e-9
        assert r["supply_air_design_m3h"] >= r["air_only_flow_m3h"] - 1e-9


def test_sun_is_off_during_the_ramp():
    on, off = _by("E12", "glazing_g0.80_sun1200"), _by("E12", "glazing_g0.80_sun0")
    assert on["cooling_ramp"] == pytest.approx(off["cooling_ramp"])


def test_radiant_cooling_rh_limit_is_the_supply_dewpoint():
    from zcbsl_resize import psychro
    rh = a.max_rh_for_radiant_cooling(15.0)
    assert psychro.dew_point(15.0, rh, a.PRESSURE_PA) == pytest.approx(15.0 - 8.0, abs=0.01)


def test_clt_thickness_does_not_matter_for_a_2h_ramp():
    alpha = 0.12 / 750e3
    depth = 4.0 / (3.0 * math.sqrt(math.pi)) * math.sqrt(alpha * 7200.0)
    assert depth < 0.05 < a.CLT_THICKNESS


def test_e15_keeps_the_aluminium_lining():
    r = _by("E15", "sun_on")
    assert r["effective_interior_kj_m2k"] == pytest.approx(7.0)


def test_e15_evening_cooldown_with_the_sun_on_by_hand():
    """15 -> 5 C over 6 h with the Sun on: hold at 5 C plus the mass discharge."""
    w, d, h = 10.5, 6.9, 8.7
    vol, area = w * d * h, 2 * (w * h + d * h + w * d)
    c = RHO_CP * vol + 7000.0 * area
    leg = next(x for x in a.sun_on_changes() if x["room"] == "E15" and x["rate_k_h"] < 0)
    assert leg["mass_w"] == pytest.approx(c * 10.0 / (6 * 3600.0), rel=1e-6)
    hold_5 = a.compute(a.e15(sun_on=True).replace(setpoint_min=5.0, setpoint_max=15.0))["cooling_hold"]
    assert leg["cooling"] == pytest.approx((float(hold_5) + leg["mass_w"]) * M, rel=1e-6)


def test_daily_profile_legs_follow_the_points():
    legs = list(a.E15_DAY.legs())
    assert legs == [(6.0, 12.0, 0.0, 15.0), (12.0, 18.0, 15.0, 5.0)]


def test_air_plus_radiant_is_the_design_at_the_extremes():
    for e in a.operating_envelope():
        assert e["air_heat"] + e["radiant_heat"] == pytest.approx(e["design_heating"])
        assert e["air_cool"] + e["radiant_cool"] == pytest.approx(e["design_cooling"])
        # A system alone is never faster than both together.
        assert e["ramp_air_heat_h"] >= e["ramp_both_h"] - 1e-6
