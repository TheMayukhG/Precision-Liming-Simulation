"""Interactive display for a five-year soil-acidification mathematical model."""

import os
import dearpygui.dearpygui as dpg
from model import CROPS, LIME_MODES, SOILS, advise_optimal, optimization_curve, run_simulation
from visualization import draw_soil_profile, update_plots

fmt_rs = lambda v: f"-₹{abs(v):,.0f}" if v < 0 else f"₹{v:,.0f}"
MODE_LABELS = {v: k for k, v in LIME_MODES.items()}


def apply_advice():
    adv = advise_optimal(dpg.get_value("in_ph"), dpg.get_value("in_rain"), dpg.get_value("in_soil"),
                         dpg.get_value("in_crop"), dpg.get_value("in_soc"), dpg.get_value("in_goal"))
    dpg.set_value("in_urea", adv["urea"])
    dpg.set_value("in_lime_mode", MODE_LABELS[adv["lime_mode"]])
    update_ui()


def reset_defaults():
    dpg.set_value("in_crop", next(iter(CROPS)))
    dpg.set_value("in_soil", next(iter(SOILS)))
    dpg.set_value("in_ph", 5.8)
    dpg.set_value("in_rain", 1400)
    dpg.set_value("in_soc", 0.6)
    dpg.set_value("in_urea", 120)
    dpg.set_value("in_lime_mode", next(iter(LIME_MODES)))
    dpg.set_value("in_goal", "Maximum net return")
    update_ui()


def switch_graph():
    is_traj = dpg.get_value("in_view").startswith("Five-year")
    dpg.configure_item("plot_traj", show=is_traj)
    dpg.configure_item("plot_opt", show=not is_traj)


def update_ui():
    crop_key, soil_key = dpg.get_value("in_crop"), dpg.get_value("in_soil")
    start_ph, rain, soc = dpg.get_value("in_ph"), dpg.get_value("in_rain"), dpg.get_value("in_soc")
    urea, lime_mode = dpg.get_value("in_urea"), LIME_MODES[dpg.get_value("in_lime_mode")]

    res = run_simulation(start_ph, urea, rain, soil_key, crop_key, lime_mode, soc)
    rand_res = res if lime_mode == "random" else run_simulation(start_ph, urea, rain, soil_key, crop_key, "random", soc)
    adv = advise_optimal(start_ph, rain, soil_key, crop_key, soc, dpg.get_value("in_goal"))
    curve = optimization_curve(start_ph, rain, soil_key, crop_key, lime_mode, soc)

    y5_ph, y5_yld = res["ph"][-1], res["yields"][-1]
    u5_ph = res["unlimed_ph"][-1]
    dpg.set_value("m_ph", f"{y5_ph:.2f}")
    dpg.set_value("s_ph", f"no lime: {u5_ph:.2f}" if lime_mode != "none" else "baseline")
    dpg.set_value("m_yld", f"{y5_yld:.1f}%")
    dpg.set_value("s_yld", f"5-yr avg: {res['avg_yld']:.1f}%")
    dpg.set_value("m_nue", f"{res['nue_pct']:.1f}%")
    dpg.set_value("s_nue", f"leached: {res['leach_pct']:.1f}%")
    dpg.set_value("m_lime", f"{res['lime_kg']:,.0f} kg/ac")
    dpg.set_value("s_lime", f"{fmt_rs(res['lime_cost'])} (w/ spread)" if res["app_cost"] > 0 else f"{fmt_rs(res['lime_cost'])} | {lime_mode}")
    dpg.set_value("m_ben", f"{fmt_rs(res['net_profit'])}/ac")
    dpg.set_value("s_ben", "no lime baseline" if lime_mode == "none" else (f"+{fmt_rs(res['profit_saved'])} vs no lime" if res["profit_saved"] >= 0 else f"{fmt_rs(res['profit_saved'])} vs no lime"))
    dpg.configure_item("m_ben", color=(35, 90, 45) if res["net_profit"] >= 0 else (150, 55, 40))

    draw_soil_profile("soil_draw", res, lime_mode, soc)
    update_plots(res, rand_res, lime_mode, curve, urea, adv)


def build_ui():
    dpg.create_context()
    # Plain document-like styling keeps the display subordinate to the model.
    with dpg.theme() as paper_theme:
        with dpg.theme_component(dpg.mvAll):
            dpg.add_theme_color(dpg.mvThemeCol_WindowBg, (250, 250, 248, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ChildBg, (250, 250, 248, 255))
            dpg.add_theme_color(dpg.mvThemeCol_PopupBg, (250, 250, 248, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Text, (35, 35, 35, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Border, (175, 175, 170, 255))
            dpg.add_theme_color(dpg.mvThemeCol_FrameBg, (239, 239, 235, 255))
            dpg.add_theme_color(dpg.mvThemeCol_FrameBgHovered, (228, 228, 223, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Button, (228, 228, 223, 255))
            dpg.add_theme_color(dpg.mvThemeCol_ButtonHovered, (210, 210, 204, 255))
            dpg.add_theme_color(dpg.mvThemeCol_Header, (225, 225, 220, 255))
            dpg.add_theme_color(dpg.mvPlotCol_PlotBg, (255, 255, 253, 255), category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_LegendBg, (255, 255, 253, 255), category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_LegendBorder, (175, 175, 170, 255), category=dpg.mvThemeCat_Plots)
            dpg.add_theme_color(dpg.mvPlotCol_AxisGrid, (220, 220, 215, 255), category=dpg.mvThemeCat_Plots)
    dpg.bind_theme(paper_theme)
    f_big = None
    if os.path.exists("/System/Library/Fonts/SFNS.ttf"):
        with dpg.font_registry():
            f_reg, f_big = dpg.add_font("/System/Library/Fonts/SFNS.ttf", 30), dpg.add_font("/System/Library/Fonts/SFNS.ttf", 46)
        dpg.bind_font(f_reg); dpg.set_global_font_scale(0.5)

    for tag, col, w, comp in [
        ("t_nolime", (190, 60, 50, 255), 2.0, dpg.mvLineSeries),
        ("t_random", (45, 105, 185, 255), 2.0, dpg.mvLineSeries),
        ("t_limed", (35, 140, 60, 255), 3.0, dpg.mvLineSeries),
        ("t_opt_prof", (35, 90, 45, 255), 2.5, dpg.mvLineSeries), ("t_opt_uprof", (130, 130, 130, 255), 1.5, dpg.mvLineSeries),
        ("t_opt_yld", (45, 85, 135, 255), 2.0, dpg.mvLineSeries),
        ("t_opt_cur", (40, 40, 40, 255), 5.0, dpg.mvScatterSeries), ("t_opt_best", (145, 55, 35, 255), 6.0, dpg.mvScatterSeries),
    ]:
        with dpg.theme(tag=tag):
            with dpg.theme_component(comp):
                dpg.add_theme_color(dpg.mvPlotCol_Line, col, category=dpg.mvThemeCat_Plots)
                if comp == dpg.mvScatterSeries:
                    dpg.add_theme_color(dpg.mvPlotCol_MarkerFill, col, category=dpg.mvThemeCat_Plots)
                style_key = dpg.mvPlotStyleVar_MarkerSize if comp == dpg.mvScatterSeries else dpg.mvPlotStyleVar_LineWeight
                dpg.add_theme_style(style_key, w, category=dpg.mvThemeCat_Plots)

    with dpg.window(tag="main"):
        with dpg.group(horizontal=True):
            with dpg.child_window(width=300, border=True):
                dpg.add_text("INPUTS")
                dpg.add_combo(list(CROPS), tag="in_crop", default_value=next(iter(CROPS)), width=-1, callback=update_ui)
                dpg.add_combo(list(SOILS), tag="in_soil", default_value=next(iter(SOILS)), width=-1, callback=update_ui)
                dpg.add_slider_float(label="Initial soil pH", tag="in_ph", default_value=5.8, min_value=4.5, max_value=7.2, format="%.1f", width=165, callback=update_ui)
                dpg.add_slider_int(label="Rainfall", tag="in_rain", default_value=1400, min_value=500, max_value=2500, format="%d mm", width=165, callback=update_ui)
                dpg.add_slider_float(label="Organic C", tag="in_soc", default_value=0.6, min_value=0.3, max_value=1.5, format="%.1f%%", width=165, callback=update_ui)
                dpg.add_slider_int(label="Annual Urea", tag="in_urea", default_value=120, min_value=0, max_value=250, format="%d kg/ac", width=165, callback=update_ui)
                dpg.add_combo(list(LIME_MODES), tag="in_lime_mode", default_value=next(iter(LIME_MODES)), width=-1, callback=update_ui)

                dpg.add_spacer(height=6); dpg.add_separator(); dpg.add_spacer(height=4)
                dpg.add_text("SEARCH CRITERION")
                dpg.add_combo(["Maximum net return", "Minimum input for 90% yield", "Minimum input for 85% yield"],
                              tag="in_goal", default_value="Maximum net return", width=-1, callback=update_ui)
                dpg.add_button(label="Find tested optimum", width=-1, callback=apply_advice)
                dpg.add_spacer(height=8)
                dpg.add_button(label="Reset Defaults", width=-1, callback=reset_defaults)

            with dpg.child_window(width=-1, border=False):
                with dpg.table(header_row=False, borders_innerV=True, borders_outerH=True, borders_outerV=True):
                    for _ in range(5): dpg.add_table_column()
                    with dpg.table_row():
                        for lbl, mtag, stag, col in [
                            ("YEAR 5 pH", "m_ph", "s_ph", (70, 70, 70)), ("YEAR 5 YIELD", "m_yld", "s_yld", (45, 105, 55)),
                            ("N USE EFF.", "m_nue", "s_nue", (45, 85, 135)), ("5-YR LIME", "m_lime", "s_lime", (70, 70, 70)),
                            ("5-YR NET RETURN", "m_ben", "s_ben", (35, 90, 45)),
                        ]:
                            with dpg.group():
                                dpg.add_text(lbl, color=(155, 165, 175))
                                item = dpg.add_text("--", tag=mtag, color=col)
                                if f_big: dpg.bind_item_font(item, f_big)
                                dpg.add_text("", tag=stag, color=(140, 145, 155))

                dpg.add_spacer(height=4)
                dpg.add_drawlist(width=735, height=195, tag="soil_draw")
                dpg.add_radio_button(["Five-year response", "Dose-response search"],
                                     tag="in_view", horizontal=True, default_value="Five-year response", callback=switch_graph)

                with dpg.plot(tag="plot_traj", height=-1, width=-1):
                    dpg.add_plot_legend(location=dpg.mvPlot_Location_North, horizontal=True, outside=True)
                    x_ax = dpg.add_plot_axis(dpg.mvXAxis, label="Simulation Year (0 to 5)")
                    dpg.set_axis_limits(x_ax, 0, 5); dpg.set_axis_ticks(x_ax, tuple((f"Yr {i}", float(i)) for i in range(6)))
                    y1 = dpg.add_plot_axis(dpg.mvYAxis, label="Crop Yield (%)"); dpg.set_axis_limits(y1, 0, 105)
                    for tag, label, theme in [("s_nolime", "No Lime", "t_nolime"),
                                              ("s_random", "Guessed Random", "t_random"),
                                              ("s_limed", "ICAR Furrow", "t_limed")]:
                        dpg.add_line_series([], [], label=label, parent=y1, tag=tag); dpg.bind_item_theme(tag, theme)

                with dpg.plot(tag="plot_opt", height=-1, width=-1, show=False):
                    dpg.add_plot_legend(location=dpg.mvPlot_Location_North, horizontal=True, outside=True)
                    ox = dpg.add_plot_axis(dpg.mvXAxis, label="Annual Urea Dose (kg/acre)"); dpg.set_axis_limits(ox, 0, 250)
                    oy1 = dpg.add_plot_axis(dpg.mvYAxis, tag="opt_y1", label="5-Yr Net Profit (₹ Thousands/ac)")
                    oy2 = dpg.add_plot_axis(dpg.mvYAxis2, label="5-Yr Avg Yield (%)", opposite=True, no_gridlines=True); dpg.set_axis_limits(oy2, 0, 105)
                    for tag, label, axis, theme, fn in [
                        ("s_opt_uprof", "Unlimed Profit", oy1, "t_opt_uprof", dpg.add_line_series),
                        ("s_opt_prof", "Treated Profit", oy1, "t_opt_prof", dpg.add_line_series),
                        ("s_opt_yld", "Avg Yield %", oy2, "t_opt_yld", dpg.add_line_series),
                        ("s_opt_cur", "Current", oy1, "t_opt_cur", dpg.add_scatter_series),
                        ("s_opt_best", "Optimal U*", oy1, "t_opt_best", dpg.add_scatter_series),
                    ]:
                        fn([], [], label=label, parent=axis, tag=tag); dpg.bind_item_theme(tag, theme)

    update_ui()
    dpg.create_viewport(title="LIMING: soil pH response model", width=1080, height=720)
    dpg.setup_dearpygui(); dpg.show_viewport(); dpg.set_primary_window("main", True); dpg.start_dearpygui(); dpg.destroy_context()


if __name__ == "__main__":
    build_ui()
