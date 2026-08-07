from pathlib import Path
from math import isnan

import pandas as pd
from PIL import Image, ImageDraw, ImageFont
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.table import WD_CELL_VERTICAL_ALIGNMENT, WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor

from analyze_results_detailed import build_analysis, parse_results_csv


PROJECT_ROOT = Path(__file__).resolve().parent.parent
REPORT_PATH = PROJECT_ROOT / "Outputs - Analysis" / "Moires_use_case_analysis_report.docx"
RESULTS_PATH = PROJECT_ROOT / "Outputs" / "test_results.csv"
CASE_PATH = PROJECT_ROOT / "Inputs" / "CaseData_MoiresCase.csv"
ANALYSIS_DIR = PROJECT_ROOT / "Outputs - Analysis" / "detailed_analysis_moires"
ASSET_DIR = PROJECT_ROOT / "Outputs - Analysis" / "moires_report_assets"

PAGE_W = 1200
PAGE_H = 720
MARGIN = 90
BG = "white"
NAVY = "#17365D"
BLUE = "#4F81BD"
GREEN = "#9BBB59"
ORANGE = "#F79646"
RED = "#C0504D"
TEAL = "#4BACC6"
PURPLE = "#8064A2"
GRID = "#D9E1EA"
TEXT = "#1F1F1F"


def get_font(size=22, bold=False):
    candidates = [
        "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/calibrib.ttf" if bold else "C:/Windows/Fonts/calibri.ttf",
        "C:/Windows/Fonts/arialbd.ttf" if bold else "C:/Windows/Fonts/arial.ttf",
    ]
    for candidate in candidates:
        try:
            return ImageFont.truetype(candidate, size)
        except Exception:
            continue
    return ImageFont.load_default()


def set_cell_shading(cell, fill):
    tc_pr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:fill"), fill)
    tc_pr.append(shd)


def set_cell_margins(cell, top=80, start=120, bottom=80, end=120):
    tc = cell._tc
    tc_pr = tc.get_or_add_tcPr()
    tc_mar = tc_pr.first_child_found_in("w:tcMar")
    if tc_mar is None:
        tc_mar = OxmlElement("w:tcMar")
        tc_pr.append(tc_mar)
    for tag, val in (("top", top), ("start", start), ("bottom", bottom), ("end", end)):
        elem = tc_mar.find(qn(f"w:{tag}"))
        if elem is None:
            elem = OxmlElement(f"w:{tag}")
            tc_mar.append(elem)
        elem.set(qn("w:w"), str(val))
        elem.set(qn("w:type"), "dxa")


def set_table_borders(table, color="C9D2DE", size="6"):
    tbl = table._tbl
    tbl_pr = tbl.tblPr
    borders = tbl_pr.first_child_found_in("w:tblBorders")
    if borders is None:
        borders = OxmlElement("w:tblBorders")
        tbl_pr.append(borders)
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        elem = borders.find(qn(f"w:{edge}"))
        if elem is None:
            elem = OxmlElement(f"w:{edge}")
            borders.append(elem)
        elem.set(qn("w:val"), "single")
        elem.set(qn("w:sz"), size)
        elem.set(qn("w:space"), "0")
        elem.set(qn("w:color"), color)


def format_run(run, *, font="Calibri", size=11, bold=False, italic=False, color="1F1F1F"):
    run.font.name = font
    run._element.rPr.rFonts.set(qn("w:ascii"), font)
    run._element.rPr.rFonts.set(qn("w:hAnsi"), font)
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.italic = italic
    run.font.color.rgb = RGBColor.from_string(color)


def style_paragraph(paragraph, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=8, line=1.2):
    paragraph.alignment = align
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    if level == 1:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=18, after=10, line=1.1)
        r = p.add_run(text)
        format_run(r, size=16, bold=True, color="2E74B5")
    elif level == 2:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=10, after=6, line=1.1)
        r = p.add_run(text)
        format_run(r, size=13, bold=True, color="2E74B5")
    else:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=4, line=1.08)
        r = p.add_run(text)
        format_run(r, size=11, bold=True, color="1F4D78")
    return p


def add_paragraph(doc, text):
    p = doc.add_paragraph()
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=8, line=1.2)
    r = p.add_run(text)
    format_run(r, size=10.5, color="202124")
    return p


def add_caption(doc, text):
    p = doc.add_paragraph()
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=2, after=10, line=1.0)
    r = p.add_run(text)
    format_run(r, size=9, italic=True, color="5A5A5A")


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    hdr = table.rows[0].cells
    for idx, head in enumerate(headers):
        hdr[idx].width = Inches(widths[idx])
        hdr[idx].text = str(head)
        hdr[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(hdr[idx], "E8EEF5")
        set_cell_margins(hdr[idx])
        for p in hdr[idx].paragraphs:
            style_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0, line=1.0)
            for run in p.runs:
                format_run(run, size=9.5, bold=True, color="17365D")
    for row in rows:
        cells = table.add_row().cells
        for idx, value in enumerate(row):
            cells[idx].width = Inches(widths[idx])
            cells[idx].text = str(value)
            cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cells[idx])
            for p in cells[idx].paragraphs:
                style_paragraph(
                    p,
                    align=WD_ALIGN_PARAGRAPH.LEFT if idx == 0 else WD_ALIGN_PARAGRAPH.CENTER,
                    before=0,
                    after=0,
                    line=1.05,
                )
                for run in p.runs:
                    format_run(run, size=9.2, color="202124")
    return table


def fmt_num(value, digits=2):
    try:
        value = float(value)
    except Exception:
        return str(value)
    if isnan(value):
        return "-"
    return f"{value:,.{digits}f}"


def create_canvas(title, subtitle=None):
    image = Image.new("RGB", (PAGE_W, PAGE_H), BG)
    draw = ImageDraw.Draw(image)
    draw.text((MARGIN, 35), title, font=get_font(30, bold=True), fill=NAVY)
    if subtitle:
        draw.text((MARGIN, 75), subtitle, font=get_font(18), fill="#5A5A5A")
    return image, draw


def draw_axes(draw, x0, y0, x1, y1):
    draw.line((x0, y1, x1, y1), fill=TEXT, width=2)
    draw.line((x0, y0, x0, y1), fill=TEXT, width=2)
    for i in range(5):
        y = y1 - (y1 - y0) * i / 4
        draw.line((x0, y, x1, y), fill=GRID, width=1)


def save_bar_chart(path, title, labels, values, color=BLUE, ylabel="Value"):
    image, draw = create_canvas(title, ylabel)
    x0, y0, x1, y1 = 100, 130, 1120, 610
    draw_axes(draw, x0, y0, x1, y1)
    max_val = max(values) if values else 1.0
    max_val = max(max_val, 1e-9)
    n = len(labels)
    slot = (x1 - x0) / max(n, 1)
    bar_w = slot * 0.58
    for i, (label, value) in enumerate(zip(labels, values)):
        bx = x0 + i * slot + (slot - bar_w) / 2
        top = y1 - (value / max_val) * (y1 - y0 - 20)
        draw.rectangle((bx, top, bx + bar_w, y1), fill=color, outline=NAVY)
        draw.text((bx, max(top - 22, y0 - 5)), fmt_num(value, 1), font=get_font(14), fill=TEXT)
        draw.text((bx, y1 + 12), str(label), font=get_font(13), fill=TEXT)
    image.save(path)


def save_grouped_bar_chart(path, title, categories, series_map, colors):
    image, draw = create_canvas(title, "Grouped annual comparison")
    x0, y0, x1, y1 = 100, 130, 1120, 610
    draw_axes(draw, x0, y0, x1, y1)
    all_values = [v for vals in series_map.values() for v in vals]
    max_val = max(all_values) if all_values else 1.0
    max_val = max(max_val, 1e-9)
    n = len(categories)
    m = len(series_map)
    slot = (x1 - x0) / max(n, 1)
    group_w = slot * 0.72
    bar_w = group_w / max(m, 1)
    series_names = list(series_map.keys())
    for i, cat in enumerate(categories):
        base = x0 + i * slot + (slot - group_w) / 2
        for j, series_name in enumerate(series_names):
            value = series_map[series_name][i]
            bx = base + j * bar_w
            top = y1 - (value / max_val) * (y1 - y0 - 20)
            draw.rectangle((bx, top, bx + bar_w - 4, y1), fill=colors[j % len(colors)], outline=NAVY)
        draw.text((base, y1 + 12), str(cat), font=get_font(13), fill=TEXT)
    lx = 770
    ly = 48
    for j, series_name in enumerate(series_names):
        draw.rectangle((lx, ly + j * 26, lx + 18, ly + 18 + j * 26), fill=colors[j % len(colors)], outline=NAVY)
        draw.text((lx + 28, ly - 1 + j * 26), series_name, font=get_font(14), fill=TEXT)
    image.save(path)


def save_line_chart(path, title, periods, series_map, colors, ylabel="MW"):
    image, draw = create_canvas(title, ylabel)
    x0, y0, x1, y1 = 100, 130, 1120, 610
    draw_axes(draw, x0, y0, x1, y1)
    all_values = [v for vals in series_map.values() for v in vals]
    max_val = max(all_values) if all_values else 1.0
    min_val = min(all_values) if all_values else 0.0
    if min_val > 0:
        min_val = 0.0
    val_range = max(max_val - min_val, 1e-9)
    for idx, period in enumerate(periods):
        x = x0 + idx * (x1 - x0) / max(len(periods) - 1, 1)
        draw.text((x - 6, y1 + 10), str(period), font=get_font(12), fill=TEXT)
    for s_idx, (series_name, values) in enumerate(series_map.items()):
        pts = []
        for idx, value in enumerate(values):
            x = x0 + idx * (x1 - x0) / max(len(periods) - 1, 1)
            y = y1 - ((value - min_val) / val_range) * (y1 - y0 - 10)
            pts.append((x, y))
        draw.line(pts, fill=colors[s_idx % len(colors)], width=4)
        for x, y in pts:
            draw.ellipse((x - 4, y - 4, x + 4, y + 4), fill=colors[s_idx % len(colors)], outline=colors[s_idx % len(colors)])
    lx = 780
    ly = 48
    for j, series_name in enumerate(series_map.keys()):
        draw.line((lx, ly + 9 + j * 26, lx + 20, ly + 9 + j * 26), fill=colors[j % len(colors)], width=4)
        draw.text((lx + 28, ly - 1 + j * 26), series_name, font=get_font(14), fill=TEXT)
    image.save(path)


def save_heatmap(path, title, matrix_df, palette, cbar_label="MW"):
    image, draw = create_canvas(title, cbar_label)
    x0, y0, x1, y1 = 100, 140, 1020, 610
    rows = len(matrix_df.index)
    cols = len(matrix_df.columns)
    cell_w = (x1 - x0) / max(cols, 1)
    cell_h = (y1 - y0) / max(rows, 1)
    max_val = float(matrix_df.values.max()) if matrix_df.size else 1.0
    max_val = max(max_val, 1e-9)
    for r, row_name in enumerate(matrix_df.index):
        draw.text((55, y0 + r * cell_h + cell_h / 3), str(row_name), font=get_font(13), fill=TEXT)
        for c, col_name in enumerate(matrix_df.columns):
            val = float(matrix_df.iloc[r, c])
            shade_idx = int((val / max_val) * (len(palette) - 1))
            color = palette[shade_idx]
            left = x0 + c * cell_w
            top = y0 + r * cell_h
            draw.rectangle((left, top, left + cell_w, top + cell_h), fill=color, outline="white")
    for c, col_name in enumerate(matrix_df.columns):
        draw.text((x0 + c * cell_w + 5, y1 + 10), str(col_name), font=get_font(12), fill=TEXT)
    lx = 1060
    ly = 180
    block_h = 22
    for i, color in enumerate(palette):
        draw.rectangle((lx, ly + i * block_h, lx + 28, ly + (i + 1) * block_h), fill=color, outline=color)
    draw.text((lx + 40, ly - 26), cbar_label, font=get_font(14, bold=True), fill=TEXT)
    draw.text((lx + 40, ly - 3), "low", font=get_font(12), fill=TEXT)
    draw.text((lx + 40, ly + (len(palette) - 1) * block_h - 3), "high", font=get_font(12), fill=TEXT)
    image.save(path)


def add_picture(doc, path, width_in=6.2):
    p = doc.add_paragraph()
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=4, after=2, line=1.0)
    run = p.add_run()
    run.add_picture(str(path), width=Inches(width_in))


def ensure_base_report():
    if REPORT_PATH.exists():
        return
    from build_moires_case_report import build_document
    build_document()


def build_vector_summary(network_balance, annual_generation, annual_input_loads, annual_ev_charging, annual_ev_discharging, thermal_heat, thermal_cool):
    electric_loads = annual_input_loads[annual_input_loads["load_type"] == "electric"]["annual_energy_mwh"].sum()
    hydrogen_loads = annual_input_loads[annual_input_loads["load_type"] == "hydrogen"]["annual_energy_mwh"].sum()
    fixed_heat = annual_input_loads[annual_input_loads["load_type"] == "heat"]["annual_energy_mwh"].sum()
    return pd.DataFrame(
        [
            {
                "vector": "electricity",
                "network_import_mwh": network_balance.loc[network_balance["carrier"] == "electric", "import_mwh"].sum(),
                "network_export_mwh": network_balance.loc[network_balance["carrier"] == "electric", "export_mwh"].sum(),
                "known_local_generation_mwh": annual_generation["annual_generation_mwh"].sum(),
                "known_end_use_mwh": electric_loads,
                "flex_charge_mwh": annual_ev_charging["annual_energy_mwh"].sum(),
                "flex_discharge_mwh": annual_ev_discharging["annual_energy_mwh"].sum(),
            },
            {
                "vector": "hydrogen",
                "network_import_mwh": network_balance.loc[network_balance["carrier"] == "hydrogen", "import_mwh"].sum(),
                "network_export_mwh": network_balance.loc[network_balance["carrier"] == "hydrogen", "export_mwh"].sum(),
                "known_local_generation_mwh": float("nan"),
                "known_end_use_mwh": hydrogen_loads,
                "flex_charge_mwh": float("nan"),
                "flex_discharge_mwh": float("nan"),
            },
            {
                "vector": "heat",
                "network_import_mwh": network_balance.loc[network_balance["carrier"] == "heat", "import_mwh"].sum(),
                "network_export_mwh": network_balance.loc[network_balance["carrier"] == "heat", "export_mwh"].sum(),
                "known_local_generation_mwh": thermal_heat["annual_energy_mwh"].sum(),
                "known_end_use_mwh": fixed_heat + thermal_heat["annual_energy_mwh"].sum(),
                "flex_charge_mwh": float("nan"),
                "flex_discharge_mwh": float("nan"),
            },
            {
                "vector": "cool",
                "network_import_mwh": float("nan"),
                "network_export_mwh": float("nan"),
                "known_local_generation_mwh": thermal_cool["annual_energy_mwh"].sum(),
                "known_end_use_mwh": thermal_cool["annual_energy_mwh"].sum(),
                "flex_charge_mwh": float("nan"),
                "flex_discharge_mwh": float("nan"),
            },
        ]
    )


def generate_assets():
    build_analysis(RESULTS_PATH, CASE_PATH, ANALYSIS_DIR)
    parsed = parse_results_csv(RESULTS_PATH)
    system_costs = parsed["SYSTEM COSTS"].iloc[0]
    annual_generation = pd.read_csv(ANALYSIS_DIR / "annual_generation_by_generator.csv")
    annual_input_loads = pd.read_csv(ANALYSIS_DIR / "annual_input_loads.csv")
    network_balance = pd.read_csv(ANALYSIS_DIR / "network_energy_balance.csv")
    annual_ev_charging = pd.read_csv(ANALYSIS_DIR / "annual_ev_charging_mwh.csv")
    annual_ev_discharging = pd.read_csv(ANALYSIS_DIR / "annual_ev_discharging_mwh.csv")
    hourly_generation = pd.read_csv(ANALYSIS_DIR / "hourly_generation_profiles.csv")
    hourly_input_loads = pd.read_csv(ANALYSIS_DIR / "hourly_input_load_profiles.csv")
    ev_charging = pd.read_csv(ANALYSIS_DIR / "ev_charging_hourly.csv")
    ev_discharging = pd.read_csv(ANALYSIS_DIR / "ev_discharging_hourly.csv")
    thermal_heat = pd.read_csv(ANALYSIS_DIR / "thermal_heat_hourly.csv")
    thermal_cool = pd.read_csv(ANALYSIS_DIR / "thermal_cool_hourly.csv")

    ASSET_DIR.mkdir(parents=True, exist_ok=True)

    save_bar_chart(
        ASSET_DIR / "system_cost_breakdown.png",
        "System cost breakdown",
        list(system_costs.index),
        [float(system_costs[k]) for k in system_costs.index],
        color=BLUE,
        ylabel="Annualized or reported value",
    )
    save_grouped_bar_chart(
        ASSET_DIR / "network_balance.png",
        "Annual network imports and exports",
        list(network_balance["carrier"]),
        {"import_mwh": list(network_balance["import_mwh"]), "export_mwh": list(network_balance["export_mwh"])},
        [GREEN, ORANGE],
    )

    gen_day = hourly_generation.groupby(["day", "period"], as_index=False)["power_mw"].sum()
    elec_load = hourly_input_loads[hourly_input_loads["load_type"] == "electric"].groupby(["day", "period"], as_index=False)["power_mw"].sum()
    for day in sorted(gen_day["day"].unique()):
        gp = gen_day[gen_day["day"] == day].sort_values("period")
        lp = elec_load[elec_load["day"] == day].sort_values("period")
        save_line_chart(
            ASSET_DIR / f"electricity_day_{int(day)}.png",
            f"Electricity vector profile - representative day {int(day)}",
            list(gp["period"]),
            {
                "PV generation (MW)": list(gp["power_mw"]),
                "Electric loads (MW)": list(lp["power_mw"]) if not lp.empty else [0.0] * len(gp),
            },
            [ORANGE, BLUE],
        )

    charge_matrix = ev_charging.groupby(["day", "period"], as_index=False)["value_kw"].sum().pivot(index="day", columns="period", values="value_kw").fillna(0.0)
    discharge_matrix = ev_discharging.groupby(["day", "period"], as_index=False)["value_kw"].sum().pivot(index="day", columns="period", values="value_kw").fillna(0.0)
    save_heatmap(ASSET_DIR / "ev_charging_heatmap.png", "EV charging heat map", charge_matrix, ["#F3F8FC", "#D7E8F3", "#A8CCE1", "#73ABC9", "#3D86B1", "#1E5F88"], "kW")
    save_heatmap(ASSET_DIR / "ev_discharging_heatmap.png", "EV discharging heat map", discharge_matrix, ["#FFF4F2", "#FAD3CB", "#F3A797", "#E97B67", "#D35443", "#A83C30"], "kW")

    thermal_matrix = thermal_heat.groupby(["Day", "period"], as_index=False)["power_mw"].sum().pivot(index="Day", columns="period", values="power_mw").fillna(0.0)
    save_heatmap(ASSET_DIR / "thermal_heat_heatmap.png", "Thermal heating demand heat map", thermal_matrix, ["#F7F9E8", "#E9F0BE", "#D3E08A", "#B8CF5B", "#95AD32", "#6D7E18"], "MW")

    vector_summary = build_vector_summary(network_balance, annual_generation, annual_input_loads, annual_ev_charging, annual_ev_discharging, thermal_heat, thermal_cool)
    return {
        "parsed": parsed,
        "annual_generation": annual_generation,
        "annual_input_loads": annual_input_loads,
        "network_balance": network_balance,
        "annual_ev_charging": annual_ev_charging,
        "annual_ev_discharging": annual_ev_discharging,
        "thermal_heat": thermal_heat,
        "thermal_cool": thermal_cool,
        "vector_summary": vector_summary,
    }


def append_graphics_section(doc, data):
    doc.add_page_break()
    add_heading(doc, "15. Quantitative Tables and Graphics", 1)
    add_paragraph(
        doc,
        "This section extends the narrative report with structured quantitative tables and figures generated from the detailed post-processing workflow. The purpose is to make the case easier to audit visually and to support fast comparison across costs, network exchanges, representative-day patterns, resource usage, and energy vectors. Because the current solver export does not include hourly network exchanges or converter-level dispatch, the figures below combine direct result outputs with reconstructed representative-day views where appropriate."
    )

    add_heading(doc, "15.1 Cost and Network Summary Tables", 2)
    system_costs = data["parsed"]["SYSTEM COSTS"].iloc[0]
    add_table(
        doc,
        ["Metric", "Value"],
        [[idx.replace("€", "EUR"), fmt_num(system_costs[idx], 2)] for idx in system_costs.index],
        [4.0, 2.3],
    )
    add_caption(doc, "Table 15.1. System cost summary extracted from the optimized Moires result file.")

    network_balance = data["network_balance"]
    add_table(
        doc,
        ["Carrier", "Import (MWh)", "Export (MWh)"],
        [[row["carrier"], fmt_num(row["import_mwh"], 2), fmt_num(row["export_mwh"], 2)] for _, row in network_balance.iterrows()],
        [2.0, 1.5, 1.5],
    )
    add_caption(doc, "Table 15.2. Annual network balance by energy carrier.")

    add_picture(doc, ASSET_DIR / "system_cost_breakdown.png", 6.2)
    add_caption(doc, "Figure 15.1. Reported cost and performance components of the optimized Moires solution.")

    add_picture(doc, ASSET_DIR / "network_balance.png", 6.2)
    add_caption(doc, "Figure 15.2. Annual import and export volumes by network carrier.")

    add_heading(doc, "15.2 Resource and Load Summary Tables", 2)
    annual_generation = data["annual_generation"]
    add_table(
        doc,
        ["Generator", "Annual generation (weighted MWh)"],
        [[row["generator"], fmt_num(row["annual_generation_mwh"], 3)] for _, row in annual_generation.iterrows()],
        [2.4, 2.8],
    )
    add_caption(doc, "Table 15.3. Weighted annual electricity generation reconstructed from installed PV capacity and representative-day profiles.")

    annual_input_loads = data["annual_input_loads"]
    add_table(
        doc,
        ["Load", "Type", "Profile kind", "Annual energy (weighted MWh)"],
        [
            [row["load"], row["load_type"], row["profile_kind"], fmt_num(row["annual_energy_mwh"], 3)]
            for _, row in annual_input_loads.iterrows()
        ],
        [1.1, 1.3, 1.7, 2.1],
    )
    add_caption(doc, "Table 15.4. Weighted annual input demand by load and profile category.")

    vector_summary = data["vector_summary"]
    add_table(
        doc,
        ["Vector", "Network import", "Network export", "Known local generation", "Known end use"],
        [
            [
                row["vector"],
                fmt_num(row["network_import_mwh"], 2),
                fmt_num(row["network_export_mwh"], 2),
                fmt_num(row["known_local_generation_mwh"], 2),
                fmt_num(row["known_end_use_mwh"], 2),
            ]
            for _, row in vector_summary.iterrows()
        ],
        [1.1, 1.3, 1.3, 1.4, 1.2],
    )
    add_caption(doc, "Table 15.5. Energy-vector summary using directly exported values plus known reconstructed quantities.")

    add_heading(doc, "15.3 Representative-Day Electricity and Flexibility Figures", 2)
    add_paragraph(
        doc,
        "The electricity vector graphics compare reconstructed PV output against direct electric loads from the input profiles. They do not include the full internal electric balance, because electrolyser demand, fuel-cell power output, and hourly network exchanges are not exported. Even with that limitation, the plots are useful for visualizing the strong midday generation window and the relative scale of local electric demand."
    )
    add_picture(doc, ASSET_DIR / "electricity_day_1.png", 6.2)
    add_caption(doc, "Figure 15.3. Representative day 1 electricity profile: reconstructed PV generation versus direct electric loads.")
    add_picture(doc, ASSET_DIR / "electricity_day_2.png", 6.2)
    add_caption(doc, "Figure 15.4. Representative day 2 electricity profile: reconstructed PV generation versus direct electric loads.")

    add_picture(doc, ASSET_DIR / "ev_charging_heatmap.png", 6.2)
    add_caption(doc, "Figure 15.5. EV charging heat map aggregated by representative day and hour.")
    add_picture(doc, ASSET_DIR / "ev_discharging_heatmap.png", 6.2)
    add_caption(doc, "Figure 15.6. EV discharging heat map aggregated by representative day and hour.")

    add_heading(doc, "15.4 Thermal and Vector Interpretation", 2)
    add_paragraph(
        doc,
        "The thermal heat map reinforces an important aspect of the narrative analysis: the flexible thermal load behaves as a comfort-constrained heating process with concentrated heating events and effectively zero cooling. The current export structure reveals the heating requirement directly but does not reveal the full source decomposition between heat-network imports, heat-pump operation, and any fuel-cell heat contribution. The figure should therefore be read as a demand-side view of thermal service rather than a complete supply balance."
    )
    add_picture(doc, ASSET_DIR / "thermal_heat_heatmap.png", 6.2)
    add_caption(doc, "Figure 15.7. Thermal heating demand heat map for the controllable thermal load.")

    add_heading(doc, "15.5 Reading the Graphics Carefully", 2)
    add_paragraph(
        doc,
        "Two interpretation cautions are worth keeping close to the figures. First, annual network plots describe the external interface of the optimized system, not the internal converter dispatch. Large electricity export and zero hydrogen import are therefore visible at the boundary, but the exact hourly paths through the electrolyser, storage, and fuel cell are not exposed unless the solver exporter is extended. Second, reconstructed generation and demand charts are faithful to the representative-day inputs and the installed capacities selected by the model, but they are not substitutes for a full hourly system balance. Even so, they materially improve the readability of the report by making the scale and timing of the main interactions visible at a glance."
    )


def build_updated_report():
    ensure_base_report()
    data = generate_assets()
    doc = Document(str(REPORT_PATH))
    append_graphics_section(doc, data)
    doc.save(str(REPORT_PATH))
    print(f"Updated report saved to: {REPORT_PATH}")


if __name__ == "__main__":
    build_updated_report()
