# -*- coding: utf-8 -*-
"""
Created on Mon Nov 24 16:00:00 2025

@author: CSu

plaxis 2d pipe–berm interaction model python script.

- builds a simple 2d domain with one seabed layer.
- reads soil profile from excel and creates soil + interfaces.
- creates a circular pipe with interface + plate.
- generates a triangular berm around the pipe.
- defines a refined mesh region around pipe & berm.
- applies self-weight + prescribed vertical line load + horizontal line displacement.
- extracts displacement / reaction force history at pipe centre.
"""

# =============================================================================
# imports
# =============================================================================
import math
from pathlib import Path

from Code.plxscripting.easy import new_server
from Code.PlaxisSoilInputs import *  # existing soil & interface helpers


# =============================================================================
# user settings / inputs
# =============================================================================

# paths
plaxis_path = "Plaxis"         # folder to save plaxis model
# input_path = "Inputs"
# soil_input_file = "Plaxis Soil Input.xlsx"

# plaxis remote scripting
plaxis_password = "LEw~w<UQ~7G~cWr8"
plaxis_port_in = 10000
plaxis_port_out = 10001
plaxis_address = "localhost"

# analysis control
max_steps = 5000
max_unloading_steps = 500

# pipe geometry
pipe_diameter = 0.7                 # [m] outer diameter d
pipe_embedment = 0.4 * pipe_diameter # [m] invert depth below seabed (positive downward)

# domain extents (in terms of od)
half_width_d = 7.0    # ±7d horizontally
bottom_depth_d = 7.0  # bottom at -7d

# berm geometry (triangle)
berm_angle_deg = 22.5  # side slope angle to horizontal [deg]

# loads
vert_load_knm = 2.2     # [kN/m] vertical load acting at pipe centre (total vertical force)
hor_load_knm = vert_load_knm * 5.
ux_prescribed_d = 0.05   # horizontal displacement magnitude in units of d (to the left)

# mesh refinement controls
local_refinement_box_d = 2.0   # bounding box around pipe centre for local refinement (±2d)
refinement_coarseness = 0.05    # coarseness factor inside refinement box
global_element_size_d = 0.06   # global target element size in units of d

# output
model_name = "Pipe_Berm_Model"

# =============================================================================
# soil parameters
# =============================================================================
uw_eff=8.
uw=uw_eff+10.
k0=0.4

drainage="Drained"

if drainage == "Drained":
    Eref=10000.
    Einc=0.
    nu=0.3
    Gref=Eref/(2*(1+nu))
    phi=44.
    psi=12.5

else:
    #Undrained parameters
    su_mud=0.1
    ksu=2
    Eref=su_mud*1000 #500 - 1000 bydefault
    Einc=ksu*1000
    nu=0.495
    Gref=Eref/(2*(1+nu))

# =============================================================================
# derived geometry parameters
# =============================================================================
od = pipe_diameter

# pipe centre (seabed at y = 0, positive y upwards in plaxis)
pipe_centre_x = 0.0
pipe_centre_y = -pipe_embedment + 0.5 * od  # invert at -pipe_embedment, centre = invert + 0.5d
pipe_centre = (pipe_centre_x, pipe_centre_y)
pipe_invert = (pipe_centre_x, -pipe_embedment)
pipe_radius = od / 2.0

# domain bounds in global coordinates
xmax =  half_width_d * od
xmin = -half_width_d * od
ymax =  0.0                       # seabed
ymin = -bottom_depth_d * od       # model bottom

# refined mesh vertical extent (pipe bottom - 1d)
bottom_pipe_y = pipe_centre_y - pipe_radius
ref_bottom_y = bottom_pipe_y - od

# equivalent uniform line load around full circumference:
# v = ∫ q ds = q * (π * od) → q = v / (π * od)
q_line = vert_load_knm / (math.pi * od)   # [kN/m] line load magnitude
h_line = hor_load_knm / (math.pi * od)   # [kN/m] line load magnitude


# =============================================================================
# helper functions
# =============================================================================
def in_box(bb, xmin, xmax, ymin, ymax):
    """
    check if the centre of a plaxis boundingbox lies within [xmin,xmax] × [ymin,ymax].
    """
    cx = 0.5 * (bb.xMin.value + bb.xMax.value)
    cy = 0.5 * (bb.yMin.value + bb.yMax.value)
    return (xmin <= cx <= xmax) and (ymin <= cy <= ymax)


def polygon_inside_pipe(pg, pipe_centre, pipe_radius):
    """
    Returns True if the polygon's bounding-box centroid lies inside
    the circular pipe region.

    Parameters
    ----------
    pg : Polygon object (g_i.polygon(...) output)
        The polygon whose position is evaluated.
    pipe_centre : tuple (x, y)
        Centre of the pipe circle.
    pipe_radius : float
        Radius of the pipe.

    Returns
    -------
    bool
        True if polygon is inside the pipe radius, else False.
    """
    bb = pg.BoundingBox
    # Unpack pipe centre
    x0, y0 = pipe_centre

    cx = 0.5 * (bb.xMin.value + bb.xMax.value)
    cy = 0.5 * (bb.yMin.value + bb.yMax.value)

    # Check distance to pipe centre
    dist2 = (cx - x0)**2 + (cy - y0)**2
    return dist2 <= pipe_radius**2


# =============================================================================
# connect to plaxis servers & new model
# =============================================================================
s_i, g_i = new_server(address=plaxis_address, port=plaxis_port_in,  password=plaxis_password)
s_o, g_o = new_server(address=plaxis_address, port=plaxis_port_out, password=plaxis_password)

response = s_i.new()
if response == "OK":
    print("✅ connection to plaxis input established.")
else:
    print("❌ connection failure")
    raise SystemExit

# new model & basic settings
s_i.new()
g_i.setproperties("ModelType", "Plane Strain", "ElementType", "15-Noded")


# =============================================================================
# materials (defined directly in script)
# =============================================================================
if drainage == "Drained":
    berm_material = g_i.soilmat(
        "Identification",  "Berm",
        "SoilModel",       "Mohr-Coulomb",
        "DrainageType",    "Drained",
        "gammasat",        uw,
        "gammaUnsat",      uw_eff,
        "GRef",            Gref,
        "nu",              nu,
        "EInc",            Einc,
        "VerticalRef",     0.0,     # reference at seabed
        "cRef",            0.0,
        "cInc",            0.0,
        "phi",             phi,
        "psi",             psi,
        "TensionCutOff",   True,
        "K0Determination", "manual",
        "K0Primary",       k0,
    )

    seabed_material = g_i.soilmat(
        "Identification",  "Seabed",
        "SoilModel",       "Mohr-Coulomb",
        "DrainageType",    "Drained",
        "gammasat",        uw,
        "gammaUnsat",      uw_eff,
        "GRef",            Gref,
        "nu",              nu,
        "EInc",            Einc,
        "VerticalRef",     0.0,     # reference at seabed
        "cRef",            0.0,
        "cInc",            0.0,
        "phi",             phi,
        "psi",             psi,
        "TensionCutOff",   True,
        "K0Determination", "manual",
        "K0Primary",       k0,
    )
else:
    #Undrained
    berm_material=g_i.soilmat(
        "Identification", "Berm",
        "SoilModel", "Mohr-Coulomb",
        "DrainageType", "Undrained C",
        "gammasat",  uw,
        "gammaUnsat", uw_eff,
        "GRef", Gref,
        "nuU",  0.495,
        "EInc", 0.,
        "VerticalRef", 0.,
        "cRef", su_mud,
        "cInc", 0.,
        "TensionCutOff", "True",
        "K0Determination",    "manual",
        "K0Primary", k0,
    )

    seabed_material=g_i.soilmat(
        "Identification", "Berm",
        "SoilModel", "Mohr-Coulomb",
        "DrainageType", "Undrained C",
        "gammasat",  uw,
        "gammaUnsat", uw_eff,
        "GRef", Gref,
        "nuU",  0.495,
        "EInc", Einc,
        "VerticalRef", 0.,
        "cRef", su_mud,
        "cInc", ksu,
        "TensionCutOff", "True",
        "K0Determination",    "manual",
        "K0Primary", k0,
    )

# ##### pipe plate material ##############
# =============================================================================
pipe_plate_mat = g_i.platemat(
    "Identification", "Pipe",
    "MaterialType",   "Elastic",
    "w",              0.0,
    "EA1",            4.05e6,    # [kN]
    "EI",             4.6823e4,  # [kNm^2]
    "StructNu",       0.0,
)

################################################################################
# initialize soil contour
g_i.SoilContour.initializerectangular(xmin, ymin, xmax, ymax)

# model depth (positive)
model_depth = abs(ymin)

# borehole at x = 0, water head at model bottom
borehole = g_i.borehole(0.0)
borehole.setproperties("Head", ymin)
g_i.soillayer(ymax-ymin)

g_i.Soillayers[0].Soil.Material = seabed_material

# =============================================================================
# pipe geometry + interface + plate
# =============================================================================
g_i.gotostructures()

# create circular pipe as polycurve, using invert point as reference
pipe_g = g_i.polycurve(pipe_invert, "arc", 0.0, 360.0, pipe_radius)
pipe_curve = pipe_g[0]

# negative interface on pipe (soil side)
pipe_interface = g_i.neginterface(pipe_curve)
pipe_interfaces = {pipe_interface}

# pipe as plate
g_i.plate(pipe_curve)

# assign plate material
for plate in g_i.Plates:
    g_i.set(plate.Material, pipe_plate_mat)


# =============================================================================
# berm geometry – triangle (base at seabed, apex at top of pipe)
# =============================================================================
theta_rad = math.radians(berm_angle_deg)

# pipe top (berm apex)
y_top_pipe = pipe_centre_y + pipe_radius  # centre + radius (negative value)

# berm height (positive)
berm_height = -y_top_pipe

# half base width from slope angle: tan(theta) = h / b → b = h / tan(theta)
half_base = berm_height / math.tan(theta_rad)

# berm polygon: base at seabed, apex at top of pipe
berm_polygon = g_i.polygon(
    (pipe_centre_x - half_base, 0.0),        # base left at seabed
    (pipe_centre_x + half_base, 0.0),        # base right at seabed
    (pipe_centre_x,             y_top_pipe), # apex at top of pipe
)

# assign berm material to berm cluster
berm_polygon[0].Soil.Material = berm_material

# =============================================================================
# refined mesh region around pipe & berm
# =============================================================================
# horizontal extent: cover berm and ±(0.5d + 2d) around pipe
ref_left_x = min(pipe_centre_x - half_base, pipe_centre_x - (pipe_radius + 2 * od))
ref_right_x = max(pipe_centre_x + half_base, pipe_centre_x + (pipe_radius + 2 * od))

g_i.polygon(
    (ref_left_x,  0.0),
    (ref_right_x, 0.0),
    (ref_right_x, ref_bottom_y),
    (ref_left_x,  ref_bottom_y),
)


# =============================================================================
# loads & displacements as line actions on pipe
# =============================================================================
# vertical line load (downwards) around pipe circumference
g_i.lineload(pipe_curve, "qx_start",  0.0,  "qy_start", -q_line)


# #horizontal prescribed displacement (0.2d to the left) along pipe
g_i.linedispl(
    pipe_curve,
    "Displacement_x", "Prescribed",
    "ux_start", ux_prescribed_d * od,
    "ux_end",   ux_prescribed_d * od,
    "Displacement_y", "Free",
)

# =============================================================================
# meshing
# =============================================================================
g_i.gotomesh()

# define local refinement selection box around pipe centre
sel_xmin = pipe_centre_x - local_refinement_box_d * od
sel_xmax = pipe_centre_x + local_refinement_box_d * od
sel_ymin = pipe_centre_y - local_refinement_box_d * od
sel_ymax = pipe_centre_y + local_refinement_box_d * od

refine_targets = []

# polycurves (pipe arc, berm edges, etc.)
for pc in g_i.Polycurves[:]:
    if in_box(pc.BoundingBox, sel_xmin, sel_xmax, sel_ymin, sel_ymax):
        refine_targets.append(pc)

# polygons (berm cluster, refined patch, nearby soil clusters)
for pg in g_i.Polygons[:]:
    if in_box(pg.BoundingBox, sel_xmin, sel_xmax, sel_ymin, sel_ymax):
        refine_targets.append(pg)

# apply local refinement coarseness
for obj in refine_targets:
    obj.CoarsenessFactor = refinement_coarseness

# create mesh
g_i.mesh(global_element_size_d * od, True)

# =============================================================================
# staged construction
# =============================================================================
g_i.gotostages()

# Phase 0: initial soil only
phase0_s = g_i.InitialPhase
g_i.set(phase0_s.DeformCalcType, "Gravity loading")
g_i.Soils.activate(phase0_s)

# Phase 1: Installation (pipe & berm)
phase1_s = g_i.phase(phase0_s)
phase1_s.setproperties(
    "Identification", "Installation & Loading",
    "ResetDisplacementsToZero", False,
    "MaxStepsStored", 1000,
)
phase1_s.Deform.UseDefaultIterationParams = False
phase1_s.Deform.MaxSteps = max_steps
phase1_s.Deform.MaxUnloadingSteps = max_unloading_steps

# Activate pipe plates
for plate in g_i.Plates:
    g_i.activate(plate, phase1_s)

# Activate pipe interfaces & assign interface material
for item in pipe_interfaces:
    for interface in g_i.get_equivalent(item):
        g_i.activate(interface, phase1_s)
        g_i.set(interface.MaterialMode, phase1_s, "From adjacent soil") #
        #g_i.set(interface.Material, phase1_s, interface_materials[0])

# Deactivate soil inside pipe
for pg in g_i.Polygons[:]:
    try:
        soil_cluster = pg.Soil
    except Exception:
        continue
    if polygon_inside_pipe(pg, pipe_centre, pipe_radius):
        g_i.deactivate(soil_cluster, phase1_s)

# Activate line loads (but no magnitude yet)
for ll in g_i.LineLoads:
    g_i.activate(ll, phase1_s)

# Phase 2: Apply vertical load constant + ramp horizontal load
phase2_s = g_i.phase(phase1_s)
phase2_s.setproperties(
    "Identification", "Lateral Loading",
    "ResetDisplacementsToZero", False,
    "MaxStepsStored", 1000,
)
phase2_s.Deform.UseDefaultIterationParams = False
phase2_s.Deform.MaxSteps = max_steps
phase2_s.Deform.MaxUnloadingSteps = max_unloading_steps

for ld in g_i.LineDisplacements:
    g_i.activate(ld, phase2_s)

g_i.calculate()

#######################################
#### Sections not used #####

# ## Commented out as no need for layered ground 
# # trim / extend soil profile to model depth
# for idx, depth_val in enumerate(plaxis_soil_df["Depth"].iloc[:, 0]):
#     if depth_val >= model_depth:
#         row_idx = plaxis_soil_df.index[idx]
#         plaxis_soil_df.at[row_idx, "Depth"] = model_depth
#         plaxis_soil_df = plaxis_soil_df.iloc[: idx + 1, :]
#         break
# else:
#     # if no layer is deep enough, extend the last one to model depth
#     last_idx = plaxis_soil_df.index[-1]
#     plaxis_soil_df.at[last_idx, "Depth"] = model_depth

# ## add soil layers
# for layer in range(len(plaxis_soil_df["Layer"]) - 1):
#     g_i.soillayer(
#         plaxis_soil_df["Depth"].iloc[layer + 1, 0]
#         - plaxis_soil_df["Depth"].iloc[layer, 0]
#     )

# # =============================================================================
# # soil & interface materials
# # =============================================================================
# soil_materials = Plaxis_Create_Soils(plaxis_soil_df, g_i)
# interface_materials = Plaxis_Create_Interface(plaxis_soil_df, g_i)

# # assign soil materials to layers
# for layer in range(len(plaxis_soil_df["Layer"]) - 1):
#     g_i.Soillayers[layer].Soil.Material = soil_materials[layer]

# select mesh point near pipe centre for output curves (plaxis snaps to closest node)
# --- Select mesh points for curves (beneath pipe + seabed to the right) ---
# g_i.selectmeshpoints()

# # 1) Point beneath the pipe (directly under centre, slightly below invert)
# point_beneath = (pipe_centre_x, -pipe_embedment - 0.1 * pipe_diameter)

# # 2) Point on seabed at 0.5D to the right of the pipe centre
# point_seabed  = (pipe_centre_x + 0.5 * pipe_diameter, 0.0)

# ## Add curve points at nearest nodes to these coordinates
# g_o.addcurvepoint("Node", point_beneath)
# g_o.addcurvepoint("Node", point_seabed)
# g_o.update()


# ## Load control
# for ll in g_i.LineLoads:
#     ll.activate(phase2_s)
#     ll.qx_start.set(phase2_s, 0.0)       # horizontal starts at 0
#     ll.qx_end.set(phase2_s, h_line)      # ramp to h_line
#     ll.qy_start.set(phase2_s, -q_line)   # vertical constant
#     ll.qy_end.set(phase2_s, -q_line)