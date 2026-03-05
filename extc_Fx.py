# ==========================================================
#   PLAXIS 2D - Batch extract Mstage and Fx for each phase
# ==========================================================
import os
import csv
from pathlib import Path
from Code.plxscripting.easy import new_server

# ----------------------------------------------------------
# USER INPUT
# ----------------------------------------------------------
DIRECTORY = r"C:\Projects_csu\Plaxis_PSI_Lateral\Plaxis"      # folder containing *.p2dx
TARGET_OBJECT_NAME = "Plate_1"       # <- CHANGE if needed

PORT_INPUT  = 10000
PORT_OUTPUT = 10001
PASSWORD    = "LEw~w<UQ~7G~cWr8"


# --------------------------------------------------------------
# Connect to PLAXIS Input + Output Servers
# --------------------------------------------------------------
s_i, g_i = new_server(address="localhost", port=PORT_INPUT,  password=PASSWORD)


def connect_output_for_current_model():
    """
    In PLAXIS 2D 2024.3, Output runs on a dynamic port.
    g_i.view(phase) returns the localhost port for that Output instance.
    """
    phases = list(g_i.Phases[:])
    if not phases:
        print("  ⚠ No phases found in Input, cannot open Output.")
        return None, None

    # Use last phase just to trigger Output; once connected we can access all phases.
    last_phase = phases[-1]
    try:
        output_port = g_i.view(last_phase)  # returns port number
    except Exception as e:
        print(f"  ⚠ Failed to open Output view: {e}")
        return None, None

    try:
        s_o, g_o = new_server("localhost", output_port, password=PASSWORD)
        return s_o, g_o
    except Exception as e:
        print(f"  ⚠ Failed to connect to Output on port {output_port}: {e}")
        return None, None


import math

def compute_global_fx_from_plate(g_o, plate_o, phase_o):
    """
    Compute global horizontal force Fx on a PLAXIS 2D plate
    by transforming local plate forces (N, V) using angle theta.
    """

    try:
        # Local axial and shear forces
        N = g_o.getresults(plate_o, phase_o, "StructuralForces", "N")
        V = g_o.getresults(plate_o, phase_o, "StructuralForces", "V")
    except Exception as e:
        print("⚠ Failed reading N/V for plate:", plate_o.Name, e)
        return None

    try:
        # Angle of plate orientation (in radians)
        theta = g_o.getresults(plate_o, phase_o, "Geometry", "Angle")
    except:
        # Try alternate key
        try:
            theta = g_o.getresults(plate_o, phase_o, "Special", "theta")
        except Exception as e:
            print("⚠ Failed reading angle for plate:", plate_o.Name, e)
            return None

    # Compute global Fx per integration point
    Fx_list = []
    for n, v, ang in zip(N, V, theta):
        Fx_local = n * math.cos(ang) - v * math.sin(ang)
        Fx_list.append(Fx_local)

    # Sum total
    return sum(Fx_list)


def get_plate_fx(g_o, plate_o, phase_o):
    try:
        for plate_o in g_o.Plates:
            for phase_o in g_o.Phases:
                Fx_global = compute_global_fx_from_plate(g_o, plate_o, phase_o)
                
                print(f"{plate_o.Name}, {phase_o.Name}, Fx = {Fx_global}")
                return Fx_global
            
        # # g_o.activate(plate_o, phase_o)  # <-- activate object + phase first
        # fx = g_o.getresults(plate_o, phase_o, "Force", "x")
        # return sum(fx)
    except Exception as e:
        print(f"    ⚠ getresults failed for {plate_o.Name} in {phase_o.Name}: {e}")
        return None


# --------------------------------------------------------------
# Loop through directory and process each PLAXIS file
# --------------------------------------------------------------
directory = Path(DIRECTORY)
plaxis_files = list(directory.glob("*.p2dx"))

if not plaxis_files:
    print(f"⚠ No PLAXIS .p2dx files found in {DIRECTORY}")
    raise SystemExit

for model_path in plaxis_files:
    print("\n========================================")
    print(f"Processing model: {model_path.name}")
    print("========================================")

    # Open model in Input
    s_i.open(str(model_path))

    # Input phases (for Mstage)
    phases_i = list(g_i.Phases[:])
    if not phases_i:
        print("  ⚠ No phases found in this model (Input). Skipping.")
        continue

    # Connect to Output for this model
    s_o, g_o = connect_output_for_current_model()
    if g_o is None:
        print("  ⚠ Could not connect to Output. Skipping model.")
        continue

    # Output phases (for results)
    phases_o = list(g_o.Phases[:])
    if not phases_o:
        print("  ⚠ No phases found in this model (Output). Skipping.")
        continue

    if len(phases_i) != len(phases_o):
        print(f"  ⚠ Phase count mismatch: Input={len(phases_i)}, Output={len(phases_o)}")
    n_ph = min(len(phases_i), len(phases_o))

    # Plates in Output
    plates_o = list(g_o.Plates[:])
    if not plates_o:
        print("  ⚠ No Plate objects found in Output. Skipping.")
        continue

    print(f"  Found {len(plates_o)} plate(s) in Output: {[p.Name for p in plates_o]}")

    # Prepare CSV output
    out_csv = model_path.with_suffix(".csv")
    rows = [["Plate", "Phase", "Mstage", "Fx"]]

    # ----------------------------------------------------------
    # Extract results for each Plate and each Phase
    # ----------------------------------------------------------
    for plate_o in plates_o:
        for k in range(n_ph):
            phase_i = phases_i[k]
            phase_o = phases_o[k]

            phase_name = str(phase_i.Name)
            try:
                mstage = phase_i.Deform.SumMstage
            except Exception:
                mstage = None

            fx_value = get_plate_fx(g_o, plate_o, phase_o)
            rows.append([plate_o.Name, phase_name, mstage, fx_value])

    # ----------------------------------------------------------
    # Save CSV
    # ----------------------------------------------------------
    with open(out_csv, "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerows(rows)

    print(f"  ✔ Saved: {out_csv}")

print("\n🎉 Completed batch extraction for all PLAXIS models.")
