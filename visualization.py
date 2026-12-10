"""Minimal soil-profile schematic used to interpret the model output."""

import random
import dearpygui.dearpygui as dpg

_RNG = random.Random(42)
_GRAINS = [(_RNG.random(), _RNG.random(), _RNG.choice(((40, 30, 20, 65), (245, 240, 230, 55)))) for _ in range(220)]
_PEBBLES = [(_RNG.random(), _RNG.uniform(0.35, 0.96), _RNG.uniform(1.8, 3.8)) for _ in range(40)]
_PLANTS = [(_RNG.uniform(-4, 4), _RNG.uniform(0.88, 1.04)) for _ in range(9)]
_LEACH = [(_RNG.random(), _RNG.random()) for _ in range(60)]


def _topsoil_rgba(ph, soc_pct):
    c1, c2, c3 = (188, 86, 44), (88, 58, 38), (165, 155, 140)
    if ph <= 4.5:
        rgb = c1
    else:
        a, b, t = (c1, c2, (ph - 4.5) / 1.7) if ph <= 6.2 else (c2, c3, min(1.0, (ph - 6.2) / 1.3))
        rgb = tuple(u + (v - u) * t for u, v in zip(a, b))
    dark = max(0.75, min(1.08, 1.08 - (soc_pct - 0.3) * 0.25))
    return tuple(max(20, min(240, int(c * dark))) for c in rgb) + (255,)


def draw_soil_profile(tag, res, lime_mode, soc_pct):
    """Draw a soil profile: plants scale with predicted relative yield."""
    dpg.delete_item(tag, children_only=True)
    w, h = 735, 195
    sky_h, soil_h = 52, h - 52
    y_sub, y_bed = sky_h + int(soil_h * 0.45), sky_h + int(soil_h * 0.80)
    y5_ph, y5_yld = res["ph"][-1], res["yields"][-1]

    dpg.draw_rectangle((0, 0), (w, sky_h), fill=(252, 252, 250, 255), color=(0, 0, 0, 0), parent=tag)
    dpg.draw_rectangle((0, sky_h), (w, y_sub), fill=_topsoil_rgba(y5_ph, soc_pct), color=(0, 0, 0, 0), parent=tag)
    dpg.draw_rectangle((0, y_sub), (w, y_bed), fill=(148, 102, 66, 255), color=(0, 0, 0, 0), parent=tag)
    dpg.draw_rectangle((0, y_bed), (w, h), fill=(112, 108, 102, 255), color=(0, 0, 0, 0), parent=tag)

    for nx, ny, col in _GRAINS:
        dpg.draw_circle((nx * w, sky_h + ny * soil_h), 1.3, fill=col, color=(0, 0, 0, 0), parent=tag)
    for nx, ny, rad in _PEBBLES:
        dpg.draw_circle((nx * w, sky_h + ny * soil_h), rad, fill=(130, 124, 118, 130), color=(60, 55, 50, 140), parent=tag)

    # Nitrate leaching streaks proportional to rain/soil leaching fraction
    n_streaks = int(len(_LEACH) * min(1.0, res["leach_pct"] / 40.0))
    for nx, ny in _LEACH[:n_streaks]:
        lx, ly = 15 + nx * (w - 30), sky_h + 18 + ny * (soil_h - 32)
        dpg.draw_line((lx, ly), (lx, ly + 10), color=(80, 195, 245, 120), thickness=1.5, parent=tag)

    xs = [44 + i * ((w - 88) / 8.0) for i in range(9)]
    if lime_mode != "none" and res["lime_kg"] > 0:
        lrng, furrow = random.Random(99), (lime_mode == "furrow")
        for i in range(72 if furrow else 120):
            lx = (xs[i % 9] + lrng.uniform(-12, 12)) if furrow else lrng.uniform(12, w - 12)
            ly = sky_h + lrng.uniform(5, (y_sub - sky_h) * (0.50 if furrow else 0.88))
            dpg.draw_circle((lx, ly), 1.7, fill=(252, 252, 245, 220), color=(0, 0, 0, 0), parent=tag)

    dpg.draw_line((0, sky_h), (w, sky_h), color=(55, 38, 22, 255), thickness=2, parent=tag)
    yf = max(0.12, y5_yld / 100.0)
    stalk_col = (38, 148, 54, 255) if y5_yld >= 65 else ((140, 152, 48, 255) if y5_yld >= 35 else (165, 118, 42, 255))
    for sx, (lean, sc) in zip(xs, _PLANTS):
        sh, rd = (sky_h - 25) * yf * sc, max(12.0, (y_sub - sky_h) * 0.72 * yf * sc)
        dpg.draw_line((sx, sky_h), (sx + lean, sky_h - sh), color=stalk_col, thickness=2.5, parent=tag)
        if sh > 11:
            dpg.draw_line((sx + lean * 0.5, sky_h - sh * 0.55), (sx + lean - 7, sky_h - sh * 0.82), color=stalk_col, thickness=1.8, parent=tag)
            dpg.draw_line((sx + lean * 0.6, sky_h - sh * 0.65), (sx + lean + 7, sky_h - sh * 0.88), color=stalk_col, thickness=1.8, parent=tag)
        for rx in (-9, -2, 5, 11):
            dpg.draw_line((sx, sky_h + 1), (sx + rx, sky_h + rd * 0.65), color=(235, 220, 190, 195), thickness=1.1, parent=tag)
            dpg.draw_line((sx + rx, sky_h + rd * 0.65), (sx + rx * 1.3, sky_h + rd), color=(235, 220, 190, 175), thickness=1.0, parent=tag)

    for txt, ly in [("Topsoil (45%)", sky_h + 6), ("Subsoil (35%)", y_sub + 6), ("Weathered Bedrock (20%)", y_bed + 6)]:
        dpg.draw_text((10, ly), txt, color=(252, 252, 245, 240), size=14, parent=tag)


def update_plots(res, rand_res, lime_mode, curve, cur_urea, opt_adv):
    """Update the 5-year Yield vs Year plot and the two-way Urea optimization curve."""
    yrs = res["years"]
    dpg.set_value("s_nolime", [yrs, res["unlimed_yields"]])
    dpg.set_value("s_random", [yrs, rand_res["yields"]])
    dpg.set_value("s_limed", [yrs, res["yields"]])
    is_sci = lime_mode in ("furrow", "broadcast")
    dpg.configure_item("s_limed", show=is_sci)
    if is_sci:
        dpg.set_item_label("s_limed", "ICAR Furrow" if lime_mode == "furrow" else "Precision Broadcast")

    dpg.set_value("s_opt_prof", [curve["u"], curve["profit_k"]])
    dpg.set_value("s_opt_uprof", [curve["u"], curve["unlimed_profit_k"]])
    dpg.set_value("s_opt_yld", [curve["u"], curve["yields"]])
    dpg.set_value("s_opt_cur", [[float(cur_urea)], [res["net_profit"] / 1000.0]])
    best_p = opt_adv["res"]["net_profit"] / 1000.0
    dpg.set_value("s_opt_best", [[float(opt_adv["urea"])], [best_p]])
    p_min = min(-10.0, min(curve["unlimed_profit_k"]) - 10.0, min(curve["profit_k"]) - 10.0)
    p_max = max(50.0, max(curve["profit_k"]) + 15.0, best_p + 15.0)
    dpg.set_axis_limits("opt_y1", p_min, p_max)
