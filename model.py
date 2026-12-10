"""A transparent five-year soil pH, nitrogen response and liming model.

All quantities are deliberately empirical.  The constants should be calibrated
against local soil-test and field-trial data before being used as a prescription.
"""

import math
import random

CROPS = {
    "Rice (opt pH 6.0, ₹32k/ac)": (6.0, 1.10, 0.034, 32000),
    "Potato (opt pH 5.6, ₹55k/ac)": (5.6, 0.95, 0.036, 55000),
    "Mustard (opt pH 6.5, ₹28k/ac)": (6.5, 1.00, 0.042, 28000),
    "Wheat (opt pH 6.5, ₹30k/ac)": (6.5, 1.05, 0.032, 30000),
}

SOILS = {
    "Red/Lateritic Sandy Loam (750)": (750, 0.34, 12.0),
    "Alluvial Loam (1100)": (1100, 0.18, 20.0),
    "Clay (1600)": (1600, 0.08, 24.0),
}

LIME_MODES = {
    "ICAR Furrow (25% root-zone)": "furrow",
    "Precision Broadcast (100%)": "broadcast",
    "Guessed Random (Blind)": "random",
    "No Lime": "none",
}

UREA_COST_PER_KG = 6.0
LIME_COST_PER_KG = 6.0
BROADCAST_APP_COST = 1200.0  # per limed year for full-field spreading & tillage


def run_simulation(start_ph, urea_kg, rain_mm, soil_key, crop_key, lime_mode="furrow", soc_pct=0.6):
    """Simulate annual acid balance, pH-limited N response and liming for five years."""
    opt_ph, sigma_ph, k_n, crop_val = CROPS[crop_key]
    buffer_cap, leach_k, native_base = SOILS[soil_key]

    beta_eff = buffer_cap * (1.0 + 0.30 * (soc_pct - 0.6))
    n_native = native_base + 24.0 * soc_pct
    f_retain = math.exp(-leach_k * (max(0.0, rain_mm - 800.0) / 1000.0) / (1.0 + 0.35 * (soc_pct - 0.6)))
    y_lodge = max(0.0, 1.0 - 0.16 * max(0.0, (urea_kg - 140.0) / 100.0) ** 2)
    annual_acid = urea_kg * 1.8 + max(0.0, (rain_mm - 800.0) * 0.08) + 22.0

    def calc_step(ph_val):
        ph_nue = max(0.30, min(1.0, (ph_val - 4.0) / 1.8))
        n_avail = n_native + (urea_kg * 0.46) * f_retain * ph_nue
        y_n = 1.0 - math.exp(-k_n * n_avail)
        y_ph = math.exp(-((ph_val - opt_ph) ** 2) / (2.0 * sigma_ph ** 2))
        return 100.0 * y_n * y_ph * y_lodge, f_retain * ph_nue * (1.0 - 0.30 * (1.0 - y_n))

    rng = random.Random(7)
    cur_ph = rz_ph = unlimed_ph = start_ph
    ph_list, unlimed_ph_list = [start_ph], [start_ph]
    y0, _ = calc_step(start_ph)
    yld_list, unlimed_yld_list = [y0], [y0]
    total_lime = app_cost = limed_rev = unlimed_rev = nue_sum = 0.0

    acid_drop = lambda p: annual_acid / (beta_eff * (1.0 + 1.8 * max(0.0, 5.0 - p)))

    for _ in range(5):
        unlimed_ph = max(3.8, unlimed_ph - acid_drop(unlimed_ph))
        cur_ph = max(3.8, cur_ph - acid_drop(cur_ph))
        rz_ph = max(3.8, rz_ph - acid_drop(rz_ph))

        eff_ph = cur_ph
        if lime_mode == "furrow":
            pre_ph = 0.75 * rz_ph + 0.25 * cur_ph
            if pre_ph < opt_ph:
                gap = opt_ph - pre_ph
                total_lime += 0.25 * gap * beta_eff
                rz_ph = pre_ph + 0.96 * gap
                cur_ph += 0.25 * gap
            else:
                rz_ph = pre_ph
            eff_ph = rz_ph
        elif lime_mode == "broadcast" and cur_ph < opt_ph:
            total_lime += (opt_ph - cur_ph) * beta_eff
            app_cost += BROADCAST_APP_COST
            eff_ph = cur_ph = opt_ph
        elif lime_mode == "random":
            dose = rng.uniform(60.0, 420.0)
            total_lime += dose
            app_cost += 0.5 * BROADCAST_APP_COST
            cur_ph = min(8.2, cur_ph + (dose * 0.80) / beta_eff)
            eff_ph = cur_ph

        yl, nue_l = calc_step(eff_ph)
        yu, _ = calc_step(unlimed_ph)
        limed_rev += (yl / 100.0) * crop_val
        unlimed_rev += (yu / 100.0) * crop_val
        nue_sum += nue_l
        ph_list.append(eff_ph)
        unlimed_ph_list.append(unlimed_ph)
        yld_list.append(yl)
        unlimed_yld_list.append(yu)

    urea_cost = 5.0 * urea_kg * UREA_COST_PER_KG
    lime_cost = total_lime * LIME_COST_PER_KG + app_cost
    limed_net = limed_rev - urea_cost - lime_cost
    unlimed_net = unlimed_rev - urea_cost
    return {
        "years": [0.0, 1.0, 2.0, 3.0, 4.0, 5.0],
        "ph": ph_list,
        "unlimed_ph": unlimed_ph_list,
        "yields": yld_list,
        "unlimed_yields": unlimed_yld_list,
        "avg_yld": sum(yld_list[1:]) / 5.0,
        "lime_kg": total_lime,
        "lime_cost": lime_cost,
        "app_cost": app_cost,
        "urea_cost": urea_cost,
        "net_profit": limed_net,
        "unlimed_net": unlimed_net,
        "profit_saved": limed_net - unlimed_net,
        "nue_pct": 100.0 * nue_sum / 5.0 if urea_kg > 0 else 0.0,
        "leach_pct": 100.0 * (1.0 - f_retain),
    }


def advise_optimal(start_ph, rain_mm, soil_key, crop_key, soc_pct=0.6, goal="Maximum net return"):
    """Solve the two-way inverse optimization for best (urea_kg, lime_mode) prescription."""
    target = 90.0 if "90%" in goal else (85.0 if "85%" in goal else None)
    best = fallback = None

    for mode in ("none", "furrow", "broadcast"):
        for u in range(0, 251, 2):
            res = run_simulation(start_ph, u, rain_mm, soil_key, crop_key, mode, soc_pct)
            if target is None:
                key = res["net_profit"]
                if best is None or key > best[0]:
                    best = (key, u, mode, res)
            else:
                if res["avg_yld"] >= target:
                    cost = res["urea_cost"] + res["lime_cost"]
                    key = (-cost, res["net_profit"])
                    if best is None or key > best[0]:
                        best = (key, u, mode, res)
                fb_key = (res["avg_yld"], res["net_profit"])
                if fallback is None or fb_key > fallback[0]:
                    fallback = (fb_key, u, mode, res)

    chosen = best if best is not None else fallback
    return {"urea": chosen[1], "lime_mode": chosen[2], "res": chosen[3]}


def optimization_curve(start_ph, rain_mm, soil_key, crop_key, lime_mode, soc_pct=0.6):
    """Compute Profit and Yield curves across Urea 0..250 kg/acre for visualization."""
    u_vals = [float(u) for u in range(0, 251, 5)]
    profits, unlimed_profits, yields = [], [], []
    for u in range(0, 251, 5):
        r = run_simulation(start_ph, u, rain_mm, soil_key, crop_key, lime_mode, soc_pct)
        profits.append(r["net_profit"] / 1000.0)
        unlimed_profits.append(r["unlimed_net"] / 1000.0)
        yields.append(r["avg_yld"])
    return {"u": u_vals, "profit_k": profits, "unlimed_profit_k": unlimed_profits, "yields": yields}
