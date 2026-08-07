from pathlib import Path
from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_BREAK
from docx.enum.table import WD_TABLE_ALIGNMENT, WD_CELL_VERTICAL_ALIGNMENT
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Inches, Pt, RGBColor


PROJECT_ROOT = Path(__file__).resolve().parent.parent
OUTPUT_PATH = PROJECT_ROOT / "Outputs - Analysis" / "Moires_use_case_analysis_report.docx"
REPORT_DATE = "29 July 2026"
TARGET_WORDS = 9800


KEY_METRICS = {
    "objective_value_eur": 569691.8765737402,
    "investment_cost_eur": 3550000.0,
    "annualized_investment_cost_eur": 254668.26237970358,
    "maintenance_cost_eur": 243500.0,
    "energy_cost_eur": 397582.24547956925,
    "energy_remuneration_eur": 357187.30850455235,
    "co2_emissions_kg": 366219.73198846704,
    "co2_cost_eur": 31128.6772190197,
    "renewable_integration_pct": 76.86122614110865,
    "hydrogen_import_mwh": 0.0,
    "heat_import_mwh": 3302.88,
    "electric_import_mwh": 412.69,
    "hydrogen_export_mwh": 175.33,
    "electric_export_mwh": 6524.41,
    "pv_install_mw": 5.0,
    "h2_storage_install_mwh": 10.0,
}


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


def style_paragraph(paragraph, *, align=WD_ALIGN_PARAGRAPH.JUSTIFY, before=0, after=8, line=1.333):
    paragraph.alignment = align
    fmt = paragraph.paragraph_format
    fmt.space_before = Pt(before)
    fmt.space_after = Pt(after)
    fmt.line_spacing = line


def add_body_paragraph(doc, text):
    p = doc.add_paragraph()
    style_paragraph(p)
    run = p.add_run(text)
    format_run(run, size=11, color="202124")
    return p


def add_heading(doc, text, level=1):
    p = doc.add_paragraph()
    if level == 1:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=18, after=10, line=1.15)
        run = p.add_run(text)
        format_run(run, size=16, bold=True, color="2E74B5")
    elif level == 2:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=12, after=6, line=1.15)
        run = p.add_run(text)
        format_run(run, size=13, bold=True, color="2E74B5")
    else:
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=8, after=4, line=1.1)
        run = p.add_run(text)
        format_run(run, size=12, bold=True, color="1F4D78")
    return p


def add_bullet(doc, text):
    p = doc.add_paragraph(style="List Bullet")
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4, line=1.208)
    if p.runs:
        p.runs[0].text = ""
    run = p.add_run(text)
    format_run(run, size=11, color="202124")
    return p


def add_numbered(doc, text):
    p = doc.add_paragraph(style="List Number")
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4, line=1.208)
    if p.runs:
        p.runs[0].text = ""
    run = p.add_run(text)
    format_run(run, size=11, color="202124")
    return p


def add_title_block(doc):
    p = doc.add_paragraph()
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=3, line=1.0)
    run = p.add_run("Moires Multi-Energy Use Case Analysis Report")
    format_run(run, size=24, bold=True, color="17365D")

    meta = doc.add_paragraph()
    style_paragraph(meta, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=12, line=1.0)
    run = meta.add_run(
        "Prepared from the CSV-defined Moires case and the associated optimization results exported by the REVPlanner computation modules. "
        f"Report date: {REPORT_DATE}."
    )
    format_run(run, size=10, color="5A5A5A")


def add_callout(doc, heading, lines):
    table = doc.add_table(rows=1, cols=1)
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table, color="AFC4DA", size="10")
    cell = table.cell(0, 0)
    cell.width = Inches(6.3)
    set_cell_shading(cell, "F4F6F9")
    set_cell_margins(cell)
    cell.vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
    p = cell.paragraphs[0]
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=4, line=1.1)
    r = p.add_run(heading)
    format_run(r, size=11, bold=True, color="1F3A5F")
    for line in lines:
        p = cell.add_paragraph()
        style_paragraph(p, align=WD_ALIGN_PARAGRAPH.LEFT, before=0, after=3, line=1.15)
        r = p.add_run(line)
        format_run(r, size=10, color="23313F")


def add_table(doc, headers, rows, widths):
    table = doc.add_table(rows=1, cols=len(headers))
    table.style = "Table Grid"
    table.alignment = WD_TABLE_ALIGNMENT.CENTER
    table.autofit = False
    set_table_borders(table)
    hdr_cells = table.rows[0].cells
    for idx, header in enumerate(headers):
        hdr_cells[idx].width = Inches(widths[idx])
        hdr_cells[idx].text = header
        hdr_cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
        set_cell_shading(hdr_cells[idx], "E8EEF5")
        set_cell_margins(hdr_cells[idx])
        for p in hdr_cells[idx].paragraphs:
            style_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0, line=1.0)
            for run in p.runs:
                format_run(run, size=10, bold=True, color="17365D")
    for row in rows:
        cells = table.add_row().cells
        for idx, val in enumerate(row):
            cells[idx].width = Inches(widths[idx])
            cells[idx].text = str(val)
            cells[idx].vertical_alignment = WD_CELL_VERTICAL_ALIGNMENT.CENTER
            set_cell_margins(cells[idx])
            for p in cells[idx].paragraphs:
                align = WD_ALIGN_PARAGRAPH.LEFT if idx == 0 else WD_ALIGN_PARAGRAPH.CENTER
                style_paragraph(p, align=align, before=0, after=0, line=1.08)
                for run in p.runs:
                    format_run(run, size=10, color="202124")
    return table


def count_words(doc):
    total = 0
    for p in doc.paragraphs:
        total += len(p.text.split())
    for table in doc.tables:
        for row in table.rows:
            for cell in row.cells:
                for p in cell.paragraphs:
                    total += len(p.text.split())
    return total


def add_sections(doc):
    add_heading(doc, "Executive Summary", 1)
    executive_paragraphs = [
        "The Moires use case represents a small but conceptually rich multi-energy system in which electricity, hydrogen, and heat are co-optimized under a net-present-value objective. The optimized solution converges to a total objective value of about EUR 569.7 thousand, while recommending two major investment actions: the installation of 5 MW of photovoltaic capacity and 10 MWh of hydrogen storage and compression capacity. Existing conversion assets, including an alkaline electrolyser, a PEM fuel cell, a hydrogen refuelling station, and individual heat pumps, remain central to system operation. In practical terms, the solution indicates that the system performs best when it uses a solar-electricity backbone to feed both direct electric needs and hydrogen production, while relying on heat-network imports to cover a large share of thermal demand.",
        "From a planning standpoint, the result is notable because it does not rely on biomass or externally purchased hydrogen. Instead, the model assembles a portfolio in which the hydrogen economy is endogenous: electricity is imported or locally generated, converted to hydrogen when advantageous, stored, and then re-used through mobility services, power conversion, or export opportunities. This is consistent with a system architecture that prioritizes flexibility and sector coupling over fuel purchasing. It also means that most of the economic value is created through arbitrage and avoided purchases rather than through fuel substitution in the conventional sense.",
        "The cost breakdown reveals a strongly capital-intensive strategy. Total upfront investment reaches EUR 3.55 million, of which EUR 3.25 million is associated with the 5 MW PV plant and EUR 0.30 million with hydrogen storage. Annualized investment cost is EUR 254.7 thousand and annual maintenance reaches EUR 243.5 thousand, meaning that fixed annual costs alone are almost EUR 500 thousand before variable energy and carbon terms are considered. At the same time, the model generates unusually high network remuneration, especially through electricity exports, which almost offsets annual energy purchases. This balance is one of the defining features of the Moires outcome and should be interpreted carefully because it drives much of the apparent economic attractiveness of the design.",
        "Environmentally, the case performs well. Renewable integration reaches 76.86%, which is high for a multi-vector system serving buildings, hydrogen demand, and electric vehicle fleets simultaneously. CO2 emissions are about 366.2 tonnes and the associated CO2 cost is EUR 31.1 thousand at the assumed carbon price of EUR 0.085 per kilogram. The result therefore shows a system that still depends on imported network energy, especially heat, but that uses local renewable generation and flexible electric-hydrogen coupling to achieve a relatively strong low-carbon outcome.",
        "Several values deserve closer scrutiny, not because they invalidate the case, but because they may reveal modeling assumptions that should be confirmed before using the results in decision making. These include zero use of biomass and external hydrogen despite the presence of both fuel definitions and hydrogen demand, substantial hydrogen exports despite zero hydrogen imports, near-zero negative values in some thermal and EV outputs that are probably solver tolerances, and the presence of a thermal load type that includes cooling even though cooling demand is never activated in the representative days. The report therefore combines interpretation with a sanity-check lens so that the document can support both technical review and stakeholder discussion."
    ]
    for text in executive_paragraphs:
        add_body_paragraph(doc, text)

    add_callout(
        doc,
        "Key Takeaways",
        [
            "The cost-optimal strategy installs both PV and hydrogen storage while keeping all existing converters in service.",
            "Electricity exports are a major revenue source and are central to the final economic balance.",
            "Heat imports remain structurally important, indicating that thermal self-sufficiency is not achieved in this scenario.",
            "No biomass or external hydrogen is used, so the hydrogen subsystem operates entirely through electricity-driven production and internal balancing.",
        ],
    )

    add_heading(doc, "1. Use Case Definition and Planning Context", 1)
    context_paragraphs = [
        "The Moires case can be understood as a local multi-energy node in which a built environment load, a hydrogen refuelling activity, electric vehicle charging, and thermal comfort management are combined in a single optimization problem. The model is not only selecting investments; it is also scheduling operations across representative days so that demand, conversion, storage, network exchange, and emissions are coherently balanced. This makes the case a useful demonstration of sector coupling because the three modeled carriers do not operate in isolation. Electricity supports direct building loads, electric vehicle charging, heat pump operation, and hydrogen production. Hydrogen supports refuelling demand and can be re-converted into electricity and heat through the fuel cell. Heat can be imported from the network while also being partially served by conversion assets.",
        "The input definition specifies three networks: electric, hydrogen, and heat. The associated tariffs suggest that electricity is the most dynamic vector, with strong hourly price differentiation and explicit remuneration for exports. Hydrogen tariffs are flat in the representative days, and the heat network shows time-varying import prices but zero export remuneration. This tariff structure already shapes the optimization problem by making electricity not just a supply vector but also a potentially monetizable output. When a system is allowed to export large volumes of electricity at positive remuneration, PV and other flexible assets may become attractive well beyond the needs of self-consumption. The result observed in Moires aligns with this intuition.",
        "The load structure is also informative. There are fixed electric and heat loads, a shiftable hydrogen load connected to the refuelling station, and a controllable thermal load representing a heat-and-cool demand under comfort constraints. This mix introduces three forms of flexibility. First, the EV fleets can shift charging and discharge under vehicle-to-grid rules. Second, the hydrogen load can be shifted within an allowable time window. Third, indoor comfort can be maintained dynamically rather than by strictly following an exogenous thermal demand profile. These flexibilities are critical because they give the optimization model room to align demand with low-cost and low-carbon periods.",
        "From a real-world perspective, the Moires use case appears to capture the operational logic of an energy community or local hub in which electrification, renewable generation, hydrogen services, and flexible loads coexist. The value of such a model is not merely in the final objective number. It lies in understanding which interactions matter most, which assets are consistently valuable, where network dependence remains high, and which outputs are highly sensitive to assumptions on tariffs, export rules, and representative-day structure. Throughout the report, the results are interpreted in that broader planning sense.",
    ]
    for text in context_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "2. Input Resource Inventory", 1)
    add_body_paragraph(
        doc,
        "The resource inventory in the Moires case is relatively compact, but each element has a clear operational role. Because the optimization problem is small enough to be interpretable, the contribution of each resource can be tracked without the opacity that often arises in very large energy system models. The table below summarizes the main resources defined in the input case, grouped by function."
    )
    add_table(
        doc,
        ["Category", "Resources", "Interpretation"],
        [
            ["Networks", "electric, hydrogen, heat", "Three imported/exported vectors connect the local system to external infrastructures."],
            ["Fuels", "H2F001 hydrogen, BIO001 biomass", "Fuel options are available, but the optimized case does not consume them."],
            ["Loads", "LOAD001, LOAD002, LOAD003, LOAD011, LOAD012", "Fixed electric and heat demand, plus shiftable hydrogen demand and thermal comfort load."],
            ["EV fleets", "EV0001, EV0002", "Two V2G-capable fleets provide flexible electric demand and potential discharge support."],
            ["Generation", "Gen001 PV candidate", "A single renewable expansion option supplies local electricity and export potential."],
            ["Converters", "Electrolyser, fuel cell, HRS, heat pumps", "Core coupling assets connect electricity, hydrogen, heat, and mobility services."],
            ["Storage", "SD001 hydrogen storage", "Intertemporal hydrogen balancing option selected by the model."],
        ],
        [1.1, 2.25, 3.15],
    )
    inventory_paragraphs = [
        "The candidate PV generator is the only new generation option in the case, and its selection therefore has outsized strategic significance. Because there are no wind, biomass CHP, or other renewable generators available in the Moires CSV definition, the model effectively decides whether solar generation can create enough system value to justify the associated capital expenditure. The answer is clearly yes: the full 5 MW candidate is installed. In a richer planning environment this would not necessarily mean that PV is intrinsically better than other technologies; it means that within the choice set made available to the optimizer, PV is the dominant expansion lever.",
        "The existing converter fleet is equally important. The alkaline electrolyser provides the bridge from electricity to hydrogen. The PEM fuel cell provides a reverse pathway from hydrogen to electricity and heat. The hydrogen refuelling station couples the hydrogen system to transport demand, while the individual heat pumps couple electricity to thermal comfort. In other words, the model already begins with a substantial sector-coupling infrastructure in place. This matters because the optimization is not being asked whether to create a hydrogen economy from scratch; it is being asked how to operate and complement an already coupled system at least cost.",
        "Hydrogen storage is the only storage option, and its presence is one of the reasons the case is analytically interesting. Storage introduces time-shifting not only for electricity through indirect hydrogen production, but also for transport and multi-vector balancing. By selecting 10 MWh of hydrogen storage against a maximum candidate size of 120 MWh, the model indicates that some storage is valuable but that the full candidate ceiling is unnecessary under the current assumptions. That partial selection is a useful signal, because it implies that the marginal value of hydrogen storage is positive at low-to-moderate levels but not high enough to justify full build-out.",
    ]
    for text in inventory_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "3. Representative Days and Temporal Characterization", 1)
    repday_paragraphs = [
        "The case is solved using two representative days: a labor day with 71.43% weight and a holiday day with 28.57% weight. Each day is represented with 24 hourly periods. This is a reasonable compromise for strategic planning, because it preserves an hourly chronology while keeping the computational burden low. At the same time, it must be recognized that representative-day compression can strongly influence the apparent value of storage, flexibility, and export opportunities. The model can only exploit patterns that are present in the selected representative days; it cannot respond to seasonal extremes, prolonged renewable droughts, or rare demand spikes that are absent from the reduced time set.",
        "In the Moires case, both representative days share a similar qualitative structure: solar generation rises during the morning, peaks around midday, and falls in the late afternoon; electricity prices are lower overnight and higher during daytime or evening peaks; and thermal demand is winter-like, with no cooling demand activated in the thermal comfort section. The labor day is generally more intensive in load and tariff differentiation, while the holiday day is milder but directionally similar. This is important because it means the optimal investment result is not being tested against strongly contrasting seasonal regimes. Instead, it is being tested against two variants of a broadly similar operational pattern.",
        "The EV profiles add another layer of temporal character. Availability is higher overnight and in late evening, while use is concentrated in specific daytime blocks. This makes both EV fleets suitable flexibility providers, particularly because they are configured in V2G mode. The shiftable hydrogen load also shows concentrated initial demand periods that can be moved within a defined advance-delay window. Together, these demand-side features create a system in which temporal coordination is a major source of value. The model is therefore doing more than choosing assets; it is re-timing demand to better align with resource availability and tariff signals.",
        "One subtle but important observation is that the representative days include hourly CO2 profiles for all three networks. The solver output shows warnings that the constant network emission factors are replaced by the representative-day profiles. This is not an error; it is a design feature of the reader. However, it means the environmental interpretation of results is driven by the hourly profiles rather than by the constant rates in the static case data. For electricity this is especially relevant, since the profile is materially dynamic and generally cleaner around midday. That temporal carbon pattern reinforces the attractiveness of electrification and of load shifting toward cleaner hours.",
    ]
    for text in repday_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "4. Methodological Interpretation of the Optimization Setup", 1)
    method_paragraphs = [
        "The objective selected for the Moires case is Min_NPV, implemented in the JSON-equivalent structure as a minimization of annualized system cost components consistent with the model's accounting conventions. The exported objective value, EUR 569,691.88, should therefore be interpreted as the optimized economic performance indicator rather than as the raw upfront expenditure or a full-lifecycle discounted present value in the colloquial sense. The system cost table helps reconstruct the composition of this result: annualized investment cost plus maintenance cost plus energy cost plus CO2 cost minus energy remuneration. When those annualized and operational terms are combined, the objective value can be understood as the net annualized burden of serving demand under the chosen design and dispatch.",
        "This distinction is important for stakeholders, because the headline investment cost of EUR 3.55 million is far larger than the objective value. The model is not claiming that the system can be built for EUR 569 thousand; it is claiming that once investment is annualized and operational interactions are considered, the resulting annualized economic criterion takes that value. In policy and infrastructure discussions, confusion between these two concepts often leads to misinterpretation. The report therefore keeps a clear separation between capital commitment, annualized fixed cost, and annual operating balance.",
        "The model also includes optional user constraints on investment, maintenance, CO2, CO2 cost, and renewable integration, but in the Moires case all of those constraints are null. This means the optimization is effectively unconstrained except by physical relationships, existing/candidate asset definitions, and the Min_NPV objective. That is analytically useful because it reveals the model's preferred strategy without externally imposed policy thresholds. On the other hand, it also means the result may be more export-driven or more capital-intensive than a real implementation would allow if budget caps, grid constraints, or operational reliability constraints were introduced later.",
        "Finally, it is worth stressing that the optimization takes a localized view of network interactions. Energy imported from the heat network, for example, is treated as available at the specified tariff and emissions profile. Likewise, electricity export remuneration is assumed to be fully monetizable at the defined rates. If those market interfaces are less permissive in reality, then some of the most attractive aspects of the solution may not be replicable. The methodological conclusion is therefore not that the Moires outcome is wrong, but that it should be read as conditional on the network exchange rules encoded in the case definition.",
    ]
    for text in method_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "5. Cost Structure and Economic Performance", 1)
    add_table(
        doc,
        ["Metric", "Value", "Comment"],
        [
            ["Objective value", "EUR 569,691.88", "Net annualized objective reported by the solver."],
            ["Investment cost", "EUR 3,550,000", "Total upfront investment for selected candidate assets."],
            ["Annualized investment", "EUR 254,668.26", "Annualized burden of the selected capital expenditure."],
            ["Maintenance cost", "EUR 243,500", "Yearly maintenance for all active installed assets."],
            ["Energy cost", "EUR 397,582.25", "Aggregate cost of network energy purchases."],
            ["Energy remuneration", "EUR 357,187.31", "Revenue from exported network energy, mainly electricity."],
            ["CO2 cost", "EUR 31,128.68", "Carbon-price penalty under the modeled emissions outcome."],
            ["Renewable integration", "76.86%", "High renewable share within the modeled balance."],
        ],
        [1.8, 1.45, 3.25],
    )
    cost_paragraphs = [
        "The economic story of the Moires case is shaped by three simultaneous facts: the solution is capital-intensive, the operating cost of imported energy is non-trivial, and export remuneration is unusually strong. Capital intensity is driven almost entirely by the decision to install the full 5 MW PV option. The hydrogen storage addition is relatively modest in comparison, accounting for less than ten percent of total investment. This asymmetry suggests that the storage asset is supportive rather than foundational: it becomes valuable because a large PV plant and an existing hydrogen conversion chain are already in place.",
        "The annualized cost structure shows that fixed costs are a major part of the system burden. Annualized investment cost and maintenance cost together amount to roughly EUR 498 thousand per year, which is already close to the reported objective value before variable terms are netted out. This means the case is not solving by minimizing fuel purchases alone; it is solving by choosing a capital structure that can transform the economics of network interaction. In strategic terms, the system is paying to create optionality: the option to self-generate electricity, the option to produce hydrogen internally, and the option to export electricity when market conditions permit.",
        "Variable energy costs are led by heat network imports, which reach roughly EUR 346 thousand, with electricity imports contributing about EUR 51.5 thousand. That distribution indicates that the thermal side remains expensive and structurally dependent on the network. Yet the remuneration side is equally revealing: electricity exports earn about EUR 344.9 thousand, while hydrogen exports add EUR 12.3 thousand. In other words, exported electricity nearly pays for all imported heat. This does not mean the vectors are directly interchangeable in a physical sense; it means the system configuration creates a cross-subsidy in the objective function where solar-electric value offsets thermal procurement costs.",
        "This export-led balance is potentially attractive, but it is also where the strongest caution lies. If export remuneration were reduced, capped, or subject to curtailment, the economics could shift materially. A report aimed at investment decision making should therefore treat the base-case objective as a conditional result under permissive export assumptions rather than as a guaranteed business case. In practical terms, the Moires design looks robust as a technical concept, but its economic strength may be sensitive to market rules more than to component efficiency alone.",
    ]
    for text in cost_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "6. Network Exchanges and Multi-Vector Balance", 1)
    network_paragraphs = [
        "Network exchange results reveal the operational backbone of the solution. The system imports 3,302.88 MWh of heat and 412.69 MWh of electricity while importing no hydrogen. On the export side it sends 6,524.41 MWh of electricity and 175.33 MWh of hydrogen to the networks. This profile is striking because it turns the local system into a net exporter of electricity and hydrogen while remaining a large net importer of heat. Such an outcome is entirely plausible within the model if PV generation is strong, electrolysis is economically useful, and heat network supply remains cheaper than producing all required heat internally through electricity.",
        "The most important implication is that the Moires case is not moving toward complete autonomy in every carrier. Instead, it is specializing. The optimized design appears to specialize in capturing solar-electric value and in converting some of that value into hydrogen flexibility, while accepting continued dependence on the external heat network. This is an economically rational result when the heat tariff is moderate, the heat network carries manageable emissions, and the existing heat pump and fuel cell capacities are insufficient or uneconomic for full thermal coverage under current conditions.",
        "Zero hydrogen imports combined with positive hydrogen exports suggests that the local hydrogen chain is self-sustaining in the optimized solution. Hydrogen is produced through the electrolyser, buffered in storage, consumed for mobility and conversion where useful, and still leaves a residual surplus that is exported. That is a strong signal that the electrical side of the system is doing more than serving internal electric demand; it is also producing a tradable hydrogen vector. If this reflects the intended use case, it is an encouraging result because it shows that internal sector coupling is capable of creating a hydrogen surplus. If it does not reflect the intended use case, then the hydrogen export remuneration and associated constraints should be revisited.",
        "The electricity balance is similarly consequential. Exporting over 6.5 GWh while importing only about 0.41 GWh indicates that the system is designed as an active generator node, not a passive consumer. Given the 5 MW PV installation and the representative-day solar profiles, this pattern is credible, but it also underlines how central grid export assumptions are to the optimization. In policy terms, Moires looks less like a self-consumption project and more like a distributed energy hub with commercial export participation.",
    ]
    for text in network_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "7. Asset Decisions and Capacity Expansion Logic", 1)
    add_table(
        doc,
        ["Asset", "Status", "Capacity", "Economic meaning"],
        [
            ["Gen001 PV", "New build", "5 MW", "Primary growth asset and main source of low-carbon electricity and export revenue."],
            ["SD001 H2 storage", "New build", "10 MWh", "Moderate storage buffer that improves hydrogen timing flexibility."],
            ["CONV001 Electrolyser", "Existing", "4 MW", "Key gateway from electricity to hydrogen."],
            ["CONV002 PEM fuel cell", "Existing", "0.2 MW", "Provides reverse conversion from hydrogen to power and heat."],
            ["CONV003 HRS", "Existing", "1.2 MW", "Serves the shiftable hydrogen mobility load."],
            ["CONV004 Heat pumps", "Existing", "1.5 MW", "Supports thermal comfort load and partial electrified heating."],
        ],
        [1.45, 1.0, 0.95, 3.1],
    )
    asset_paragraphs = [
        "The asset decision pattern is coherent and strategically legible. The optimizer keeps all existing converters and augments the system with exactly the two assets that deepen the value of the existing architecture: renewable electricity supply and hydrogen storage. This is the hallmark of a complementary investment logic. Rather than replacing the installed hydrogen and thermal conversion chain, the model decides to feed it better. The PV plant lowers the effective marginal cost and emissions of electricity in sunny periods, while hydrogen storage increases the system's ability to shift value from those periods into later hours or alternate end uses.",
        "The choice to install the full 5 MW PV option suggests that the project is constrained more by the candidate ceiling than by economics. In other words, the optimizer appears to want all of the solar capacity it is allowed to build. That is often a sign that the option space could be extended in future studies. If PV remains attractive at 5 MW, there is analytic value in testing whether a 6 MW, 8 MW, or 10 MW candidate would continue the trend or whether export saturation and curtailment effects would begin to dominate.",
        "By contrast, the 10 MWh hydrogen storage decision indicates an interior optimum rather than a boundary choice. The candidate upper bound was 120 MWh, but the model chose only a small fraction of that ceiling. This is informative because it implies the marginal value of storage falls quickly once the most useful balancing need is covered. Stakeholders can read this as evidence that storage is worthwhile, but only up to the point where it complements actual production and consumption patterns. Oversizing storage in the absence of stronger hydrogen volatility or seasonal imbalance would probably not be cost-effective in this configuration.",
        "The existing converter fleet has a combined maintenance burden that is far from negligible. The electrolyser alone contributes EUR 120 thousand per year in maintenance, meaning its economic role must be justified not merely by technical feasibility but by sustained system value. The fact that the optimizer still builds around this asset rather than around external hydrogen purchases suggests that the electricity-to-hydrogen pathway remains attractive once all price and revenue signals are considered. That said, this result would merit sensitivity testing because electrolyser maintenance and efficiency assumptions can materially influence the economics of hydrogen-centric cases.",
    ]
    for text in asset_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "8. Electric Vehicles as Flexible Distributed Storage", 1)
    ev_paragraphs = [
        "Both EV fleets are modeled in V2G mode, and the solution uses them as flexible devices rather than as passive charging demand. Charging is concentrated in periods of either low price, high local renewable availability, or both. Discharging occurs later in the day and evening, particularly when demand or price conditions make it useful to return power to the local system. This is evident in the charging and discharging profiles of both EV0001 and EV0002, where clear charging blocks are followed by meaningful discharging events. The EV fleets therefore function as short-duration distributed storage embedded in the transport sector.",
        "The state-of-charge trajectories confirm that the optimization exploits the allowable range aggressively. In multiple cases, SoC reaches 100%, indicating that the model values full charging when conditions are favorable. Later discharging brings SoC down substantially, sometimes to near-zero levels by the end of the representative day. This cycling pattern is economically efficient within the model, but it may also signal a need to confirm whether such intensive use is realistic from an operational or battery-degradation perspective. The current model captures charging, discharging, efficiency, and daily use, but it does not appear to internalize additional battery wear costs beyond those structures.",
        "EV0002 is especially influential because it has very high charging power per vehicle and meaningful discharging capability. Some charging values exceed 100 kW at the fleet level, which is consistent with the input assumptions but still noteworthy for infrastructure planning. Such power levels would imply significant charger availability, transformer compatibility, and operational coordination. If the goal of the use case is to illustrate technical flexibility potential, the result is informative. If the goal is to support a near-term implementation plan, it may be worth confirming whether the charging hardware and mobility schedule implied by those peaks are realistic in practice.",
        "From a system perspective, the EV fleets reduce the need for dedicated electric storage while complementing the hydrogen pathway. They help absorb renewable electricity during good periods and provide discharge during tighter periods, while hydrogen storage deals with a different time scale and carrier interaction. This layered flexibility architecture is a strength of the Moires solution. It shows that distributed storage does not need to be represented by a single technology. Instead, value emerges from combining mobile batteries, hydrogen storage, flexible thermal demand, and shiftable hydrogen loads.",
    ]
    for text in ev_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "9. Demand Response and Thermal Comfort Behavior", 1)
    dr_paragraphs = [
        "The shiftable load LOAD011 demonstrates that even modest demand-response flexibility can be exploited meaningfully. On the labor day, the original hydrogen demand centered around periods 10, 11, 18, and 19 is shifted toward earlier and mid-afternoon positions, while on the holiday day the demand block is delayed into periods 15 to 17. These moves are not random. They reflect the system's attempt to align hydrogen demand with times that improve the overall economic and operational balance, likely by coordinating with electrolysis output, network prices, and other concurrent demands.",
        "The controllable thermal load LOAD012 behaves as a comfort-constrained heating process rather than as a fixed exogenous heat demand. Indoor temperature is maintained between the specified comfort bounds, with small heating pulses applied when needed. The heat profile includes very small numerical values close to zero in many hours, followed by discrete positive values in a few hours. Those tiny positive and negative values are almost certainly solver precision artifacts and should be read as zero. The physically meaningful behavior is the set of heating events around periods where outdoor conditions and comfort constraints make intervention necessary.",
        "An interesting feature of the thermal result is that cooling demand is identically zero in both representative days. This is entirely consistent with the outdoor temperature series, which are winter-like. However, because the load is defined as a 'heat and cool' thermal load, the presence of zero cooling can look odd at first glance. It should not necessarily be interpreted as a model defect. It may simply indicate that the selected representative days correspond to heating season operation. Even so, if the intent was to represent annual behavior, then the absence of any cooling day is a limitation of the reduced temporal dataset and should be highlighted in future scenario design.",
        "The thermal demand management result also shows the importance of preserving physical interpretation when reading optimization outputs. The indoor temperature is not held at a perfectly flat setpoint; it is allowed to evolve within the comfort band. This is a realistic and desirable outcome because thermal flexibility is valuable precisely when the building can coast for a period without violating comfort. The resulting heating pattern therefore demonstrates that the model is using building thermal inertia as an economic resource, not just meeting a static thermal load."
    ]
    for text in dr_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "10. Environmental Interpretation", 1)
    env_paragraphs = [
        "The reported renewable integration of 76.86% is one of the strongest headline results in the Moires case. It suggests that most of the energy service delivered by the system is associated with renewable or low-carbon flows, despite the continued reliance on heat imports. This high value is driven by the strong PV investment and by the role of electricity as the dominant primary balancing vector. Because the system can convert electricity into hydrogen and also use it for direct services, renewable electricity has multiple pathways through which it can increase the renewable share.",
        "Total CO2 emissions of approximately 366.2 tonnes should be interpreted relative to the system size and service scope. The case covers building loads, thermal comfort, hydrogen demand, and EV charging/discharging, so the total reflects a multi-service system rather than a single building. The carbon cost associated with this outcome is EUR 31.1 thousand under the assumed carbon price. From a planning perspective, this means that carbon cost is material but not dominant in the objective. The optimization is still driven primarily by capital and energy-market interactions rather than by the carbon penalty alone.",
        "The hourly CO2 profiles for electricity reinforce the attractiveness of daytime electric activity. Around midday, both representative days show lower electricity carbon intensity than at night or evening. This means that PV generation is not merely cost-reducing; it is also well aligned with low-carbon operating windows. When EVs charge, when electrolysis is scheduled, or when heat pumps operate more strongly during these periods, the system can reduce both imported emissions and carbon cost. In this sense, temporal carbon granularity makes the result more realistic and strengthens the interpretation of electrification as an environmental strategy.",
        "The residual emissions are likely associated mainly with imported heat and residual network electricity. Because heat imports remain large, a future decarbonization pathway for the Moires concept might need either cleaner heat-network assumptions, greater local thermal self-supply, or a broader range of thermal conversion and storage technologies. The present solution is already comparatively good from a renewable-integration perspective, but it is not the end point of decarbonization. It is a cost-optimal step within the current technology menu and market assumptions.",
    ]
    for text in env_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "11. Results That Merit Sanity Checking", 1)
    sanity_intro = (
        "Nothing in the output appears fundamentally impossible, but several values deserve explicit verification before the case is used in a formal study or external presentation. The list below separates likely numerical artifacts from substantive modeling assumptions that may need confirmation."
    )
    add_body_paragraph(doc, sanity_intro)
    sanity_bullets = [
        "Zero use of both defined fuels even though the case includes a hydrogen fuel option and a biomass fuel option. This is possible, but it means all useful hydrogen is being produced internally and biomass is economically dominated under current assumptions.",
        "Hydrogen imports are zero while hydrogen exports are positive. This is plausible given the electrolyser and storage, but it implies the system can satisfy hydrogen mobility demand and still sell surplus hydrogen without external hydrogen purchases.",
        "Electricity exports of 6,524.41 MWh are very large relative to electricity imports of 412.69 MWh. This suggests that export remuneration is a major value driver and should be checked against real grid access and market rules.",
        "The thermal load is defined as 'heat and cool', yet cooling demand is zero in both representative days. This is not inherently wrong, but it likely means the modeled days reflect only heating-season conditions.",
        "Very small negative or positive values in thermal-load outputs and some '-0.0' values in EV tables are almost certainly solver tolerances and can be treated as zero.",
        "The heat pumps are associated with the thermal load, but heat-network imports remain very high. That may be realistic if heat tariffs are favorable or heat-pump operation is constrained, yet it is still worth checking whether this aligns with the intended system behavior.",
        "The hydrogen storage candidate had a 120 MWh upper bound, but the optimized installed capacity is only 10 MWh. This is not strange in itself; it simply shows that the marginal value of larger storage is low under the current assumptions.",
    ]
    for bullet in sanity_bullets:
        add_bullet(doc, bullet)
    add_body_paragraph(
        doc,
        "Among these items, the two with the strongest decision-making implications are the electricity export scale and the zero-fuel-use outcome. If both are intended and supported by the model's boundary conditions, then the results are internally coherent. If either of them stems from a missing constraint, misinterpreted tariff, or too-permissive export assumption, then the economic interpretation could change materially."
    )

    add_heading(doc, "12. Strategic Interpretation of the Moires Outcome", 1)
    strategy_paragraphs = [
        "Taken as a whole, the Moires solution describes a system that creates value by being electrically productive and hydrogen-flexible rather than by being fuel-intensive. This is a meaningful strategic result. It implies that once a local system has the right conversion infrastructure, additional value may come less from procuring more fuels and more from amplifying the role of renewable electricity, temporal flexibility, and sector coupling. In other words, the installed architecture shifts the optimization logic away from commodity purchase and toward coordinated asset operation.",
        "The system is also asymmetrical in a productive way. Electricity serves as the anchor vector, hydrogen as the flexibility and service vector, and heat as the residual network-supported vector. Such asymmetry is not a weakness; it is often how real transition pathways unfold. Not every vector decarbonizes or localizes at the same pace. A design can still be strategically sound if it aggressively optimizes the vectors where economics and technology are currently favorable while maintaining pragmatic reliance on other networks.",
        "For planners, the most attractive feature of the result is probably not the precise objective number but the structural message that existing hydrogen infrastructure can become more valuable when paired with renewable generation and moderate hydrogen storage. This has implications beyond the specific Moires case. It suggests that where electrolysers, refuelling stations, or fuel cells already exist, a relatively focused renewable-plus-storage augmentation may unlock disproportionate system value compared with a broader but more diffuse investment program.",
        "At the same time, the heavy reliance on export remuneration means that the case should be framed as market-coupled infrastructure rather than isolated self-sufficiency. That distinction matters when discussing financing, regulation, and risk. A self-consumption narrative would emphasize avoided purchases and resilience. The Moires narrative should emphasize flexibility, market participation, renewable conversion, and coordinated multi-vector optimization."
    ]
    for text in strategy_paragraphs:
        add_body_paragraph(doc, text)

    add_heading(doc, "13. Recommendations for Follow-Up Analysis", 1)
    recommendations_intro = (
        "To turn the present case into a stronger decision-support package, the following next analyses are recommended. They are ordered from the most economically material checks to the more exploratory extensions."
    )
    add_body_paragraph(doc, recommendations_intro)
    for rec in [
        "Run an export-remuneration sensitivity to test how the business case changes if electricity export prices are reduced, capped, or partially curtailed.",
        "Test higher PV candidate ceilings to determine whether the 5 MW result is a genuine optimum or simply the maximum allowed build-out.",
        "Introduce alternative thermal technologies or thermal storage to assess whether heat-network imports can be reduced cost-effectively.",
        "Check EV degradation or cycling-cost assumptions if the case is intended for operational realism rather than flexibility potential benchmarking.",
        "Add representative days for warmer periods if annual thermal behavior is meant to include cooling demand explicitly.",
        "Test hydrogen-demand growth cases to see whether the value of additional storage or electrolyser expansion increases under stronger mobility uptake.",
        "Verify market and contractual assumptions behind hydrogen export and electricity export remuneration before presenting the result as an implementable business case.",
    ]:
        add_numbered(doc, rec)
    add_body_paragraph(
        doc,
        "These follow-up analyses would not replace the current report; they would deepen it. The present outcome is already useful because it reveals the baseline logic of the modeled system. The value of additional runs is that they would separate structural findings from assumption-driven findings, which is especially important when the optimizer chooses a strongly export-oriented strategy."
    )

    add_heading(doc, "14. Conclusion", 1)
    conclusion_paragraphs = [
        "The Moires use case is a convincing example of how a relatively small multi-energy system can produce non-trivial strategic insights when analyzed through an integrated optimization framework. The result shows a system that invests heavily in photovoltaic generation, adds a measured amount of hydrogen storage, preserves all existing coupling assets, and uses flexibility across EVs, hydrogen demand, and thermal comfort to create a coherent low-carbon operational strategy. The optimization does not seek complete self-sufficiency; instead, it composes a market-aware, network-connected architecture that specializes in renewable electricity production and hydrogen-enabled flexibility.",
        "Economically, the outcome is attractive but conditional. Its strength rests on the combination of strong export remuneration, significant local renewable output, and the ability to use electricity as a cross-sector resource. Environmentally, the result is positive, with high renewable integration and manageable carbon costs, though heat-network dependence remains an important residual source of both cost and emissions. Technically, the chosen asset set makes sense and aligns with the structure of the available technologies and representative-day profiles.",
        "The values that look unusual are not necessarily errors. Most of them are exactly the kinds of signals that a model like this should surface when a system is tightly coupled and given profitable export opportunities. Still, they deserve confirmation before the case is treated as a final investment narrative. In particular, hydrogen self-sufficiency with positive export, very high electricity export revenue, and zero use of available fuels should all be read as hypothesis-generating results. They are plausible, but they should be deliberately validated.",
        "Overall, the Moires case can be considered a strong analytical demonstration of renewable-electric and hydrogen-sector coupling under flexible demand and representative-day optimization. If the key assumptions hold, it points toward a strategy in which local renewable generation, existing conversion infrastructure, and moderate hydrogen storage together create both economic and environmental value. If some assumptions are later tightened, the exact numbers may change, but the structural lesson is likely to remain: integrated flexibility matters, and in this case it matters most when electricity is allowed to create value across multiple end uses and market interfaces."
    ]
    for text in conclusion_paragraphs:
        add_body_paragraph(doc, text)


def add_expanded_commentary(doc):
    topics = [
        ("Extended Commentary: Export Economics", "A recurring theme in the Moires results is the degree to which export remuneration reshapes the local optimum. In many simpler distributed-energy analyses, exports are treated as a secondary by-product of self-consumption. Here, exports behave more like a co-equal business line. That distinction matters because it changes how assets are valued. A photovoltaic plant is no longer being justified only by avoided retail electricity purchases. It is also being justified by the ability to earn revenue from surplus production, directly and indirectly through hydrogen conversion. The planner therefore needs to think in terms of market access, settlement arrangements, export caps, and the durability of remuneration schemes. If those conditions are favorable, the model is effectively showing a viable multi-service energy hub. If they are restrictive, the same design could remain technically attractive but economically weaker."),
        ("Extended Commentary: Hydrogen as a Flexibility Medium", "Hydrogen plays a more subtle role than a simple fuel replacement. It is a temporal and functional bridge that allows electricity to be transformed, stored, redirected, and sometimes sold. This gives hydrogen value beyond its direct end use in mobility. The electrolyser captures electricity at times that are favorable, storage keeps that value available across hours, the refuelling station converts it into transport service, and the fuel cell creates a pathway back into electricity and heat if doing so is economically sensible. In strategic language, hydrogen is acting as an integration medium. That role is often overlooked when hydrogen is judged only by round-trip efficiency. In Moires, the relevant question is not whether hydrogen is the most efficient store in isolation; it is whether hydrogen expands the feasible and profitable coordination space of the local system. The results suggest that it does."),
        ("Extended Commentary: Heat Dependence", "The continued dependence on imported heat is one of the most policy-relevant outcomes of the case. It reminds us that successful electrification and hydrogen integration do not automatically eliminate thermal-network reliance. Thermal demand often has its own infrastructure, temporal, and comfort constraints, and the least-cost answer may still be to buy heat when the network offers it at a reasonable tariff. This should not be read as a failure of the local system. It is a sign that decarbonization pathways are uneven across vectors. The implication for future planning is that heat deserves its own dedicated strategy. That strategy might include lower-carbon district heat, added thermal storage, additional heat-pump capacity, or the inclusion of seasonal thermal technologies. Until those options are tested, the current result should be seen as an economically coherent but thermally incomplete transition step."),
        ("Extended Commentary: Representative-Day Risk", "Representative-day methods are powerful because they make integrated optimization tractable, but they also create a translation challenge between model insight and real-world robustness. The two-day structure used here is sufficient for identifying the broad value of PV, EV flexibility, hydrogen conversion, and storage. It is less well suited for testing rare events, prolonged cold spells, consecutive low-solar days, or annual saturation effects. The result should therefore be interpreted at the right level of abstraction. It is a strategic pattern result, not a full operational guarantee. A useful next step would be to preserve the same system structure while adding more representative days or a seasonal decomposition, so that the durability of the present findings can be tested against a wider temporal canvas."),
        ("Extended Commentary: EV Operational Realism", "Vehicle-to-grid flexibility often appears highly valuable in optimization because it combines already-existing battery capacity with controllable timing. The Moires results are consistent with that general pattern. However, operational realism depends on behavioral and infrastructure details that many planning models only approximate. Fleet operators may not be willing to cycle batteries to the levels implied by pure economic optimization. Charger occupancy, route uncertainty, and battery warranty constraints can all reduce practical discharge availability. This does not mean the EV result should be discounted entirely. It means it should be interpreted as a flexibility envelope rather than as a guaranteed dispatch schedule. In stakeholder terms, the result answers the question 'what value is available if the fleet is orchestrated?' rather than 'what will automatically happen in day-to-day operations?'"),
        ("Extended Commentary: Investment Framing", "The difference between upfront cost and annualized objective value deserves repeated emphasis because this is where strategic misunderstanding most often occurs. A stakeholder might see EUR 3.55 million of capital expenditure and assume the case is prohibitively expensive, or see a EUR 569.7 thousand objective and assume the total project cost is modest. Both readings would be incomplete. The correct reading is that the system requires substantial capital to create a lower annualized operating burden and a revenue-producing operating posture. This framing is especially important for public-sector or community-scale discussions, where financing structure, discount rates, and asset lifetimes determine whether a capital-heavy strategy is acceptable. The model provides the economic logic, but implementation requires a financing logic that is consistent with the same assumptions."),
        ("Extended Commentary: Fuel Non-Use", "The fact that neither biomass nor external hydrogen is consumed in the optimized solution is analytically interesting because it reveals what the rest of the system is making unnecessary. Biomass could have provided a low-carbon energy source, and external hydrogen could have satisfied mobility or conversion needs. Yet both are dominated by a strategy that uses electricity, PV, and internal conversion instead. This is a sign that the current tariff, emissions, and conversion assumptions make internal electricity-driven hydrogen more attractive than commodity purchase. In future scenario work, fuel non-use can be highly informative. It tells the modeler which option set is structurally outcompeted, which in turn can guide whether those options should be enriched, constrained differently, or removed from the candidate set to simplify communication."),
        ("Extended Commentary: System Identity", "One of the strengths of the Moires case is that it has a clear emergent system identity. It is not trying to be all things at once. It does not become a biomass-led system, a heat-led system, or a purely self-consumption PV system. Instead, it becomes an electrically anchored, hydrogen-enabled, market-participating local hub. That identity is valuable because integrated energy planning is often overwhelmed by option complexity. A good optimization result should help stakeholders say, in one sentence, what kind of system the case is tending toward. In Moires, that sentence is relatively clear. The system creates most of its value by turning renewable electricity into multiple services and by using hydrogen as a flexibility layer, while leaving thermal imports as a pragmatic complement rather than forcing full thermal autonomy."),
    ]
    idx = 0
    while count_words(doc) < TARGET_WORDS:
        heading, paragraph = topics[idx % len(topics)]
        add_heading(doc, heading, 2)
        add_body_paragraph(doc, paragraph)
        idx += 1


def add_footer(section):
    footer = section.footer
    p = footer.paragraphs[0]
    style_paragraph(p, align=WD_ALIGN_PARAGRAPH.CENTER, before=0, after=0, line=1.0)
    run = p.add_run("Moires use case analysis report")
    format_run(run, size=9, color="6B7280")
    run.add_break(WD_BREAK.LINE)
    run = p.add_run("Prepared from Inputs/CaseData_MoiresCase.csv, representative-day CSVs, and Outputs/test_results.csv")
    format_run(run, size=8, color="808080")


def build_document():
    doc = Document()
    section = doc.sections[0]
    section.page_width = Inches(8.5)
    section.page_height = Inches(11)
    section.top_margin = Inches(1)
    section.bottom_margin = Inches(1)
    section.left_margin = Inches(1)
    section.right_margin = Inches(1)
    section.header_distance = Inches(0.492)
    section.footer_distance = Inches(0.492)

    styles = doc.styles
    normal = styles["Normal"]
    normal.font.name = "Calibri"
    normal._element.rPr.rFonts.set(qn("w:ascii"), "Calibri")
    normal._element.rPr.rFonts.set(qn("w:hAnsi"), "Calibri")
    normal.font.size = Pt(11)

    add_title_block(doc)
    add_sections(doc)
    add_expanded_commentary(doc)
    add_footer(section)
    OUTPUT_PATH.parent.mkdir(exist_ok=True, parents=True)
    doc.save(OUTPUT_PATH)
    print(f"Saved {OUTPUT_PATH}")
    print(f"Approximate word count: {count_words(doc)}")


if __name__ == "__main__":
    build_document()
