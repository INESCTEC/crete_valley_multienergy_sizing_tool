import argparse
import csv
import json
import math
from collections import defaultdict
from pathlib import Path

import pandas as pd

try:
    import matplotlib.pyplot as plt
    HAS_MATPLOTLIB = True
except ImportError:
    HAS_MATPLOTLIB = False


PROJECT_ROOT = Path(__file__).resolve().parent.parent


RESULT_SECTION_NAMES = {
    "SYSTEM COSTS",
    "NETWORK RESULTS",
    "Assets in initial system",
    "Assets to be Installed",
    "FUELS",
    "EV CHARGING (kW)",
    "EV DISCHARGING (kW)",
    "EV SoC (%)",
    "SHIFTABLE LOADS PROFILES (MW)",
    "THERMAL LOADS TEMPERATURES (ÂºC)",
    "THERMAL LOADS TEMPERATURES (ºC)",
    "THERMAL LOADS PROFILES (MW) - HEAT",
    "THERMAL LOADS PROFILES (MW) - COOL",
    "NETWORK IMPORTS HOURLY (MW)",
    "NETWORK EXPORTS HOURLY (MW)",
    "CONVERTER INPUTS HOURLY (MW)",
    "CONVERTER OUTPUTS HOURLY (MW)",
    "CONVERTER TOTAL OUTPUTS HOURLY (MW)",
    "STORAGE CHARGING HOURLY (MW)",
    "STORAGE DISCHARGING HOURLY (MW)",
    "FUEL USE HOURLY (MW)",
}


def clean_text(value):
    if value is None:
        return ""
    return str(value).replace("â‚¬", "EUR").replace("Âº", "º").strip()


def find_column(columns, target):
    if target in columns:
        return target
    normalized = {clean_text(col).replace("€", "EUR"): col for col in columns}
    if target in normalized:
        return normalized[target]
    target_simple = target.lower().replace("€", "eur")
    for col in columns:
        simple = clean_text(col).lower().replace("€", "eur")
        if simple == target_simple:
            return col
    for col in columns:
        simple = clean_text(col).lower().replace("€", "eur")
        if target_simple in simple:
            return col
    raise KeyError(target)


def parse_results_csv(results_path):
    with open(results_path, "r", encoding="utf-8") as f:
        rows = list(csv.reader(f))

    parsed = {"raw_sections": {}}
    i = 0
    while i < len(rows):
        row = [clean_text(x) for x in rows[i]]
        non_empty = [x for x in row if x]
        if not non_empty:
            i += 1
            continue

        first = non_empty[0]
        if first == "Solver converged to an optimal solution.":
            parsed["solver_status"] = first
            i += 1
            continue
        if first == "Objective Value":
            parsed["objective_value"] = float(non_empty[1])
            i += 1
            continue
        if first in RESULT_SECTION_NAMES:
            section_name = first
            i += 1
            table_rows = []
            while i < len(rows):
                current = [clean_text(x) for x in rows[i]]
                current_non_empty = [x for x in current if x]
                if not current_non_empty:
                    i += 1
                    break
                if current_non_empty[0] in RESULT_SECTION_NAMES:
                    break
                table_rows.append(current_non_empty)
                i += 1
            parsed["raw_sections"][section_name] = table_rows
            continue
        i += 1

    for section_name, table_rows in parsed["raw_sections"].items():
        if not table_rows:
            continue
        header = table_rows[0]
        data = table_rows[1:]
        parsed[section_name] = pd.DataFrame(data, columns=header)
    return parsed


def _find_case_json_in_dir(path):
    candidates = [
        path / "input_computation_modules.json",
        path / "Inputs" / "input_computation_modules.json",
        path / "input_computation_modules_MoiresCase.json",
        path / "Inputs" / "input_computation_modules_MoiresCase.json",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def _find_case_csv_in_dir(path):
    candidates = [
        path / "CaseData.csv",
        path / "Inputs" / "CaseData.csv",
        path / "CaseData_MoiresCase.csv",
        path / "Inputs" / "CaseData_MoiresCase.csv",
    ]
    for candidate in candidates:
        if candidate.exists():
            return candidate
    return None


def parse_csv_sections(file_path):
    with open(file_path, "r", encoding="utf-8") as f:
        lines = f.readlines()
    sections = {}
    known_sections = {
        "Study parameters",
        "Objective",
        "User constraints",
        "System connections",
        "Fuels",
        "CO2 costs",
        "CO2 emissions per network",
        "Load Data",
        "EV fleets",
        "Generation",
        "Energy Converter",
        "Storage",
        "Network CO2 emissions (kg/MWh)",
        "Tariffs",
        "Non-Controllable loads",
        "Controllable loads (initial profile)",
        "Shiftable loads",
        "Thermal Load parameters",
        "EVs availability (% of EVs connected)",
        "EVs use (%)",
    }
    i = 0
    while i < len(lines):
        line = lines[i].replace("\ufeff", "").strip().strip(";")
        if line in known_sections:
            header = lines[i + 1].strip() if i + 1 < len(lines) else ""
            data_lines = []
            j = i + 2
            while j < len(lines) and lines[j].strip().strip(";") != "":
                data_lines.append(lines[j].rstrip("\n"))
                j += 1
            if header and data_lines:
                section_csv = "\n".join([header] + data_lines)
                try:
                    df = pd.read_csv(pd.io.common.StringIO(section_csv), sep=";")
                    sections[line] = df
                except Exception:
                    pass
            i = j
        else:
            i += 1
    return sections


def load_case_definition(case_path):
    path = Path(case_path)
    if path.is_dir():
        json_candidate = _find_case_json_in_dir(path)
        if json_candidate:
            return load_case_definition(json_candidate)
        csv_candidate = _find_case_csv_in_dir(path)
        if csv_candidate:
            return load_case_definition(csv_candidate)
        raise FileNotFoundError(f"No supported case file found under '{path}'.")

    if path.suffix.lower() == ".json":
        with open(path, "r", encoding="utf-8") as f:
            data = json.load(f)
        return parse_case_json(path, data)
    if path.suffix.lower() == ".csv":
        return parse_case_csv(path)
    raise ValueError(f"Unsupported case format: {path.suffix}")


def parse_case_json(path, data):
    case = {
        "source_path": str(path),
        "periods_per_day": int(data["case"]["periods_per_day"]),
        "weights": [float(x) / 100 for x in data["case"]["representative_day_weights_percent"]],
        "loads": {},
        "generators": {},
        "representative_days": [],
    }
    for load_id, load_data in data.get("loads", {}).items():
        case["loads"][load_id] = {
            "type": load_data["type"],
            "control_type": load_data["control_type"],
        }
    for gen_id, gen_data in data.get("generation_assets", {}).items():
        case["generators"][gen_id] = {
            "technology": gen_data["technology"],
            "installed": bool(gen_data["installed"]),
            "max_installed_power_mw": float(gen_data["max_installed_power_mw"]),
        }
    for rep_day in data.get("representative_days", []):
        case["representative_days"].append(rep_day)
    return case


def parse_case_csv(case_csv_path):
    sections = parse_csv_sections(case_csv_path)
    study = sections["Study parameters"].iloc[0]
    periods_per_day = int(study["Periods per day"])
    weights = []
    for col in sections["Study parameters"].columns:
        if "Representativeness" in col:
            weights = [float(x) / 100 for x in sections["Study parameters"].iloc[0].dropna().tolist()[3:]]
            break

    case = {
        "source_path": str(case_csv_path),
        "periods_per_day": periods_per_day,
        "weights": weights,
        "loads": {},
        "generators": {},
        "representative_days": [],
    }
    load_df = sections.get("Load Data", pd.DataFrame())
    for _, row in load_df.iterrows():
        case["loads"][str(row["ID"])] = {
            "type": str(row["Type"]),
            "control_type": str(row["Controllable"]),
        }

    gen_df = sections.get("Generation", pd.DataFrame())
    for _, row in gen_df.iterrows():
        case["generators"][str(row["ID"])] = {
            "technology": str(row["Technology"]),
            "installed": bool(int(row["Installed ? ( 1 if already installed in the system)"])),
            "max_installed_power_mw": float(row["Max inst. Power (MW)"]),
        }

    parent = case_csv_path.parent
    stem = case_csv_path.stem
    suffix = ""
    if "_MoiresCase" in stem:
        suffix = "_MoiresCase"
    repday_files = sorted(parent.glob(f"RepDay*{suffix}.csv"))
    for idx, repday_file in enumerate(repday_files):
        rep_sections = parse_csv_sections(repday_file)
        day = {
            "id": repday_file.stem,
            "index": idx + 1,
            "representativeness_percent": case["weights"][idx] * 100,
            "profiles": {
                "generation_percent_installed_power": {},
                "non_controllable_loads_mw": {},
                "controllable_loads_initial_profile_mw": {},
                "shiftable_loads": {},
                "thermal_load_parameters": {},
                "ev_availability_percent_connected": {},
                "ev_use_percent": {},
                "tariffs_eur_per_mwh": {},
                "network_co2_emissions_kg_per_mwh": {},
            },
        }

        gen_df = rep_sections.get("Generation", pd.DataFrame())
        if not gen_df.empty:
            for _, row in gen_df.iterrows():
                day["profiles"]["generation_percent_installed_power"][str(row["ID"])] = [
                    float(row[col]) for col in gen_df.columns if col != "ID"
                ]
        fixed_df = rep_sections.get("Non-Controllable loads", pd.DataFrame())
        if not fixed_df.empty:
            for _, row in fixed_df.iterrows():
                day["profiles"]["non_controllable_loads_mw"][str(row["ID"])] = [
                    float(row[col]) for col in fixed_df.columns if col != "ID"
                ]
        ctrl_df = rep_sections.get("Controllable loads (initial profile)", pd.DataFrame())
        if not ctrl_df.empty:
            for _, row in ctrl_df.iterrows():
                day["profiles"]["controllable_loads_initial_profile_mw"][str(row["ID"])] = [
                    float(row[col]) for col in ctrl_df.columns if col != "ID"
                ]
        shift_df = rep_sections.get("Shiftable loads", pd.DataFrame())
        if not shift_df.empty:
            for _, row in shift_df.iterrows():
                day["profiles"]["shiftable_loads"][str(row["ID"])] = {
                    "max_advance_periods": float(row["Max. Advance (n periods)"]),
                    "max_delay_periods": float(row["Max. Delay (n periods)"]),
                }
        thermal_df = rep_sections.get("Thermal Load parameters", pd.DataFrame())
        if not thermal_df.empty:
            for _, row in thermal_df.iterrows():
                profile_cols = [col for col in thermal_df.columns if col not in {"ID", "T min ( ºC)", "T max ( ºC)"}]
                day["profiles"]["thermal_load_parameters"][str(row["ID"])] = {
                    "t_min_c": float(row["T min ( ºC)"]),
                    "t_max_c": float(row["T max ( ºC)"]),
                    "outdoor_temperature_c": [float(row[col]) for col in profile_cols],
                }
        tariffs_df = rep_sections.get("Tariffs", pd.DataFrame())
        if not tariffs_df.empty:
            for _, row in tariffs_df.iterrows():
                day["profiles"]["tariffs_eur_per_mwh"][str(row["ID"])] = [
                    float(row[col]) for col in tariffs_df.columns if col != "ID"
                ]
        co2_df = rep_sections.get("Network CO2 emissions (kg/MWh)", pd.DataFrame())
        if not co2_df.empty:
            for _, row in co2_df.iterrows():
                day["profiles"]["network_co2_emissions_kg_per_mwh"][str(row["Network name"])] = [
                    float(row[col]) for col in co2_df.columns if col != "Network name"
                ]
        ev_avail_df = rep_sections.get("EVs availability (% of EVs connected)", pd.DataFrame())
        if not ev_avail_df.empty:
            for _, row in ev_avail_df.iterrows():
                day["profiles"]["ev_availability_percent_connected"][str(row["ID"])] = [
                    float(row[col]) for col in ev_avail_df.columns if col != "ID"
                ]
        ev_use_df = rep_sections.get("EVs use (%)", pd.DataFrame())
        if not ev_use_df.empty:
            for _, row in ev_use_df.iterrows():
                day["profiles"]["ev_use_percent"][str(row["ID"])] = [
                    float(row[col]) for col in ev_use_df.columns if col != "ID"
                ]
        case["representative_days"].append(day)
    return case


def to_float(value):
    if value in ("", None):
        return math.nan
    return float(value)


def normalize_timeseries_table(df, id_cols):
    records = []
    for _, row in df.iterrows():
        base = {col: row[col] for col in id_cols}
        for col in df.columns:
            if col in id_cols:
                continue
            period = int(col.lower().replace("t", ""))
            records.append({**base, "period": period, "value": to_float(row[col])})
    return pd.DataFrame(records)


def build_installed_capacity_map(parsed_results):
    capacities = defaultdict(float)
    for section_name, col_name in (
        ("Assets in initial system", "Capacity (MW)"),
        ("Assets to be Installed", "Ins. Capacity (MW)"),
    ):
        df = parsed_results.get(section_name)
        if df is None or df.empty:
            continue
        for _, row in df.iterrows():
            capacities[row["ID"]] += to_float(row[col_name])
    return dict(capacities)


def compute_generation_profiles(case_data, installed_capacities):
    rows = []
    for rep_day in case_data["representative_days"]:
        day_index = int(rep_day["index"]) - 1
        weight = case_data["weights"][day_index]
        for gen_id, profile_pct in rep_day["profiles"]["generation_percent_installed_power"].items():
            capacity = installed_capacities.get(gen_id, 0.0)
            for period, pct in enumerate(profile_pct, start=1):
                power_mw = capacity * float(pct) / 100.0
                rows.append(
                    {
                        "generator": gen_id,
                        "day": int(rep_day["index"]),
                        "period": period,
                        "weight": weight,
                        "power_mw": power_mw,
                        "energy_mwh_weighted": power_mw * weight,
                    }
                )
    return pd.DataFrame(rows)


def compute_input_load_profiles(case_data):
    rows = []
    for rep_day in case_data["representative_days"]:
        day_index = int(rep_day["index"]) - 1
        weight = case_data["weights"][day_index]
        profiles = rep_day["profiles"]
        for bucket_name, bucket in (
            ("fixed", profiles.get("non_controllable_loads_mw", {})),
            ("initial_flexible", profiles.get("controllable_loads_initial_profile_mw", {})),
        ):
            for load_id, profile in bucket.items():
                load_type = case_data["loads"].get(load_id, {}).get("type", "unknown")
                for period, value in enumerate(profile, start=1):
                    power_mw = float(value)
                    rows.append(
                        {
                            "load": load_id,
                            "load_type": load_type,
                            "profile_kind": bucket_name,
                            "day": int(rep_day["index"]),
                            "period": period,
                            "weight": weight,
                            "power_mw": power_mw,
                            "energy_mwh_weighted": power_mw * weight,
                        }
                    )
    return pd.DataFrame(rows)


def compute_weighted_timeseries_energy(df, value_col, weights, scale=1.0):
    result = df.copy()
    result["weight"] = result["Day"].astype(int).map(lambda x: weights[int(x)])
    result["weighted_value"] = result[value_col] * result["weight"] * scale
    return result


def write_dataframe(df, out_path):
    out_path.parent.mkdir(parents=True, exist_ok=True)
    df.to_csv(out_path, index=False)


def save_bar_chart(series, title, ylabel, out_path, color="#4F81BD"):
    if not HAS_MATPLOTLIB:
        return
    fig, ax = plt.subplots(figsize=(10, 5))
    series.plot(kind="bar", ax=ax, color=color)
    ax.set_title(title)
    ax.set_ylabel(ylabel)
    ax.grid(axis="y", linestyle="--", alpha=0.35)
    plt.xticks(rotation=30, ha="right")
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def save_line_chart(df, x_col, y_cols, title, ylabel, out_path):
    if not HAS_MATPLOTLIB:
        return
    fig, ax = plt.subplots(figsize=(11, 5.5))
    for col in y_cols:
        ax.plot(df[x_col], df[col], label=col)
    ax.set_title(title)
    ax.set_xlabel(x_col.capitalize())
    ax.set_ylabel(ylabel)
    ax.grid(True, linestyle="--", alpha=0.35)
    ax.legend()
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def save_heatmap(matrix_df, title, out_path, cmap="viridis", cbar_label="Value"):
    if not HAS_MATPLOTLIB:
        return
    fig, ax = plt.subplots(figsize=(11, 4.5))
    im = ax.imshow(matrix_df.values, aspect="auto", cmap=cmap)
    ax.set_title(title)
    ax.set_xlabel("Hour")
    ax.set_ylabel(matrix_df.index.name or "Day")
    ax.set_xticks(range(len(matrix_df.columns)))
    ax.set_xticklabels(matrix_df.columns)
    ax.set_yticks(range(len(matrix_df.index)))
    ax.set_yticklabels(matrix_df.index)
    cbar = fig.colorbar(im, ax=ax)
    cbar.set_label(cbar_label)
    fig.tight_layout()
    fig.savefig(out_path, dpi=180)
    plt.close(fig)


def build_analysis(results_path, case_path, output_dir):
    output_dir.mkdir(parents=True, exist_ok=True)
    parsed_results = parse_results_csv(results_path)
    case_data = load_case_definition(case_path)
    installed_capacities = build_installed_capacity_map(parsed_results)

    system_costs = parsed_results["SYSTEM COSTS"].copy()
    for col in system_costs.columns:
        system_costs[col] = system_costs[col].astype(float)
    write_dataframe(system_costs, output_dir / "system_costs.csv")

    network = parsed_results["NETWORK RESULTS"].copy()
    network_long = network.melt(id_vars=["Network"], var_name="carrier", value_name="value")
    network_long["value"] = network_long["value"].astype(float)
    write_dataframe(network_long, output_dir / "network_results_long.csv")

    fuels = parsed_results.get("FUELS", pd.DataFrame()).copy()
    if not fuels.empty:
        fuel_energy_col = find_column(fuels.columns, "Energy (MWh)")
        fuel_cost_col = find_column(fuels.columns, "Cost (EUR)")
        fuels[fuel_energy_col] = fuels[fuel_energy_col].astype(float)
        fuels[fuel_cost_col] = fuels[fuel_cost_col].astype(float)
        write_dataframe(fuels, output_dir / "fuel_use.csv")

    gen_profiles = compute_generation_profiles(case_data, installed_capacities)
    write_dataframe(gen_profiles, output_dir / "hourly_generation_profiles.csv")
    annual_generation = (
        gen_profiles.groupby("generator", as_index=False)["energy_mwh_weighted"].sum().rename(columns={"energy_mwh_weighted": "annual_generation_mwh"})
    )
    write_dataframe(annual_generation, output_dir / "annual_generation_by_generator.csv")

    input_loads = compute_input_load_profiles(case_data)
    write_dataframe(input_loads, output_dir / "hourly_input_load_profiles.csv")
    annual_input_loads = (
        input_loads.groupby(["load", "load_type", "profile_kind"], as_index=False)["energy_mwh_weighted"]
        .sum()
        .rename(columns={"energy_mwh_weighted": "annual_energy_mwh"})
    )
    write_dataframe(annual_input_loads, output_dir / "annual_input_loads.csv")

    weights = {idx: weight for idx, weight in enumerate(case_data["weights"])}

    if "EV CHARGING (kW)" in parsed_results:
        ev_charging = normalize_timeseries_table(parsed_results["EV CHARGING (kW)"], ["EV", "Day"])
        ev_charging["value_kw"] = ev_charging["value"].astype(float)
        ev_charging["day"] = ev_charging["Day"].astype(int)
        ev_charging["annual_energy_mwh"] = ev_charging["value_kw"] / 1000.0 * ev_charging["day"].map(weights)
        write_dataframe(ev_charging, output_dir / "ev_charging_hourly.csv")
        ev_charge_annual = ev_charging.groupby("EV", as_index=False)["annual_energy_mwh"].sum()
        write_dataframe(ev_charge_annual, output_dir / "annual_ev_charging_mwh.csv")

    if "EV DISCHARGING (kW)" in parsed_results:
        ev_discharging = normalize_timeseries_table(parsed_results["EV DISCHARGING (kW)"], ["EV", "Day"])
        ev_discharging["value_kw"] = ev_discharging["value"].astype(float)
        ev_discharging["day"] = ev_discharging["Day"].astype(int)
        ev_discharging["annual_energy_mwh"] = ev_discharging["value_kw"] / 1000.0 * ev_discharging["day"].map(weights)
        write_dataframe(ev_discharging, output_dir / "ev_discharging_hourly.csv")
        ev_discharge_annual = ev_discharging.groupby("EV", as_index=False)["annual_energy_mwh"].sum()
        write_dataframe(ev_discharge_annual, output_dir / "annual_ev_discharging_mwh.csv")

    if "EV SoC (%)" in parsed_results:
        ev_soc = normalize_timeseries_table(parsed_results["EV SoC (%)"], ["EV", "Day"])
        ev_soc["soc_pct"] = ev_soc["value"].astype(float)
        write_dataframe(ev_soc, output_dir / "ev_soc_hourly.csv")

    if "SHIFTABLE LOADS PROFILES (MW)" in parsed_results:
        shift = normalize_timeseries_table(parsed_results["SHIFTABLE LOADS PROFILES (MW)"], ["Load", "Day"])
        shift["power_mw"] = shift["value"].astype(float)
        shift["day"] = shift["Day"].astype(int)
        shift["annual_energy_mwh"] = shift["power_mw"] * shift["day"].map(weights)
        write_dataframe(shift, output_dir / "shiftable_loads_hourly.csv")

    if "THERMAL LOADS TEMPERATURES (ºC)" in parsed_results or "THERMAL LOADS TEMPERATURES (ÂºC)" in parsed_results:
        key = "THERMAL LOADS TEMPERATURES (ºC)" if "THERMAL LOADS TEMPERATURES (ºC)" in parsed_results else "THERMAL LOADS TEMPERATURES (ÂºC)"
        thermal_temp = normalize_timeseries_table(parsed_results[key], ["Temperature", "Day"])
        thermal_temp["temperature_c"] = thermal_temp["value"].astype(float)
        write_dataframe(thermal_temp, output_dir / "thermal_temperatures_hourly.csv")

    for thermal_key, out_name in (
        ("THERMAL LOADS PROFILES (MW) - HEAT", "thermal_heat_hourly.csv"),
        ("THERMAL LOADS PROFILES (MW) - COOL", "thermal_cool_hourly.csv"),
    ):
        if thermal_key in parsed_results:
            thermal_df = normalize_timeseries_table(parsed_results[thermal_key], ["Load", "Day"])
            thermal_df["power_mw"] = thermal_df["value"].astype(float)
            thermal_df["day"] = thermal_df["Day"].astype(int)
            thermal_df["annual_energy_mwh"] = thermal_df["power_mw"] * thermal_df["day"].map(weights)
            write_dataframe(thermal_df, output_dir / out_name)

    summary_lines = []
    summary_lines.append(f"Results file: {results_path}")
    summary_lines.append(f"Case file: {case_data['source_path']}")
    summary_lines.append(f"Objective value: {parsed_results.get('objective_value', float('nan')):.4f}")
    summary_lines.append(f"Plots generated: {'yes' if HAS_MATPLOTLIB else 'no (matplotlib not installed)'}")
    summary_lines.append("")
    summary_lines.append("Generated summary files:")
    for path in sorted(output_dir.glob("*.csv")):
        summary_lines.append(f"- {path.name}")
    if HAS_MATPLOTLIB:
        summary_lines.append("")
        summary_lines.append("Generated charts:")
        for path in sorted(output_dir.glob("*.png")):
            summary_lines.append(f"- {path.name}")
    (output_dir / "analysis_summary.txt").write_text("\n".join(summary_lines), encoding="utf-8")

    save_bar_chart(
        system_costs.iloc[0],
        "System cost breakdown",
        "EUR or %/kg as reported",
        output_dir / "system_cost_breakdown.png",
    )

    imports = network_long[network_long["Network"] == "Energy import (MWh)"].set_index("carrier")["value"]
    exports = network_long[network_long["Network"] == "Energy Export (MWh)"].set_index("carrier")["value"]
    network_balance = pd.DataFrame({"import_mwh": imports, "export_mwh": exports}).fillna(0.0)
    write_dataframe(network_balance.reset_index(), output_dir / "network_energy_balance.csv")
    if HAS_MATPLOTLIB:
        fig, ax = plt.subplots(figsize=(10, 5))
        network_balance.plot(kind="bar", ax=ax)
        ax.set_title("Annual network energy imports and exports")
        ax.set_ylabel("MWh")
        ax.grid(axis="y", linestyle="--", alpha=0.35)
        fig.tight_layout()
        fig.savefig(output_dir / "network_energy_balance.png", dpi=180)
        plt.close(fig)

    if not annual_input_loads.empty:
        load_annual_plot = annual_input_loads.groupby("load")["annual_energy_mwh"].sum().sort_values(ascending=False)
        save_bar_chart(
            load_annual_plot,
            "Annual demand by load from input profiles",
            "Weighted MWh",
            output_dir / "annual_loads_by_load.png",
            color="#9BBB59",
        )

    if not annual_generation.empty:
        save_bar_chart(
            annual_generation.set_index("generator")["annual_generation_mwh"],
            "Annual generation by generator",
            "Weighted MWh",
            output_dir / "annual_generation_by_generator.png",
            color="#F79646",
        )

    if not input_loads.empty:
        hourly_by_day = (
            input_loads.groupby(["day", "period"], as_index=False)["power_mw"].sum()
            .pivot(index="period", columns="day", values="power_mw")
            .fillna(0.0)
            .reset_index()
        )
        renamed = hourly_by_day.rename(columns={col: f"day_{col}_total_load_mw" for col in hourly_by_day.columns if col != "period"})
        save_line_chart(
            renamed,
            "period",
            [col for col in renamed.columns if col != "period"],
            "Representative-day total load from input profiles",
            "MW",
            output_dir / "daily_total_load_lines.png",
        )

    if not gen_profiles.empty:
        hourly_gen = (
            gen_profiles.groupby(["day", "period"], as_index=False)["power_mw"].sum()
            .pivot(index="period", columns="day", values="power_mw")
            .fillna(0.0)
            .reset_index()
        )
        renamed = hourly_gen.rename(columns={col: f"day_{col}_generation_mw" for col in hourly_gen.columns if col != "period"})
        save_line_chart(
            renamed,
            "period",
            [col for col in renamed.columns if col != "period"],
            "Representative-day total generation",
            "MW",
            output_dir / "daily_generation_lines.png",
        )

    if "EV CHARGING (kW)" in parsed_results:
        ev_charging = pd.read_csv(output_dir / "ev_charging_hourly.csv")
        charging_heat = ev_charging.groupby(["day", "period"], as_index=False)["value_kw"].sum().pivot(index="day", columns="period", values="value_kw").fillna(0.0)
        charging_heat.index.name = "Representative day"
        save_heatmap(
            charging_heat,
            "EV charging heat map",
            output_dir / "ev_charging_heatmap.png",
            cmap="YlGnBu",
            cbar_label="kW",
        )

    if "EV DISCHARGING (kW)" in parsed_results:
        ev_discharging = pd.read_csv(output_dir / "ev_discharging_hourly.csv")
        discharge_heat = ev_discharging.groupby(["day", "period"], as_index=False)["value_kw"].sum().pivot(index="day", columns="period", values="value_kw").fillna(0.0)
        discharge_heat.index.name = "Representative day"
        save_heatmap(
            discharge_heat,
            "EV discharging heat map",
            output_dir / "ev_discharging_heatmap.png",
            cmap="OrRd",
            cbar_label="kW",
        )

    if "SHIFTABLE LOADS PROFILES (MW)" in parsed_results:
        shift = pd.read_csv(output_dir / "shiftable_loads_hourly.csv")
        for day in sorted(shift["day"].unique()):
            subset = shift[shift["day"] == day].pivot(index="period", columns="Load", values="power_mw").fillna(0.0).reset_index()
            columns = [col for col in subset.columns if col != "period"]
            if columns:
                save_line_chart(
                    subset,
                    "period",
                    columns,
                    f"Shiftable load comparison - day {day}",
                    "MW",
                    output_dir / f"shiftable_loads_day_{day}.png",
                )

    if (output_dir / "thermal_temperatures_hourly.csv").exists():
        thermal = pd.read_csv(output_dir / "thermal_temperatures_hourly.csv")
        for day in sorted(thermal["Day"].astype(int).unique()):
            subset = thermal[thermal["Day"].astype(int) == day].pivot(index="period", columns="Temperature", values="temperature_c").fillna(0.0).reset_index()
            cols = [col for col in subset.columns if col != "period"]
            if cols:
                save_line_chart(
                    subset,
                    "period",
                    cols,
                    f"Thermal temperatures - day {day}",
                    "°C",
                    output_dir / f"thermal_temperatures_day_{day}.png",
                )


def main():
    parser = argparse.ArgumentParser(
        description="Detailed post-processing for REVPlanner result CSVs with annual, daily, and hourly summaries."
    )
    parser.add_argument(
        "--results",
        default=str(PROJECT_ROOT / "Outputs" / "test_results.csv"),
        help="Path to the exported results CSV.",
    )
    parser.add_argument(
        "--case",
        default=str(PROJECT_ROOT / "Inputs"),
        help="Path to the case definition. Can be a JSON file, a CaseData CSV, or a folder containing one of them.",
    )
    parser.add_argument(
        "--output-dir",
        default=str(PROJECT_ROOT / "Outputs - Analysis" / "detailed_analysis"),
        help="Folder where summary CSVs and plots will be written.",
    )
    args = parser.parse_args()

    results_path = Path(args.results)
    case_path = Path(args.case)
    output_dir = Path(args.output_dir)
    build_analysis(results_path, case_path, output_dir)
    print(f"Detailed analysis written to: {output_dir}")
    if not HAS_MATPLOTLIB:
        print("matplotlib is not installed, so plot PNGs were skipped. Summary CSV files were still generated.")


if __name__ == "__main__":
    main()
