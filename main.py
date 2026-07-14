from read_inputs_from_json import *
from model_functions import *




if __name__ == '__main__':
    inputs_folder='Inputs'
    outputs_folder='Outputs'
    CS_name='test'
    ## Inputs
    loads, converters, generators, storage_devices, fuels, rep_days, system_connections, int_rate, co2_par, obj_func, EVs = (
        ReadCaseData(inputs_folder))
    ReadRepDays(inputs_folder, loads, generators, rep_days, system_connections, co2_par, EVs)

    print(f"Loaded {len(loads)} Loads")
    print(f"Loaded {len(converters)} Converters")
    print(f"Loaded {len(generators)} Generators")
    print(f"Loaded {len(EVs)} EVs fleets")
    print(f"Loaded {len(storage_devices)} Storage systems")
    print(f"Representative Days: {rep_days}")
    keys = list(system_connections.keys())
    if len(keys) > 1:
        keys_string = ', '.join(keys[:-1]) + ' and ' + keys[-1]
        print(f"System Connected to {keys_string} networks")
    elif len(keys) == 1:
        keys_string = keys[0]
        print(f"System Connected to {keys_string} network")
    else:
        print("System is not connected to any networks")

    ## Computation modules
    model = OptimiseMultiEnergySystem( outputs_folder, CS_name, loads,  converters, generators, storage_devices, fuels, rep_days, system_connections, int_rate, co2_par, obj_func, EVs)

