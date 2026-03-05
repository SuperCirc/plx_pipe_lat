# -*- coding: utf-8 -*-
"""
Created on Mon Nov 24 16:00:00 2025

@author: CSu

PLAXIS 2D pipe–berm interaction model driven via Python.
- Builds a simple 2D domain with two seabed layers.
- Creates a circular pipe with interface + plate.
- Generates a berm from coordinates defined in this script.
- Applies self-weight + point load + prescribed horizontal displacement.
- Extracts displacement and reaction force history at the pipe centre.
"""

import math
import os

import pandas as pd
from Code.plxscripting.easy import new_server
from Code.PlaxisSoilInputs import *
from Code.SHANSEP import *

# =============================================================================
# USER SETTINGS
# =============================================================================

# --- PLAXIS remote server connection ---
PASSWORD = "LEw~w<UQ~7G~cWr8"
LOCALHOST_PORT_INPUT = 10000
LOCALHOST_PORT_OUTPUT = 10001


# --- Geometry of soil domain (y is vertical, positive upwards) ---
SOIL_TOP_Y = 0.0          # Seabed surface elevation
SOIL_BOTTOM_Y = -10.0     # Bottom of model domain
LAYER_BOUNDARY_Y = -5.0   # Depth of interface between upper and lower seabed layers (edit as needed)

# --- Pipe geometry and loading ---
PIPE_OD = 0.4834          # Outer diameter [m]
PIPE_RADIUS = PIPE_OD / 2
PIPE_CENTRE_X = 0.0       # Pipe centre x-coordinate [m]
PIPE_CENTRE_Y = 0.0       # Pipe centre y-coordinate [m]
SUBMERGED_WEIGHT = 1.265  # Point load magnitude [kN] applied at pipe centre (downwards)

# --- Mesh refinement polygon below pipe (for smaller elements) ---
REFINED_MESH_DEPTH_OFFSET = 0.05  # Slightly below pipe invert

# --- Plate (pipe structural) properties ---
EA = 12_000_000.0   # Axial stiffness [kN]
EI = 1.0e6          # Bending stiffness [kNm²]
NU_PLATE = 0.15     # Poisson's ratio
W_PLATE = 0.0       # Self-weight of plate [kN/m]

# --- Soil material properties (edit to suit your case) ---

# Process Soil Inputs
Soil_Input = "Plaxis Soil Input.xlsx"
Input_Path = "Inputs" 
Soil_Input_Full = Path(Input_Path, Soil_Input)
Plaxis_Soil_df = Get_Plaxis_Soil(Soil_Input_Full)
# print(Plaxis_Soil_df)
#print(Plaxis_Soil_df.iloc[:,1])

# Upper layer
SOIL_UPPER_ARGS = (
    "MaterialName", "Soil upper",
    "SoilModel", 2,
    "DrainageType", 3,
    "gammaUnsat", 5.5, "gammaSat", 5.5,
    "Eref", 400.0,
    "nu", 0.495,
    "cref", 0.5,
    "cinc", 43.0,
)

# Lower layer
SOIL_LOWER_ARGS = (
    "MaterialName", "Soil lower",
    "SoilModel", 2,
    "DrainageType", 3,
    "gammaUnsat", 5.5, "gammaSat", 5.5,
    "Eref", 400.0,
    "nu", 0.495,
    "cref", 0.5,
    "cinc", 43.0,
)

# Berm soil properties
BERM_SOIL_ARGS = (
    "MaterialName", "Berm",
    "gammaUnsat", 5.5, "gammaSat", 5.5,
    "Eref", 400.0,
    "nu", 0.495,
    "cref", 0.2,
)


# --- Berm geometry (DEFINE YOUR COORDINATES HERE) ---
# Polygon defining berm footprint in (x, y). This should be a closed or close-to-closed polygon.
# Replace these placeholders with the actual berm coordinates from your template.
BERM_POLYGON_POINTS = [
    (-3.0, 0.0),
    (-1.0, 0.0),
    (-0.5, 0.5),
    (0.5, 0.5),
    (1.0, 0.0),
    (3.0, 0.0),
]

# A point somewhere inside the berm, used for a simple check if the berm fully covers the pipe
BERM_INNER_POINT_X = 0.0

# --- Output (model + results) ---
SAVE_MODEL = True
MODEL_SAVE_DIR = r"C:\Temp\PlaxisModels"  # Change as needed
MODEL_FILENAME = "Plaxis_pipe_berm_model.pd2dx"

SAVE_RESULTS_CSV = True
RESULTS_CSV_PATH = r"C:\Temp\Plaxis_pipe_berm_results.csv"  # Change as needed

# =============================================================================
# CONNECT TO PLAXIS INPUT AND OUTPUT SERVERS
# =============================================================================

s_i, g_i = new_server("localhost", LOCALHOST_PORT_INPUT, password=PASSWORD)
s_o, g_o = new_server("localhost", LOCALHOST_PORT_OUTPUT, password=PASSWORD)

response_i = s_i.new()
if response_i == "OK":
    print("✅ Connection to PLAXIS Input established.")
else:
    raise RuntimeError("Failed to create a new PLAXIS Input project.")

g_i.setproperties("ModelType", "Plane Strain", "ElementType", "15-Noded")



# =============================================================================
# BUILD GEOMETRY & MATERIALS
# =============================================================================

# --- Soil domain ---
g_i.SoilContour.initializerectangular(
    -3.0, SOIL_BOTTOM_Y, 3.0, SOIL_TOP_Y
)

# Create borehole and define layer stack using thicknesses
g_i.borehole(0.0)
g_i.Borehole_1.Head.set(-10.0)

layer1_thickness = abs(LAYER_BOUNDARY_Y - SOIL_TOP_Y)
layer2_thickness = abs(SOIL_BOTTOM_Y - LAYER_BOUNDARY_Y)

g_i.soillayer(layer1_thickness)
g_i.soillayer(layer2_thickness)

# --- Seabed materials: upper & lower ---
soil_upper = g_i.soilmat(*SOIL_UPPER_ARGS)
soil_lower = g_i.soilmat(*SOIL_LOWER_ARGS)

# Assign materials to layers (note: in your original script it was Soillayers)
g_i.Soillayers[0].Soil.Material.set(soil_upper)
g_i.Soillayers[1].Soil.Material.set(soil_lower)

# --- Berm material ---
berm_mat = g_i.soilmat(*BERM_SOIL_ARGS)
g_i.Polygon_1.Soil.Material.set(berm_mat)


# --- Pipe geometry (circle using a polycurve arc) ---
pipe_embedment = -(PIPE_RADIUS - PIPE_CENTRE_Y)  # invert below seabed if PIPE_CENTRE_Y < 0
g_i.polycurve(PIPE_CENTRE_X, pipe_embedment, "arc", 0, 0, PIPE_RADIUS)
g_i.Polycurve_1.Segments[0].ArcProperties.CentralAngle.set(360.0)

# Interface along pipe
g_i.neginterface(g_i.Polycurve_1)

# Additional point on top of pipe (used to split curve for meshing)
g_i.point(PIPE_CENTRE_X, 2 * PIPE_RADIUS + pipe_embedment)

# --- Berm geometry ---
# Polygon for berm body
g_i.polygon(*BERM_POLYGON_POINTS)
g_i.Polygon_1.Soil.Material.set(berm_mat)

# --- Refined mesh zone below pipe (same soil as upper layer but smaller elements) ---
refined_poly = g_i.polygon(
    (-2 * PIPE_RADIUS + PIPE_CENTRE_X, 0.0),
    (2 * PIPE_RADIUS + PIPE_CENTRE_X, 0.0),
    (2 * PIPE_RADIUS + PIPE_CENTRE_X, 2 * (pipe_embedment - REFINED_MESH_DEPTH_OFFSET)),
    (-2 * PIPE_RADIUS + PIPE_CENTRE_X, 2 * (pipe_embedment - REFINED_MESH_DEPTH_OFFSET)),
)
refined_poly.Soil.Material.set(soil_upper)

# =============================================================================
# PLATE (PIPE STRUCTURE) & LOADS
# =============================================================================

# --- Plate material ---
d_plate = math.sqrt(12.0 * EI / EA)
E_plate = EA / d_plate
G_plate = E_plate / (2.0 * (1.0 + NU_PLATE))

plate_parameters = (
    ("MaterialName", "Steel"),
    ("Colour", 16711680),
    ("IsIsotropic", True),
    ("EA", EA),
    ("EA2", EA),
    ("EI", EI),
    ("Gref", G_plate),
    ("d", d_plate),
    ("nu", NU_PLATE),
    ("w", W_PLATE),
)

steel_mat = g_i.platemat(*plate_parameters)

# Plate along the pipe curve
g_i.plate(g_i.Polycurve_1)

# Assign plate material
for plate in g_i.Plates:
    plate.Material = steel_mat

# --- Loads on the pipe ---
# Point load (submerged weight) at pipe centre (downwards in y)
g_i.pointload(PIPE_CENTRE_X, pipe_embedment, "Fy", -SUBMERGED_WEIGHT)

# Prescribed horizontal displacement at pipe centre
g_i.pointdispl(
    PIPE_CENTRE_X,
    pipe_embedment,
    "Displacement_x", "Prescribed",
    "ux", -0.1,
    "Displacement_y", "Free",
    "RotationFixity", True,
)

# Snap geometry
g_i.snap(g_i.Geometry)

# =============================================================================
# MESH GENERATION
# =============================================================================

g_i.gotomesh()

# Refine outer boundaries
g_i.refine(g_i.BoundaryLine)

# Refine polygons (berm + refined mesh zone) by coarseness factor
for polygon in g_i.Polygons:
    polygon.CoarsenessFactor = 0.1

# Create mesh
g_i.mesh(0.04002)

# =============================================================================
# STAGES & CALCULATION
# =============================================================================

# Select node at pipe centre for curves
g_i.selectmeshpoints()
g_o.addcurvepoint("Node", PIPE_CENTRE_X, pipe_embedment)

# Go to staged construction
g_i.gotostages()

# Activate initial soils
g_i.Soils.activate(g_i.InitialPhase)

# Create phases
g_i.phase(g_i.InitialPhase)           # Phase_1
g_i.Pointloads.activate(g_i.Phase_1)

g_i.phase(g_i.Phase_1)                # Phase_2
g_i.Pointdisplacements.activate(g_i.Phase_2)

# Very simple logic for deactivating soil inside pipe and handling berm cover.
# If the berm fully covers the pipe (based on a crude distance check), deactivate
# soil inside pipe and berm polygon in the loading phases.
if pipe_embedment < 0.0:
    # Distance from pipe centre to an "inner" berm x coordinate
    dist_to_inner = math.sqrt((BERM_INNER_POINT_X - PIPE_CENTRE_X) ** 2 + PIPE_CENTRE_Y ** 2)
    if PIPE_RADIUS < dist_to_inner:
        # These names depend on PLAXIS' naming convention created above
        g_i.BoreholePolygon_1_Polygon_2_1.deactivate(g_i.Phase_1, g_i.Phase_2)
        g_i.Polygon_1_2.deactivate(g_i.Phase_1, g_i.Phase_2)
    else:
        g_i.Polygon_1_2.deactivate(g_i.Phase_1, g_i.Phase_2)
        g_i.BoreholePolygon_1_Polygon_2_1.deactivate(g_i.Phase_1, g_i.Phase_2)
else:
    g_i.Polygon_1_2.deactivate(g_i.Phase_1, g_i.Phase_2)

# Set current phases (self-weight then displacement)
g_i.setcurrentphase(g_i.Phase_1)
g_i.setcurrentphase(g_i.Phase_2)

# Activate interfaces and plates in the loading phases
g_i.Interfaces.activate(g_i.Phase_1, g_i.Phase_2)
g_i.Plates.activate(g_i.Phase_1, g_i.Phase_2)

# Phase settings
g_i.InitialPhase.setproperties("DeformCalcType", "Gravity loading")

g_i.Phase_1.Deform.setproperties(
    "UseDefaultIterationParams", False,
    "UseGradualError", True,
    "UseLineSearch", True,
    "MaxUnloadingSteps", 10,
    "MaxLoadFractionPerStep", 0.1,
)

g_i.Phase_2.Deform.setproperties(
    "UseDefaultIterationParams", False,
    "MaxUnloadingSteps", 10,
    "MaxLoadFractionPerStep", 0.01,
    "ResetDisplacementsToZero", True,
    "ToleratedError", 0.01,
)

# Run calculation
g_i.calculate()

# Open Phase_2 in Output to ensure results are available
g_i.view(g_i.Phase_2)

# =============================================================================
# EXTRACT RESULTS FROM OUTPUT
# =============================================================================

steps = []
sum_mstage_list = []
fx_list = []
ux_list = []
uy_list = []
utot_list = []

for step in g_o.Phase_2.Steps:
    step_number = int(step.Name.value.replace("Step_", ""))
    steps.append(step_number)

    sumMstage = step.Reached.SumMstage.value
    Fx_reached = step.Reached.ForceX.value

    sum_mstage_list.append(sumMstage)
    fx_list.append(Fx_reached)

    ux_list.append(g_o.getcurveresults(g_o.Nodes[0], step, g_o.ResultTypes.Soil.Ux))
    uy_list.append(g_o.getcurveresults(g_o.Nodes[0], step, g_o.ResultTypes.Soil.Uy))
    utot_list.append(g_o.getcurveresults(g_o.Nodes[0], step, g_o.ResultTypes.Soil.Utot))

# Compute travel angle of pipe centre between first and last step
travel_angle = math.degrees(
    math.atan2(uy_list[-1] - uy_list[0], ux_list[-1] - ux_list[0])
)
if -90.0 < travel_angle < 90.0:
    travel_angle = 180.0

print(f"Pipe travel angle ≈ {travel_angle:.2f}°")
print(f"Minimum reaction Fx in Phase_2 ≈ {min(fx_list):.3f} kN")

# Build results DataFrame
results_df = pd.DataFrame(
    {
        "Step": steps,
        "SumMstage": sum_mstage_list,
        "Ux": ux_list,
        "Uy": uy_list,
        "Utot": utot_list,
        "SumFx": fx_list,
    }
)

if SAVE_RESULTS_CSV:
    os.makedirs(os.path.dirname(RESULTS_CSV_PATH), exist_ok=True)
    results_df.to_csv(RESULTS_CSV_PATH, index=False)
    print(f"✅ Results saved to: {RESULTS_CSV_PATH}")

# =============================================================================
# SAVE MODEL & CLOSE OUTPUT
# =============================================================================

if SAVE_MODEL:
    os.makedirs(MODEL_SAVE_DIR, exist_ok=True)
    model_full_path = os.path.join(MODEL_SAVE_DIR, MODEL_FILENAME)
    g_i.save(model_full_path)
    print(f"✅ PLAXIS model saved to: {model_full_path}")

g_o.close()
print("✅ Script finished.")
