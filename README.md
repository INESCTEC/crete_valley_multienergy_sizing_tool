# REVPlanner Computation Modules

![Python](https://img.shields.io/badge/Python-3.x-blue)
![Pyomo](https://img.shields.io/badge/Modeling-Pyomo-orange)
![Solver](https://img.shields.io/badge/Solver-HiGHS-green)
![Inputs](https://img.shields.io/badge/Input-CSV-lightgrey)
![Open%20Source](https://img.shields.io/badge/Open%20Source-Yes-brightgreen)

The **REVPlanner Computation Modules** analyse a multi-energy system and its energy demands, evaluate possible assets to install, and optimise both the **selection of assets** and their **installed capacities**.

The program reads a case study from CSV files, builds a **Pyomo** optimisation model, solves it with **HiGHS**, and exports the main results to a CSV file.

## Features

- Multi-energy system optimisation with asset sizing and operation
- Support for **generators**, **converters**, **storage systems**, **fuels**, and **energy network imports/exports**
- Demand modelling for:
  - Non-controllable loads
  - Shiftable loads
  - Controllable thermal loads
  - EV fleets
- Multiple optimisation goals:
  - Cost minimisation
  - CO2 emissions minimisation
  - Renewable integration maximisation
- Optional user constraints for investment, maintenance, CO2, and renewable integration limits
- CSV-based workflow for building and testing case studies
- Automatic export of detailed results by representative day and period


##  Project status
This project is currently in development. Core functionalities are working, but improvements are ongoing.



## Repository structure

The project structure looks like this:

```text
REVPlanner/
├── main.py
├── read_inputs.py
├── model_functions.py
├── MES_Conf.py
├── Demand_response.py
├── EVs_module.py
├── Storage.py
├── SizingObj.py
├── requirements.txt
├── Inputs/
├── example/
│   └── Inputs/
│   └── Outputs/
├── Outputs/
└── Docs/
```

### Folder purpose

- **Inputs/**: template input files for creating a new case study
- **example/**: example case-study files
- **Docs/**: detailed input instructions and documentation of the implemented modules and mathematical formulation
- **Outputs/**: optimisation results exported by the program

## Quick start

### 1. Create and activate a virtual environment

**Windows (PowerShell)**

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Windows (Command Prompt)**

```cmd
python -m venv .venv
.venv\Scripts\activate.bat
python -m pip install --upgrade pip
pip install -r requirements.txt
```

**Linux / macOS**

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install --upgrade pip
pip install -r requirements.txt
```

### 2. Prepare the input files

To create a new case study:

1. Copy or adapt the template files in **Inputs/**
2. Fill in **`CaseData.csv`**
3. Create one representative-day file per day: **`RepDay1.csv`**, **`RepDay2.csv`**, ..., **`RepDayN.csv`**
4. Use the example files in **example/** as reference
5. Check **Docs/** for detailed instructions on the required input format

### 3. Run the model

```bash
python main.py
```

In the current `main.py`, the default execution uses:

- `inputs_folder = 'Inputs'`
- `outputs_folder = 'Outputs'`
- `CS_name = 'test'`

To run a case study from another folder, modify the input and output directory paths in \ `main.py`.

## Input files

The computation modules expect:

- One **`CaseData.csv`** file
- One representative-day file per day, named **`RepDay1.csv`**, **`RepDay2.csv`**, ..., **`RepDayN.csv`**

### `CaseData.csv`

This file defines the overall case study configuration. The current input reader expects the following sections:

- `Study parameters`
- `Objective`
- `User constraints`
- `System connections`
- `Fuels`
- `CO2 costs`
- `CO2 emissions per network`
- `Load Data`
- `EV fleets`
- `Generation`
- `Energy Converter`
- `Storage`




### `RepDayX.csv`

Each representative-day file contains day-specific profiles and parameters. The model expects the following sections:

- `Generation`
- `Network CO2 emissions (kg/MWh)`
- `Tariffs`
- `Non-Controllable loads`
- `Controllable loads (initial profile)`
- `Shiftable loads`
- `Thermal Load parameters`
- `EVs availability (% of EVs connected)`
- `EVs use (%)`


## Objectives supported

The optimisation currently supports the following objective choices in `CaseData.csv`:

- `Min_NPV`- Minimisation of net present value
- `Min_Co2_em`- Minimisation of CO₂ emissions
- `Max_renw_int` - Maximisation of renewable energy integration

Optional user-defined constraints can also be included, such as:

- Maximum investment cost
- Maximum maintenance cost
- Maximum CO2 emissions
- Maximum CO2 cost
- Minimum renewable integration

## Outputs

When the solver finds a solution, the program writes a CSV results file named:

```text
<CS_name>_results.csv
```

If the `Outputs` folder exists, the file is written there. Otherwise, it is saved in the current working directory.

### Output content

The exported results file includes the following sections:

1. **Solver summary**
   - Solver convergence message
   - Objective value

2. **SYSTEM COSTS**
   - Investment cost (€)
   - Annualized investment cost (€)
   - Maintenance cost (€)
   - Energy cost (€)
   - Energy remuneration (€)
   - CO2 emissions (kg)
   - CO2 cost (€)
   - Renewable integration (%)

3. **NETWORK RESULTS**
   - Energy imports by network (MWh)
   - Energy exports by network (MWh)
   - Energy costs by network (€)
   - Energy remuneration by network (€)

4. **Assets in initial system**
   - Type: generators, converters, and storage systems
   - ID
   - Technology
   - Installed capacity
   - Maintenance cost

5. **Assets to be Installed**
   - Type: generators, converters, and storage systems
   - ÍD
   - Technology
   - Installed capacity
   - Investment cost
   - Annualized investment cost
   - Maintenance cost

6. **FUELS**
   - ID
   - Fuel type
   - Annual energy use (MWh)
   - Fuel cost (€)

7. **EV CHARGING (kW)**
   - ID
   - Day
   - EV charging profiles


8. **EV DISCHARGING (kW)**
   - ID
   - Day
   - EV discharging profiles V2G fleets

9. **EV SoC (%)**
   - ID
   - Day
   - State-of-charge profiles by representative day and period

10. **SHIFTABLE LOADS PROFILES (MW)**
    - ID
    - Day
    - Initial demand profile
    - Shifted demand profile selected by the model

11. **THERMAL LOADS TEMPERATURES (ºC)**
    - ID
    - Day
    - Outdoor temperature profile
    - Indoor temperature profile

12. **THERMAL LOADS PROFILES (MW) - HEAT**
    - ID
    - Day
    - Heating demand used to keep thermal comfort

13. **THERMAL LOADS PROFILES (MW) - COOL**
    - ID
    - Day
    - Cooling demand used to keep thermal comfort

## Detailed post-processing

The repository also includes a detailed post-processing utility:

```bash
python analyze_results_detailed.py --results Outputs/test_results.csv --case Inputs
```

This script:

- parses the exported results CSV into structured tables
- computes annual weighted summaries from the representative days
- reconstructs hourly generation profiles from the case definition and installed capacities
- exports summary CSV files for annual, daily, and hourly analysis
- generates bar, line, and heat map charts when `matplotlib` is installed

Default outputs are written to:

```text
Outputs/detailed_analysis/
```

If `matplotlib` is not available, the script still writes the parsed tables and analysis CSVs, but skips the PNG charts.

## Dependencies

The current `requirements.txt` includes:

- `highspy==1.11.0`
- `numpy==1.26.4`
- `pandas==2.2.2`
- `ply==3.11`
- `pyomo==6.9.2`
- `python-dateutil==2.9.0.post0`
- `pytz==2024.1`
- `six==1.16.0`
- `tabulate==0.9.0`
- `tzdata==2024.1`

## Notes

- The optimisation model is built with **Pyomo**
- The solver used in the current implementation is **HiGHS**
- If no feasible or optimal solution is found, the program prints a message asking the user to verify constraints, network connections, and carrier consistency

## Documentation

Additional documentation is included in the **Docs/** folder:

- Detailed instructions for filling the input files
- A document describing the implemented models and mathematical formulation


##  Credits and acknowledgements
Bruna Tavares @ INESC TEC - Lead Developer

##  Contacts
For support or inquiries, contact António Coelho – antonio.m.coelho@inesctec.pt
