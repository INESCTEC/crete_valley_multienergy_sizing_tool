import json
from pathlib import Path
from textwrap import dedent


def md_cell(source):
    return {
        "cell_type": "markdown",
        "metadata": {},
        "source": dedent(source).strip("\n").splitlines(keepends=True),
    }


def code_cell(source):
    return {
        "cell_type": "code",
        "execution_count": None,
        "metadata": {},
        "outputs": [],
        "source": dedent(source).strip("\n").splitlines(keepends=True),
    }


PROJECT_ROOT = Path(__file__).resolve().parent.parent
NOTEBOOK_PATH = Path(__file__).resolve().parent / "Results_hourly_analysis.ipynb"


cells = [
    md_cell(
        """
        # Hourly Results Analysis

        This notebook analyzes the hourly case inputs and optimization outputs for the multi-energy sizing tool.

        Important:
        - It expects a JSON case definition.
        - It expects a results CSV exported after the new hourly sections were added on August 4, 2026.
        - If some plots are missing, rerun the optimization first so the updated `results.csv` includes the extra hourly tables.
        """
    ),
    code_cell(
        """
        from pathlib import Path
        import json
        import warnings

        import matplotlib.pyplot as plt
        import pandas as pd

        from analyze_results_detailed import (
            build_installed_capacity_map,
            load_case_definition,
            normalize_timeseries_table,
            parse_results_csv,
        )

        plt.style.use("seaborn-v0_8-whitegrid")
        pd.set_option("display.max_columns", 100)

        PROJECT_ROOT = Path.cwd().parent
        RESULTS_PATH = PROJECT_ROOT / "Outputs" / "test_results.csv"
        CASE_PATH = PROJECT_ROOT / "Inputs" / "input_computation_modules.json"
        GRAPH_DIR = Path.cwd() / "Analysis graphs"
        GRAPH_DIR.mkdir(parents=True, exist_ok=True)

        print(f"Results file: {RESULTS_PATH.resolve()}")
        print(f"Case file: {CASE_PATH.resolve()}")
        print(f"Graphs folder: {GRAPH_DIR.resolve()}")
        """
    ),
    code_cell(
        """
        def resolve_case_json_path(path_like: Path) -> Path:
            if path_like.is_file():
                return path_like
            candidates = [
                path_like / "input_computation_modules.json",
                path_like / "Inputs" / "input_computation_modules.json",
            ]
            for candidate in candidates:
                if candidate.exists():
                    return candidate
            raise FileNotFoundError(f"Could not find a JSON case file under {path_like}")


        def load_raw_case(path_like: Path):
            json_path = resolve_case_json_path(path_like)
            with open(json_path, "r", encoding="utf-8") as f:
                return json.load(f), json_path


        def to_long_results(parsed, section_name, id_cols, value_col):
            section = parsed.get(section_name)
            if section is None or section.empty:
                return pd.DataFrame()
            df = normalize_timeseries_table(section, id_cols).copy()
            rename_map = {col: col.lower() for col in id_cols}
            df = df.rename(columns=rename_map)
            if "Day" in df.columns:
                df = df.rename(columns={"Day": "day"})
            if "day" not in df.columns and "Day".lower() in df.columns:
                pass
            df["day"] = df["day"].astype(int)
            df["period"] = df["period"].astype(int)
            df[value_col] = df["value"].astype(float)
            return df.drop(columns=["value"])


        def parse_thermal_type(type_str: str):
            parts = [x.strip().lower() for x in str(type_str).split("and")]
            heat_carrier = next((x for x in parts if x.startswith("heat")), None)
            cool_carrier = next((x for x in parts if x.startswith("cool")), None)
            return heat_carrier, cool_carrier


        def slugify(text):
            keep = []
            for ch in str(text).lower():
                if ch.isalnum():
                    keep.append(ch)
                elif ch in (" ", "-", "_"):
                    keep.append("_")
            return "".join(keep).strip("_")


        def finalize_plot(fig, filename):
            fig.tight_layout()
            fig.savefig(GRAPH_DIR / filename, dpi=180, bbox_inches="tight")
            plt.show()
            plt.close(fig)


        def plot_lines_by_day(df, series_col, value_col, title_prefix, ylabel, day_col="day", period_col="period", figsize=(12, 4.5), file_prefix=None):
            if df.empty:
                print(f"Skipping {title_prefix}: no data")
                return
            for day in sorted(df[day_col].unique()):
                subset = df[df[day_col] == day]
                pivot = subset.pivot_table(index=period_col, columns=series_col, values=value_col, aggfunc="sum").fillna(0.0)
                if pivot.empty:
                    continue
                fig, ax = plt.subplots(figsize=figsize)
                pivot.plot(ax=ax, marker="o")
                ax.set_title(f"{title_prefix} - Representative day {day + 1}")
                ax.set_xlabel("Period")
                ax.set_ylabel(ylabel)
                ax.legend(loc="best", ncol=2)
                prefix = file_prefix or title_prefix
                finalize_plot(fig, f"{slugify(prefix)}_day_{day + 1}.png")


        def plot_lines_by_day_and_carrier(df, series_col, carrier_col, value_col, title_prefix, ylabel, day_col="day", period_col="period", figsize=(12, 4.5), file_prefix=None):
            if df.empty:
                print(f"Skipping {title_prefix}: no data")
                return
            for carrier in sorted(df[carrier_col].dropna().unique()):
                carrier_df = df[df[carrier_col] == carrier]
                for day in sorted(carrier_df[day_col].unique()):
                    subset = carrier_df[carrier_df[day_col] == day]
                    pivot = subset.pivot_table(index=period_col, columns=series_col, values=value_col, aggfunc="sum").fillna(0.0)
                    if pivot.empty:
                        continue
                    fig, ax = plt.subplots(figsize=figsize)
                    pivot.plot(ax=ax, marker="o")
                    ax.set_title(f"{title_prefix} - {carrier} - Representative day {day + 1}")
                    ax.set_xlabel("Period")
                    ax.set_ylabel(ylabel)
                    ax.legend(loc="best", ncol=2)
                    prefix = file_prefix or title_prefix
                    finalize_plot(fig, f"{slugify(prefix)}_{slugify(carrier)}_day_{day + 1}.png")


        def plot_totals_by_day(df, value_cols, title_prefix, ylabel, day_col="day", period_col="period", figsize=(12, 4.5), file_prefix=None):
            if df.empty:
                print(f"Skipping {title_prefix}: no data")
                return
            for day in sorted(df[day_col].unique()):
                subset = df[df[day_col] == day].sort_values(period_col)
                fig, ax = plt.subplots(figsize=figsize)
                subset.plot(x=period_col, y=value_cols, ax=ax, marker="o")
                ax.set_title(f"{title_prefix} - Representative day {day + 1}")
                ax.set_xlabel("Period")
                ax.set_ylabel(ylabel)
                prefix = file_prefix or title_prefix
                finalize_plot(fig, f"{slugify(prefix)}_day_{day + 1}.png")


        def plot_controllable_profiles_together(initial_df, optimized_df, ylabel="MW", figsize=(12, 4.5)):
            if initial_df.empty and optimized_df.empty:
                print("Skipping controllable load comparison: no data")
                return
            initial_days = set(initial_df["day"].unique()) if not initial_df.empty else set()
            optimized_days = set(optimized_df["day"].unique()) if not optimized_df.empty else set()
            for day in sorted(initial_days.union(optimized_days)):
                fig, ax = plt.subplots(figsize=figsize)
                used = False
                if not initial_df.empty:
                    subset_init = initial_df[initial_df["day"] == day]
                    pivot_init = subset_init.pivot_table(index="period", columns="load", values="power_mw", aggfunc="sum").fillna(0.0)
                    for col in pivot_init.columns:
                        ax.plot(pivot_init.index, pivot_init[col], marker="o", linestyle="--", label=f"{col} - initial")
                        used = True
                if not optimized_df.empty:
                    subset_opt = optimized_df[optimized_df["day"] == day]
                    pivot_opt = subset_opt.pivot_table(index="period", columns="base_load", values="power_mw", aggfunc="sum").fillna(0.0)
                    for col in pivot_opt.columns:
                        ax.plot(pivot_opt.index, pivot_opt[col], marker="o", linestyle="-", label=f"{col} - optimized")
                        used = True
                if not used:
                    plt.close(fig)
                    continue
                ax.set_title(f"Controllable loads - initial vs optimized - Representative day {day + 1}")
                ax.set_xlabel("Period")
                ax.set_ylabel(ylabel)
                ax.legend(loc="best", ncol=2)
                finalize_plot(fig, f"controllable_loads_initial_vs_optimized_day_{day + 1}.png")


        def plot_storage_charge_discharge_together(charge_df, discharge_df, ylabel="MW", figsize=(12, 4.5)):
            if charge_df.empty and discharge_df.empty:
                print("Skipping storage charge/discharge comparison: no data")
                return
            charge_carriers = set(charge_df["carrier"].dropna().unique()) if not charge_df.empty else set()
            discharge_carriers = set(discharge_df["carrier"].dropna().unique()) if not discharge_df.empty else set()
            for carrier in sorted(charge_carriers.union(discharge_carriers)):
                charge_carrier = charge_df[charge_df["carrier"] == carrier] if not charge_df.empty else pd.DataFrame()
                discharge_carrier = discharge_df[discharge_df["carrier"] == carrier] if not discharge_df.empty else pd.DataFrame()
                charge_days = set(charge_carrier["day"].unique()) if not charge_carrier.empty else set()
                discharge_days = set(discharge_carrier["day"].unique()) if not discharge_carrier.empty else set()
                for day in sorted(charge_days.union(discharge_days)):
                    fig, ax = plt.subplots(figsize=figsize)
                    used = False
                    if not charge_carrier.empty:
                        subset_charge = charge_carrier[charge_carrier["day"] == day]
                        pivot_charge = subset_charge.pivot_table(index="period", columns="storage", values="power_mw", aggfunc="sum").fillna(0.0)
                        for col in pivot_charge.columns:
                            ax.plot(pivot_charge.index, pivot_charge[col], marker="o", linestyle="--", label=f"{col} - charging")
                            used = True
                    if not discharge_carrier.empty:
                        subset_discharge = discharge_carrier[discharge_carrier["day"] == day]
                        pivot_discharge = subset_discharge.pivot_table(index="period", columns="storage", values="power_mw", aggfunc="sum").fillna(0.0)
                        for col in pivot_discharge.columns:
                            ax.plot(pivot_discharge.index, pivot_discharge[col], marker="o", linestyle="-", label=f"{col} - discharging")
                            used = True
                    if not used:
                        plt.close(fig)
                        continue
                    ax.set_title(f"Storage charging and discharging - {carrier} - Representative day {day + 1}")
                    ax.set_xlabel("Period")
                    ax.set_ylabel(ylabel)
                    ax.legend(loc="best", ncol=2)
                    finalize_plot(fig, f"storage_charging_and_discharging_{slugify(carrier)}_day_{day + 1}.png")


        def build_case_profile_rows(raw_case, bucket_key, entity_key, value_col, carrier_from=None):
            rows = []
            for day_idx, rep_day in enumerate(raw_case.get("representative_days", [])):
                bucket = rep_day.get("profiles", {}).get(bucket_key, {})
                for entity_id, profile in bucket.items():
                    carrier = carrier_from(entity_id) if carrier_from else None
                    for period, value in enumerate(profile, start=1):
                        row = {
                            entity_key: entity_id,
                            "day": day_idx,
                            "period": period,
                            value_col: float(value),
                        }
                        if carrier is not None:
                            row["carrier"] = carrier
                        rows.append(row)
            return pd.DataFrame(rows)
        """
    ),
    code_cell(
        """
        raw_case, case_json_path = load_raw_case(CASE_PATH)
        case_data = load_case_definition(case_json_path)
        parsed_results = parse_results_csv(RESULTS_PATH)
        installed_capacities = build_installed_capacity_map(parsed_results)

        load_meta = raw_case.get("loads", {})
        generator_meta = raw_case.get("generation_assets", {})
        ev_meta = raw_case.get("ev_fleets", {})

        print(f"Loaded {len(raw_case.get('representative_days', []))} representative days")
        print(f"Parsed result sections: {sorted(k for k in parsed_results.keys() if isinstance(parsed_results.get(k), pd.DataFrame))}")
        """
    ),
    code_cell(
        """
        generation_rows = []
        for day_idx, rep_day in enumerate(raw_case.get("representative_days", [])):
            bucket = rep_day.get("profiles", {}).get("generation_percent_installed_power", {})
            for gen_id, profile in bucket.items():
                carrier = generator_meta.get(gen_id, {}).get("output_energy_carrier", "unknown")
                capacity = float(installed_capacities.get(gen_id, 0.0))
                for period, pct in enumerate(profile, start=1):
                    generation_rows.append(
                        {
                            "generator": gen_id,
                            "carrier": carrier,
                            "day": day_idx,
                            "period": period,
                            "power_mw": capacity * float(pct) / 100.0,
                        }
                    )
        generation_df = pd.DataFrame(generation_rows)

        co2_df = build_case_profile_rows(
            raw_case,
            "network_co2_emissions_kg_per_mwh",
            "network",
            "co2_kg_per_mwh",
        )
        tariffs_df = build_case_profile_rows(
            raw_case,
            "tariffs_eur_per_mwh",
            "tariff",
            "eur_per_mwh",
        )
        fixed_loads_df = build_case_profile_rows(
            raw_case,
            "non_controllable_loads_mw",
            "load",
            "power_mw",
            carrier_from=lambda load_id: load_meta.get(load_id, {}).get("type", "unknown"),
        )
        controllable_init_df = build_case_profile_rows(
            raw_case,
            "controllable_loads_initial_profile_mw",
            "load",
            "power_mw",
            carrier_from=lambda load_id: load_meta.get(load_id, {}).get("type", "unknown"),
        )

        thermal_out_rows = []
        for day_idx, rep_day in enumerate(raw_case.get("representative_days", [])):
            bucket = rep_day.get("profiles", {}).get("thermal_load_parameters", {})
            for load_id, params in bucket.items():
                for period, value in enumerate(params.get("outdoor_temperature_c", []), start=1):
                    thermal_out_rows.append(
                        {
                            "load": load_id,
                            "day": day_idx,
                            "period": period,
                            "temperature_c": float(value),
                        }
                    )
        thermal_out_df = pd.DataFrame(thermal_out_rows)

        ev_avail_df = build_case_profile_rows(
            raw_case,
            "ev_availability_percent_connected",
            "ev",
            "availability_pct",
        )
        ev_use_df = build_case_profile_rows(
            raw_case,
            "ev_use_percent",
            "ev",
            "use_pct",
        )

        shift_df = to_long_results(parsed_results, "SHIFTABLE LOADS PROFILES (MW)", ["Load", "Day"], "power_mw")
        if not shift_df.empty:
            shift_df["profile_kind"] = shift_df["load"].str.extract(r"^(INI|SHIFT)_", expand=False)
            shift_df["base_load"] = shift_df["load"].str.replace(r"^(INI|SHIFT)_", "", regex=True)

        thermal_temp_df = (
            to_long_results(parsed_results, "THERMAL LOADS TEMPERATURES (ÂºC)", ["Temperature", "Day"], "temperature_c")
            if "THERMAL LOADS TEMPERATURES (ÂºC)" in parsed_results
            else to_long_results(parsed_results, "THERMAL LOADS TEMPERATURES (Ã‚ÂºC)", ["Temperature", "Day"], "temperature_c")
        )
        if not thermal_temp_df.empty:
            thermal_temp_df["temp_kind"] = thermal_temp_df["temperature"].str.extract(r"^(Temp\\. Out|Temp\\. In)_", expand=False)
            thermal_temp_df["load"] = thermal_temp_df["temperature"].str.replace(r"^(Temp\\. Out|Temp\\. In)_", "", regex=True)

        thermal_heat_df = to_long_results(parsed_results, "THERMAL LOADS PROFILES (MW) - HEAT", ["Load", "Day"], "power_mw")
        thermal_cool_df = to_long_results(parsed_results, "THERMAL LOADS PROFILES (MW) - COOL", ["Load", "Day"], "power_mw")
        if not thermal_heat_df.empty:
            thermal_heat_df["carrier"] = thermal_heat_df["load"].map(lambda x: parse_thermal_type(load_meta.get(x, {}).get("type", ""))[0])
        if not thermal_cool_df.empty:
            thermal_cool_df["carrier"] = thermal_cool_df["load"].map(lambda x: parse_thermal_type(load_meta.get(x, {}).get("type", ""))[1])

        ev_charge_df = to_long_results(parsed_results, "EV CHARGING (kW)", ["EV", "Day"], "power_kw")
        ev_discharge_df = to_long_results(parsed_results, "EV DISCHARGING (kW)", ["EV", "Day"], "power_kw")
        if not ev_charge_df.empty:
            ev_charge_df["carrier"] = ev_charge_df["ev"].map(lambda x: ev_meta.get(x, {}).get("network_name", "electric"))
            ev_charge_df["power_mw"] = ev_charge_df["power_kw"] / 1000.0
        if not ev_discharge_df.empty:
            ev_discharge_df["carrier"] = ev_discharge_df["ev"].map(lambda x: ev_meta.get(x, {}).get("network_name", "electric"))
            ev_discharge_df["power_mw"] = ev_discharge_df["power_kw"] / 1000.0

        network_import_df = to_long_results(parsed_results, "NETWORK IMPORTS HOURLY (MW)", ["Network", "Day"], "power_mw")
        network_export_df = to_long_results(parsed_results, "NETWORK EXPORTS HOURLY (MW)", ["Network", "Day"], "power_mw")
        converter_input_df = to_long_results(parsed_results, "CONVERTER INPUTS HOURLY (MW)", ["Converter", "Carrier", "Day"], "power_mw")
        converter_output_df = to_long_results(parsed_results, "CONVERTER OUTPUTS HOURLY (MW)", ["Converter", "Carrier", "Day"], "power_mw")
        converter_total_output_df = to_long_results(parsed_results, "CONVERTER TOTAL OUTPUTS HOURLY (MW)", ["Converter", "Carrier", "Day"], "power_mw")
        storage_charge_df = to_long_results(parsed_results, "STORAGE CHARGING HOURLY (MW)", ["Storage", "Carrier", "Day"], "power_mw")
        storage_discharge_df = to_long_results(parsed_results, "STORAGE DISCHARGING HOURLY (MW)", ["Storage", "Carrier", "Day"], "power_mw")
        fuel_use_df = to_long_results(parsed_results, "FUEL USE HOURLY (MW)", ["Fuel", "Carrier", "Day"], "power_mw")
        """
    ),
    code_cell(
        """
        plot_lines_by_day(generation_df, "generator", "power_mw", "Generation profiles", "MW")
        plot_lines_by_day(co2_df, "network", "co2_kg_per_mwh", "Network CO2 emissions", "kg/MWh")
        plot_lines_by_day(tariffs_df, "tariff", "eur_per_mwh", "Tariffs", "EUR/MWh")
        plot_lines_by_day(fixed_loads_df, "load", "power_mw", "Non-controllable load profiles", "MW")

        if not shift_df.empty:
            shift_final_df = shift_df[shift_df["profile_kind"] == "SHIFT"].copy()
        else:
            shift_final_df = pd.DataFrame()

        plot_controllable_profiles_together(controllable_init_df, shift_final_df, ylabel="MW")

        plot_lines_by_day(thermal_out_df, "load", "temperature_c", "Thermal loads - outdoor temperature", "°C")
        plot_lines_by_day(ev_avail_df, "ev", "availability_pct", "EV availability", "%")
        plot_lines_by_day(ev_use_df, "ev", "use_pct", "EV use", "%")
        """
    ),
    code_cell(
        """
        plot_lines_by_day(network_import_df, "network", "power_mw", "Network imports", "MW")
        plot_lines_by_day(network_export_df, "network", "power_mw", "Network exports", "MW")
        plot_lines_by_day(converter_total_output_df, "converter", "power_mw", "Converter hourly total outputs", "MW")
        plot_storage_charge_discharge_together(storage_charge_df, storage_discharge_df, ylabel="MW")

        if not ev_charge_df.empty or not ev_discharge_df.empty:
            ev_totals = []
            if not ev_charge_df.empty:
                ch = ev_charge_df.groupby(["day", "period"], as_index=False)["power_kw"].sum()
                ch["metric"] = "charging_kw"
                ev_totals.append(ch.rename(columns={"power_kw": "value"}))
            if not ev_discharge_df.empty:
                dch = ev_discharge_df.groupby(["day", "period"], as_index=False)["power_kw"].sum()
                dch["metric"] = "discharging_kw"
                ev_totals.append(dch.rename(columns={"power_kw": "value"}))
            ev_totals_df = pd.concat(ev_totals, ignore_index=True)
            plot_lines_by_day(ev_totals_df, "metric", "value", "EV hourly totals", "kW")

        if not thermal_temp_df.empty:
            thermal_indoor_df = thermal_temp_df[thermal_temp_df["temp_kind"] == "Temp. In"].copy()
            plot_lines_by_day(thermal_indoor_df, "load", "temperature_c", "Indoor building temperature", "°C")

        if not thermal_heat_df.empty:
            plot_lines_by_day(thermal_heat_df, "load", "power_mw", "Thermal load consumption - heat", "MW")
        if not thermal_cool_df.empty:
            plot_lines_by_day(thermal_cool_df, "load", "power_mw", "Thermal load consumption - cool", "MW")
        """
    ),
    code_cell(
        """
        def sum_by_carrier(df, carrier_col, value_col):
            if df.empty:
                return pd.DataFrame(columns=["carrier", "day", "period", value_col])
            return (
                df.groupby([carrier_col, "day", "period"], as_index=False)[value_col]
                .sum()
                .rename(columns={carrier_col: "carrier"})
            )


        fixed_cons = sum_by_carrier(fixed_loads_df, "carrier", "power_mw")
        shift_cons = pd.DataFrame(columns=["carrier", "day", "period", "power_mw"])
        if not shift_df.empty:
            shift_final_df = shift_df[shift_df["profile_kind"] == "SHIFT"].copy()
            shift_final_df["carrier"] = shift_final_df["base_load"].map(lambda x: load_meta.get(x, {}).get("type", "unknown"))
            shift_cons = sum_by_carrier(shift_final_df, "carrier", "power_mw")
        thermal_heat_cons = sum_by_carrier(thermal_heat_df, "carrier", "power_mw")
        thermal_cool_cons = sum_by_carrier(thermal_cool_df, "carrier", "power_mw")
        ev_charge_cons = sum_by_carrier(ev_charge_df, "carrier", "power_mw")
        converter_in_cons = sum_by_carrier(converter_input_df, "carrier", "power_mw")
        storage_charge_cons = sum_by_carrier(storage_charge_df, "carrier", "power_mw")
        network_export_cons = sum_by_carrier(network_export_df, "network", "power_mw")

        generation_inj = sum_by_carrier(generation_df, "carrier", "power_mw")
        fuel_inj = sum_by_carrier(fuel_use_df, "carrier", "power_mw")
        converter_out_inj = sum_by_carrier(converter_output_df, "carrier", "power_mw")
        storage_discharge_inj = sum_by_carrier(storage_discharge_df, "carrier", "power_mw")
        network_import_inj = sum_by_carrier(network_import_df, "network", "power_mw")
        ev_discharge_inj = sum_by_carrier(ev_discharge_df, "carrier", "power_mw")

        consumption_parts = [fixed_cons, shift_cons, thermal_heat_cons, thermal_cool_cons, ev_charge_cons, converter_in_cons, storage_charge_cons, network_export_cons]
        injection_parts = [generation_inj, fuel_inj, converter_out_inj, storage_discharge_inj, network_import_inj, ev_discharge_inj]

        total_consumption_df = pd.concat(consumption_parts, ignore_index=True)
        total_injection_df = pd.concat(injection_parts, ignore_index=True)

        total_consumption_df = total_consumption_df.groupby(["carrier", "day", "period"], as_index=False)["power_mw"].sum()
        total_injection_df = total_injection_df.groupby(["carrier", "day", "period"], as_index=False)["power_mw"].sum()

        balance_df = total_consumption_df.merge(
            total_injection_df,
            how="outer",
            on=["carrier", "day", "period"],
            suffixes=("_consumption", "_injection"),
        ).fillna(0.0)

        for carrier in sorted(balance_df["carrier"].dropna().unique()):
            carrier_df = balance_df[balance_df["carrier"] == carrier].copy()
            plot_totals_by_day(
                carrier_df,
                ["power_mw_consumption", "power_mw_injection"],
                f"Total hourly consumption and injection - {carrier}",
                "MW",
            )
        """
    ),
    md_cell(
        """
        ## Annual Totals Tables

        The tables below are organized to copy easily into Excel.
        """
    ),
    code_cell(
        """
        from IPython.display import display

        periods_per_day = int(raw_case["case"]["periods_per_day"])
        dt_hours = 24 / periods_per_day
        day_weights = {idx: float(weight) for idx, weight in enumerate(case_data["weights"])}


        def annualize_energy(df, group_cols, power_col, output_name="annual_energy_mwh"):
            if df.empty:
                return pd.DataFrame(columns=list(group_cols) + [output_name])
            work = df.copy()
            work["annual_weight"] = work["day"].map(day_weights) * 365 * dt_hours
            work[output_name] = work[power_col] * work["annual_weight"]
            table = (
                work.groupby(group_cols, as_index=False)[output_name]
                .sum()
                .sort_values(group_cols)
                .reset_index(drop=True)
            )
            table[output_name] = table[output_name].round(3)
            return table


        def show_table(title, df):
            print(title)
            if df.empty:
                print("No data")
            else:
                display(df)
            print()


        annual_generation = annualize_energy(generation_df, ["generator", "carrier"], "power_mw")
        annual_fixed_loads = annualize_energy(fixed_loads_df, ["load", "carrier"], "power_mw")
        annual_controllable_initial = annualize_energy(controllable_init_df, ["load", "carrier"], "power_mw")
        annual_controllable_optimized = annualize_energy(shift_final_df, ["base_load"], "power_mw")
        if not annual_controllable_optimized.empty:
            annual_controllable_optimized["carrier"] = annual_controllable_optimized["base_load"].map(lambda x: load_meta.get(x, {}).get("type", "unknown"))
            annual_controllable_optimized = annual_controllable_optimized[["base_load", "carrier", "annual_energy_mwh"]]
            annual_controllable_optimized = annual_controllable_optimized.rename(columns={"base_load": "load"})

        annual_thermal_heat = annualize_energy(thermal_heat_df, ["load", "carrier"], "power_mw")
        annual_thermal_cool = annualize_energy(thermal_cool_df, ["load", "carrier"], "power_mw")

        annual_network_import = annualize_energy(network_import_df.rename(columns={"network": "carrier"}), ["carrier"], "power_mw")
        annual_network_export = annualize_energy(network_export_df.rename(columns={"network": "carrier"}), ["carrier"], "power_mw")
        annual_converter_input = annualize_energy(converter_input_df, ["converter", "carrier"], "power_mw")
        annual_converter_output = annualize_energy(converter_output_df, ["converter", "carrier"], "power_mw")
        annual_converter_total_output = annualize_energy(converter_total_output_df, ["converter"], "power_mw")
        annual_storage_charge = annualize_energy(storage_charge_df, ["storage", "carrier"], "power_mw")
        annual_storage_discharge = annualize_energy(storage_discharge_df, ["storage", "carrier"], "power_mw")

        annual_ev_charge = annualize_energy(ev_charge_df, ["ev", "carrier"], "power_mw")
        annual_ev_discharge = annualize_energy(ev_discharge_df, ["ev", "carrier"], "power_mw")
        annual_fuel_use = annualize_energy(fuel_use_df, ["fuel", "carrier"], "power_mw")

        annual_balance = annualize_energy(balance_df, ["carrier"], "power_mw_consumption", "annual_consumption_mwh")
        annual_balance = annual_balance.merge(
            annualize_energy(balance_df, ["carrier"], "power_mw_injection", "annual_injection_mwh"),
            how="outer",
            on=["carrier"],
        ).fillna(0.0)
        annual_balance["annual_consumption_mwh"] = annual_balance["annual_consumption_mwh"].round(3)
        annual_balance["annual_injection_mwh"] = annual_balance["annual_injection_mwh"].round(3)

        show_table("Annual generation by generator", annual_generation)
        show_table("Annual fixed-load consumption", annual_fixed_loads)
        show_table("Annual controllable-load initial profiles", annual_controllable_initial)
        show_table("Annual controllable-load optimized profiles", annual_controllable_optimized)
        show_table("Annual thermal heat consumption", annual_thermal_heat)
        show_table("Annual thermal cool consumption", annual_thermal_cool)
        show_table("Annual network imports", annual_network_import)
        show_table("Annual network exports", annual_network_export)
        show_table("Annual converter inputs", annual_converter_input)
        show_table("Annual converter outputs", annual_converter_output)
        show_table("Annual converter total outputs", annual_converter_total_output)
        show_table("Annual storage charging", annual_storage_charge)
        show_table("Annual storage discharging", annual_storage_discharge)
        show_table("Annual EV charging", annual_ev_charge)
        show_table("Annual EV discharging", annual_ev_discharge)
        show_table("Annual fuel use", annual_fuel_use)
        show_table("Annual total consumption and injection by carrier", annual_balance)
        """
    ),
    md_cell(
        """
        ## Notes

        Assumption used for the balance plots:
        - Consumption side = end-use loads + EV charging + converter inputs + storage charging + network exports.
        - Injection side = generation + fuel use + converter outputs + storage discharging + network imports + EV discharging.

        This mirrors the main carrier balance in the optimization model.
        """
    ),
]


notebook = {
    "cells": cells,
    "metadata": {
        "kernelspec": {
            "display_name": "Python 3",
            "language": "python",
            "name": "python3",
        },
        "language_info": {
            "name": "python",
            "version": "3.11",
        },
    },
    "nbformat": 4,
    "nbformat_minor": 5,
}


NOTEBOOK_PATH.write_text(json.dumps(notebook, indent=2), encoding="utf-8")
print(f"Wrote notebook to {NOTEBOOK_PATH}")
