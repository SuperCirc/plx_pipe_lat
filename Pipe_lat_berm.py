# -*- coding: utf-8 -*-
"""
Created on Mon Nov 24 16:00:00 2025

@author: CSu

plaxis 2d PSI lateral with berm model python script.

- builds a simple 2d domain with one seabed layer.
- creates a circular pipe with interface + plate.
- generates a triangular berm around the pipe.
- defines a refined mesh region around pipe & berm.
- applies self-weight + prescribed vertical line load + horizontal line displacement.

Supports both Drained and Undrained options, with batch variation of:
- embedment
- berm angle
- drained strength sets (phi, psi)
- undrained strength sets (su_mud, ksu)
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

# plaxis remote scripting
plaxis_password = "LEw~w<UQ~7G~cWr8"
plaxis_port_in = 10000
plaxis_port_out = 10001
plaxis_address = "localhost"

# analysis control
max_steps = 5000
max_unloading_steps = 500

# pipe geometry
pipe_diameter = 0.367                  # [m] outer diameter d
pipe_embedment = 0.4 * pipe_diameter   # [m] invert depth below seabed (positive downward)

# domain extents (in terms of od)
half_width_d = 7.0    # ±7d horizontally
bottom_depth_d = 7.0  # bottom at -7d

# berm geometry
berm_angle_deg = 0.     # side slope angle to horizontal [deg]
rect_base_width_d = 7.0 * 2   # used ONLY when berm_angle_deg == 0 → rectangle overall width in units of d

# loads
vert_load_knm = 1.277        # [kN/m] vertical load acting at pipe centre (total vertical force)
hor_load_knm  = vert_load_knm * 5.
ux_prescribed_d = 0.005     # horizontal displacement magnitude in units of d (to the left)

# mesh refinement controls
local_refinement_box_d = 2.0   # bounding box around pipe centre for local refinement (±2d)
refinement_coarseness   = 0.1  # coarseness factor inside refinement box
global_element_size_d   = 0.06 # global target element size in units of d

# output
model_name = "Pipe_Berm_Model"

# -------------------------------------------------------------------------
# batch-run configuration
# -------------------------------------------------------------------------
# master sets

embedment_factors = [0.05, 0.25, 0.55]               # as multiples of pipe_diameter
berm_angles_deg   = [5., 10, 30, 90]
# embedment_factors = [0.05, 0.3, 0.95]               # as multiples of pipe_diameter
# berm_angles_deg   = [1., 10, 30, 50, 90]

# Drained strength sets (phi, psi)
strength_sets     = {
    "LE": (35.0, 2.5),
    "BE": (42.5, 7.5),
    "HE": (50.0, 12.5),
}

# Undrained strength sets (su_mud [kPa], ksu [kPa/m or kPa per depth unit])
# Note: cInc (undrained cohesion increment) = ksu. No stiffness increment used (EInc = 0).
undrained_sets    = {
    "LE": (1.7, 5.),
    "BE": (2.5, 22.2),
    "HE": (4.2, 41.6),
}

# Sensitivity St per undrained label (for interface strength reduction)
# Rinter = 1 / St (per PLAXIS tutorial convention for undrained interface)
st_sets = {
    "LE": 1.,
    "BE": 1.,
    "HE": 1.,
}

# Default undrained label used only in ENABLE_STANDALONE_RUN block
default_undrained_label = "BE"
# ... existing code ...

vert_loads_knm_list = [0.7, 1.2, 2.5, 5.0]

# selection filters (set to None to run all; set to a list for subsets)
embedment_factors_to_run = [0.05, 0.25, 0.55]        # e.g. [0.1] to run only 0.1d
berm_angles_to_run       = [5., 10, 30, 90]   # e.g. [50, 90] to run only these angles
strength_labels_to_run   = ["LE","BE","HE"]         # drained labels (phi/psi)
undrained_labels_to_run  = ["LE","BE","HE"]         # undrained labels (su/ksu)
vert_loads_to_run        = [0.7]     # None → all; or e.g. [2.2]

# -- Selected cases option configuration (index-wise lists) --
# Use this mode to run PARALLEL lists (index-wise):
# - list of embedment factors (as multiples of pipe_diameter)
# - list of strength labels (subset of {"LE","BE","HE"})
# - list of berm angles in degrees
# - list of vertical line loads in kN/m
# Case i is formed by (embedments[i], strengths[i], angles[i], vert_loads[i]).
# If lists are of different lengths, the number of cases run equals the minimum length.
RUN_6_CASES = True

# Leave any of these empty to fall back to the global selections defined above
# (selected_embedments, selected_angles, selected_strength_labels/selected_undrained_labels, selected_vert_loads),
# which will also be combined index-wise.
selected_embedments_explicit = [0.05,0.05,0.3]
#[0.95,0.3,0.3,0.3,0.05,0.05]#[2.75,2.75,2.75,1.25,1.25,1.25]#[0.4,0.4,0.4,0.4,0.4,0.95,0.3]
selected_strength_labels_explicit = ["HE","HE","BE"]
#["LE","BE","BE","BE","HE","HE"] #["LE","LE","LE","BE","BE","BE"]#["HE","HE","HE","HE","HE","LE","BE"]     # drained labels
selected_undrained_labels_explicit = ["HE","HE","BE"] 
#["LE","BE","BE","BE","HE","HE"]#["LE","LE","LE","BE","BE","BE"]#["HE","HE","BE","BE","LE","LE","LE"]    # undrained labels
selected_angles_explicit = [25,22.5,90]
#[90,90,30,30,90,20]#[90,90,90,90,90,90]#[90,90,90,15,30,90,90]
selected_vert_loads_explicit = [1.2,1.2,2.4]
#[6,1.2,1.2,2.4,1.2,1.2]#[3.8,3.2,6.1,3.8,3.2,6.1]#[3.8,3.2,6.1,3.8,6.1,3.5,1.4]

# resolve selections
selected_embedments       = embedment_factors_to_run or embedment_factors
selected_angles           = berm_angles_to_run       or berm_angles_deg
selected_strength_labels  = strength_labels_to_run   or list(strength_sets.keys())
selected_undrained_labels = undrained_labels_to_run  or list(undrained_sets.keys())
selected_vert_loads       = vert_loads_to_run        or vert_loads_knm_list

# ensure output folder exists
Path(plaxis_path).mkdir(parents=True, exist_ok=True)

# helper for safe filename tags
def tag(v):
    return str(v).replace(".", "p").replace("-", "m")


# =============================================================================
# soil parameters (base values; per-case overrides are set in build_and_run_model)
# =============================================================================
uw_eff = 6.8
uw     = uw_eff + 10.
k0     = 0.4

# Set either "Drained" or "Undrained"
drainage = "Drained" #"Undrained"

if drainage == "Drained":
    Eref = 10000.
    Einc = 0.0
    nu   = 0.3
    Gref = Eref / (2 * (1 + nu))
    phi  = 44.
    psi  = 12.5
else:
    # Undrained parameters (base defaults; batch will override per label)
    su_mud = 2.5
    ksu    = 22.2
    Eref   = su_mud * 500.0  # typical range 500–1000 × su; here 1000 × su
    Einc   = ksu * 500.0              # no stiffness increment in Undrained C mode
    nu     = 0.495
    Gref   = Eref / (2 * (1 + nu))


# =============================================================================
# derived geometry parameters
# =============================================================================
od = pipe_diameter

# pipe centre (seabed at y = 0, positive y upwards in PLAXIS)
pipe_centre_x = 0.0
pipe_centre_y = -pipe_embedment + 0.5 * od  # invert at -pipe_embedment, centre = invert + 0.5d
pipe_centre   = (pipe_centre_x, pipe_centre_y)
pipe_invert   = (pipe_centre_x, -pipe_embedment)
pipe_radius   = od / 2.0

# domain bounds in global coordinates
xmax =  half_width_d * od
xmin = -half_width_d * od
ymax =  0.0                       # seabed
ymin = -bottom_depth_d * od       # model bottom

# refined mesh vertical extent (pipe bottom - 1d)
bottom_pipe_y = pipe_centre_y - pipe_radius
ref_bottom_y  = bottom_pipe_y - od

# equivalent uniform line load around full circumference:
# v = ∫ q ds = q * (π * od) → q = v / (π * od)
q_line = vert_load_knm / (math.pi * od)   # [kN/m] line load magnitude
h_line = hor_load_knm  / (math.pi * od)   # [kN/m] line load magnitude (unused here)


# =============================================================================
# helper functions
# =============================================================================
def in_box(bb, xmin, xmax, ymin, ymax):
    """
    check if the centre of a PLAXIS boundingbox lies within [xmin,xmax] × [ymin,ymax].
    """
    cx = 0.5 * (bb.xMin.value + bb.xMax.value)
    cy = 0.5 * (bb.yMin.value + bb.yMax.value)
    return (xmin <= cx <= xmax) and (ymin <= cy <= ymax)

def polygon_inside_pipe(pg, pipe_centre, pipe_radius):
    """
    Returns True if the polygon's bounding-box centroid lies inside
    the circular pipe region.
    """
    bb = pg.BoundingBox
    x0, y0 = pipe_centre
    x_min_pipe = x0 - pipe_radius
    x_max_pipe = x0 + pipe_radius
    y_min_pipe = y0 - pipe_radius
    y_max_pipe = y0 + pipe_radius
    cx = 0.5 * (bb.xMin.value + bb.xMax.value)
    cy = 0.5 * (bb.yMin.value + bb.yMax.value)
    dist2 = (cx - x0)**2 + (cy - y0)**2
    return dist2 <= pipe_radius**2 and bb.xMin.value >= x_min_pipe and bb.xMax.value <= x_max_pipe and bb.yMin.value >= y_min_pipe and bb.yMax.value <= y_max_pipe


def create_berm_polygon(
    g_i,
    pipe_centre_x: float,
    pipe_centre_y: float,
    pipe_radius: float,
    berm_angle_deg: float,
    seabed_level: float = 0.0,
    rect_base_width: float | None = None,
):
    """
    Create a berm polygon between the seabed and the pipe crown (y_top_pipe).

    Behaviour:
      - berm_angle_deg == 90 → return None (NO BERM)
      - berm_angle_deg == 0  → rectangular berm (vertical sides; same width at top & seabed),
                               width clamped to the model width [xmin, xmax]
      - 0 < berm_angle_deg < 90 → triangular berm.
          * If its geometric base would exceed [xmin, xmax], return a 5-point polygon with:
              (xmin, seabed) → (xmin, yL) → (x0, y0) → (xmax, yR) → (xmax, seabed)
    """
    tol = 1e-12
    DX_MIN = 1e-3 * od
    DY_MIN = 1e-3 * od

    if abs(berm_angle_deg - 90.0) < tol:
        return None

    x0 = pipe_centre_x
    y0 = pipe_centre_y + pipe_radius

    berm_height = abs(seabed_level - y0)
    if berm_height <= tol:
        return None

    sign_h = 1.0 if (seabed_level - y0) >= 0.0 else -1.0

    half_width_limit = min(x0 - xmin, xmax - x0)
    if half_width_limit <= tol:
        return None

    if abs(berm_angle_deg) < tol:
        if rect_base_width is None:
            rect_base_width = rect_base_width_d * od
        rect_base_width = min(rect_base_width, 2.0 * half_width_limit)
        half_base = 0.5 * rect_base_width

        return g_i.polygon(
            (x0 - half_base, seabed_level),
            (x0 + half_base, seabed_level),
            (x0 + half_base, y0),
            (x0 - half_base, y0),
        )

    theta_rad = math.radians(berm_angle_deg)
    tan_th = math.tan(theta_rad)

    half_base_geom = berm_height / tan_th

    if half_base_geom <= half_width_limit + tol:
        return g_i.polygon(
            (x0 - half_base_geom, seabed_level),
            (x0 + half_base_geom, seabed_level),
            (x0,                   y0),  # apex
        )

    y_low, y_high = sorted([seabed_level, y0])

    dxL = abs(xmin - x0)
    dxR = abs(xmax - x0)

    yL_raw = y0 + sign_h * tan_th * dxL
    yR_raw = y0 + sign_h * tan_th * dxR

    yL = max(y_low + DY_MIN, min(yL_raw, y_high - DY_MIN))
    yR = max(y_low + DY_MIN, min(yR_raw, y_high - DY_MIN))

    return g_i.polygon(
        (xmin, seabed_level),
        (xmin, yL),
        (x0,   y0),
        (xmax, yR),
        (xmax, seabed_level),
    )


# =============================================================================
# connect to PLAXIS servers & new model (legacy standalone block)
# Wrap to prevent accidental execution during batch runs
# =============================================================================
ENABLE_STANDALONE_RUN = False

if ENABLE_STANDALONE_RUN:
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

    # materials (defined directly in script)
    has_berm = (abs(berm_angle_deg - 90.0) >= 1e-6)

    if drainage == "Drained":
        if has_berm:
            berm_material = g_i.soilmat(
                "Identification",  "Berm",
                "SoilModel",       "Mohr-Coulomb",
                "DrainageType",    "Drained",
                "gammasat",        uw,
                "gammaUnsat",      uw_eff,
                "GRef",            Gref,
                "nu",              nu,
                "EInc",            Einc,
                "VerticalRef",     0.0,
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
            "VerticalRef",     0.0,
            "cRef",            0.0,
            "cInc",            0.0,
            "phi",             phi,
            "psi",             psi,
            "TensionCutOff",   True,
            "K0Determination", "manual",
            "K0Primary",       k0,
        )

    else:
        # Undrained C
        St_default = st_sets.get(default_undrained_label, 5.0)
        Rinter_default = 1.0 / St_default

        if has_berm:
            berm_material = g_i.soilmat(
                "Identification", "Berm",
                "SoilModel",      "Mohr-Coulomb",
                "DrainageType",   "Undrained C",
                "gammaUnsat",     uw_eff,
                "GRef",           Gref,
                "nuU",            0.495,
                "EInc",           0.0,      # keep stiffness increment zero
                "VerticalRef",    0.0,
                "cRef",           su_mud,
                "cInc",           ksu,      # cInc should be ksu
                #"Rinter",         Rinter_default,  # interface reduction = 1/St
                "TensionCutOff",  True,
                "K0Determination","manual",
                "K0Primary",      k0,
            )

        seabed_material = g_i.soilmat(
            "Identification", "Seabed",
            "SoilModel",      "Mohr-Coulomb",
            "DrainageType",   "Undrained C",
            "gammaUnsat",     uw_eff,
            "GRef",           Gref,
            "nuU",            0.495,
            "EInc",           0.0,      # keep stiffness increment zero
            "VerticalRef",    0.0,
            "cRef",           su_mud,
            "cInc",           ksu,      # cInc should be ksu
            #"Rinter",         Rinter_default,  # interface reduction = 1/St
            "TensionCutOff",  True,
            "K0Determination","manual",
            "K0Primary",      k0,
        )


    # ##### pipe plate material ##############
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
    g_i.soillayer(ymax - ymin)

    g_i.Soillayers[0].Soil.Material = seabed_material

    # =============================================================================
    # pipe geometry + interface + plate
    # =============================================================================
    g_i.gotostructures()

    # create circular pipe as polycurve, using invert point as reference
    pipe_g     = g_i.polycurve(pipe_invert, "arc", 0.0, 360.0, pipe_radius)
    pipe_curve = pipe_g[0]

    # negative interface on pipe (soil side)
    pipe_interface  = g_i.neginterface(pipe_curve)
    pipe_interfaces = {pipe_interface}

    default_Rinter = 1.0 / st_sets.get("BE", 5.0)
    try:
        pipe_interface.Rinter = default_Rinter
    except Exception:
        pass

    # pipe as plate
    g_i.plate(pipe_curve)

    # assign plate material
    for plate in g_i.Plates:
        g_i.set(plate.Material, pipe_plate_mat)

    # =============================================================================
    # berm geometry – triangle or rectangle; or none if angle == 90°
    # =============================================================================
    berm_polygon = create_berm_polygon(
        g_i=g_i,
        pipe_centre_x=pipe_centre_x,
        pipe_centre_y=pipe_centre_y,
        pipe_radius=pipe_radius,
        berm_angle_deg=berm_angle_deg,
        seabed_level=0.0,
        rect_base_width=rect_base_width_d * od if abs(berm_angle_deg) < 1e-6 else None,
    )

    # assign berm material only if berm exists
    if berm_polygon is not None and has_berm:
        berm_polygon[0].Soil.Material = berm_material

    # =============================================================================
    # refined mesh region around pipe & berm (or pipe-only if no berm)
    # =============================================================================
    if berm_polygon is not None:
        bb = berm_polygon[0].BoundingBox
        berm_left_x  = bb.xMin.value
        berm_right_x = bb.xMax.value

        ref_left_x  = min(berm_left_x,  pipe_centre_x - (pipe_radius + 2 * od))
        ref_right_x = max(berm_right_x, pipe_centre_x + (pipe_radius + 2 * od))
    else:
        # No berm: define a refinement patch around the pipe only
        ref_left_x  = pipe_centre_x - (pipe_radius + 2 * od)
        ref_right_x = pipe_centre_x + (pipe_radius + 2 * od)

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

    # horizontal prescribed displacement along pipe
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
    sel_xmin = pipe_centre_x - local_refinement_box_d * od*2
    sel_xmax = pipe_centre_x + local_refinement_box_d * od*2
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

    # Phase 0: initial soil only (Gravity loading)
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

    # Activate pipe interfaces & assign interface material from adjacent soil
    for item in pipe_interfaces:
        for interface in g_i.get_equivalent(item):
            g_i.activate(interface, phase1_s)
            g_i.set(interface.MaterialMode, phase1_s, "From adjacent soil")

    # Deactivate soil inside pipe
    for pg in g_i.Polygons[:]:
        try:
            soil_cluster = pg.Soil
        except Exception:
            continue
        if polygon_inside_pipe(pg, pipe_centre, pipe_radius):
            g_i.deactivate(soil_cluster, phase1_s)

    # Activate line loads (but no displacement yet)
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

    # g_i.calculate()


# -------------------------------------------------------------------------
# one-model builder
# -------------------------------------------------------------------------
def build_and_run_model(
    embedment_factor: float,
    berm_angle_deg_val: float,
    strength_label: str,
    phi_val: float | None,
    psi_val: float | None,
    vert_load_knm_val: float,
    su_mud_val: float | None = None,
    ksu_val: float | None = None,
    st_val: float | None = None,  # NEW: pass sensitivity St explicitly (for undrained interface)
):
    # new model
    s_i.new()
    g_i.setproperties("ModelType", "Plane Strain", "ElementType", "15-Noded")

    # geometry/derived
    od = pipe_diameter
    pipe_embedment = embedment_factor * od

    pipe_centre_x = 0.0
    pipe_centre_y = -pipe_embedment + 0.5 * od
    pipe_centre   = (pipe_centre_x, pipe_centre_y)
    pipe_invert   = (pipe_centre_x, -pipe_embedment)
    pipe_radius   = od / 2.0

    xmax =  half_width_d * od
    xmin = -half_width_d * od
    ymax =  0.0
    ymin = -bottom_depth_d * od

    bottom_pipe_y = pipe_centre_y - pipe_radius
    ref_bottom_y  = bottom_pipe_y - od

    # loads
    q_line = vert_load_knm_val / (math.pi * od)

    # materials (per strength set)
    has_berm = (abs(berm_angle_deg_val - 90.0) >= 1e-6)

    if drainage == "Drained":
        # update strength per label
        phi = float(phi_val)
        psi = float(psi_val)

        if has_berm:
            berm_material = g_i.soilmat(
                "Identification",  "Berm",
                "SoilModel",       "Mohr-Coulomb",
                "DrainageType",    "Drained",
                "gammasat",        uw,
                "gammaUnsat",      uw_eff,
                "GRef",            Gref,
                "nu",              nu,
                "EInc",            Einc,
                "VerticalRef",     0.0,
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
            "VerticalRef",     0.0,
            "cRef",            0.0,
            "cInc",            0.0,
            "phi",             phi,
            "psi",             psi,
            "TensionCutOff",   True,
            "K0Determination", "manual",
            "K0Primary",       k0,
        )
    else:
        # Undrained C (vary su_mud and ksu per label)
        su_val  = float(su_mud_val if su_mud_val is not None else su_mud)
        ksu_v   = float(ksu_val     if ksu_val     is not None else ksu)
        nuU_val = 0.495

        St_val       = float(st_val) if st_val is not None else float(st_sets.get(strength_label, 10.0))
        Rinter_val   = 1.0 / St_val

        Eref_u  = su_val * 1000.0
        Gref_u  = Eref_u / (2.0 * (1.0 + nuU_val))
        Einc_u  = ksu_v * 1000.  # keep stiffness increment zero

        if has_berm:
            berm_material = g_i.soilmat(
                "Identification", "Berm",
                "SoilModel",      "Mohr-Coulomb",
                "DrainageType",   "Undrained C",
                "gammaUnsat",     uw_eff,
                "GRef",           Gref_u,
                "nuU",            nuU_val,
                "EInc",           0.,
                "VerticalRef",    0.0,
                "cRef",           su_val,
                "cInc",           0.,   # cInc should be ksu
                "InterfaceStrengthDetermination", "manual",
                "Rinter",         Rinter_val,  # interface reduction = 1/St
                "TensionCutOff",  True,
                "K0Determination","manual",
                "K0Primary",      k0,
            )

        seabed_material = g_i.soilmat(
            "Identification", "Seabed",
            "SoilModel",      "Mohr-Coulomb",
            "DrainageType",   "Undrained C",
            "gammaUnsat",     uw_eff,
            "GRef",           Gref_u,
            "nuU",            nuU_val,
            "EInc",           Einc_u,
            "VerticalRef",    0.0,
            "cRef",           su_val,
            "cInc",           ksu_v,   # cInc should be ksu
            "InterfaceStrengthDetermination", "manual",
            "Rinter",         Rinter_val,  # interface reduction = 1/St
            "TensionCutOff",  True,
            "K0Determination","manual",
            "K0Primary",      k0,
        )

    # plate material (constant)
    pipe_plate_mat = g_i.platemat(
        "Identification", "Pipe",
        "MaterialType",   "Elastic",
        "w",              0.0,
        "EA1",            4.05e6,
        "EI",             4.6823e4,
        "StructNu",       0.0,
    )

    # soil contour & layer
    g_i.SoilContour.initializerectangular(xmin, ymin, xmax, ymax)
    borehole = g_i.borehole(0.0)
    borehole.setproperties("Head", ymin)
    g_i.soillayer(ymax - ymin)
    g_i.Soillayers[0].Soil.Material = seabed_material

    # structures: pipe + interface + plate
    g_i.gotostructures()
    pipe_g     = g_i.polycurve(pipe_invert, "arc", 0.0, 360.0, pipe_radius)
    pipe_curve = pipe_g[0]
    pipe_interface  = g_i.neginterface(pipe_curve)
    pipe_interfaces = {pipe_interface}
    try:
        pipe_interface.Rinter = Rinter_val
    except Exception:
        pass
    g_i.plate(pipe_curve)
    for plate in g_i.Plates:
        g_i.set(plate.Material, pipe_plate_mat)

    # berm geometry
    berm_polygon = create_berm_polygon(
        g_i=g_i,
        pipe_centre_x=pipe_centre_x,
        pipe_centre_y=pipe_centre_y,
        pipe_radius=pipe_radius,
        berm_angle_deg=berm_angle_deg_val,
        seabed_level=0.0,
        rect_base_width=rect_base_width_d * od if abs(berm_angle_deg_val) < 1e-6 else None,
    )
    if berm_polygon is not None and has_berm:
        berm_polygon[0].Soil.Material = berm_material

    # refined mesh region
    if berm_polygon is not None:
        bb = berm_polygon[0].BoundingBox
        berm_left_x  = bb.xMin.value
        berm_right_x = bb.xMax.value
        ref_left_x  = min(berm_left_x,  pipe_centre_x - (pipe_radius + 2 * od))
        ref_right_x = max(berm_right_x, pipe_centre_x + (pipe_radius + 2 * od))
    else:
        ref_left_x  = pipe_centre_x - (pipe_radius + 2 * od)
        ref_right_x = pipe_centre_x + (pipe_radius + 2 * od)

    g_i.polygon(
        (ref_left_x,  0.0),
        (ref_right_x, 0.0),
        (ref_right_x, ref_bottom_y),
        (ref_left_x,  ref_bottom_y),
    )

    # loads & displacement on pipe
    g_i.lineload(pipe_curve, "qx_start", 0.0, "qy_start", -q_line)
    g_i.linedispl(
        pipe_curve,
        "Displacement_x", "Prescribed",
        "ux_start", ux_prescribed_d * od,
        "ux_end",   ux_prescribed_d * od,
        "Displacement_y", "Free",
    )

    # meshing
    g_i.gotomesh()
    sel_xmin = pipe_centre_x - local_refinement_box_d * od*2
    sel_xmax = pipe_centre_x + local_refinement_box_d * od*2
    sel_ymin = pipe_centre_y - local_refinement_box_d * od
    sel_ymax = pipe_centre_y + local_refinement_box_d * od

    refine_targets = []
    for pc in g_i.Polycurves[:]:
        if in_box(pc.BoundingBox, sel_xmin, sel_xmax, sel_ymin, sel_ymax):
            refine_targets.append(pc)
    for pg in g_i.Polygons[:]:
        if in_box(pg.BoundingBox, sel_xmin, sel_xmax, sel_ymin, sel_ymax):
            refine_targets.append(pg)
    for obj in refine_targets:
        obj.CoarsenessFactor = refinement_coarseness

    g_i.mesh(global_element_size_d * od, True)

    # staging
    g_i.gotostages()
    phase0_s = g_i.InitialPhase
    g_i.set(phase0_s.DeformCalcType, "Gravity loading")
    g_i.Soils.activate(phase0_s)

    phase1_s = g_i.phase(phase0_s)
    phase1_s.setproperties(
        "Identification", "Installation & Loading",
        "ResetDisplacementsToZero", False,
        "MaxStepsStored", 1000,
    )
    phase1_s.Deform.UseDefaultIterationParams = False
    phase1_s.Deform.MaxSteps = max_steps
    phase1_s.Deform.MaxUnloadingSteps = max_unloading_steps

    for plate in g_i.Plates:
        g_i.activate(plate, phase1_s)

    for item in pipe_interfaces:
        for interface in g_i.get_equivalent(item):
            g_i.activate(interface, phase1_s)
            g_i.set(interface.MaterialMode, phase1_s, "From adjacent soil")

    for pg in g_i.Polygons[:]:
        try:
            soil_cluster = pg.Soil
        except Exception:
            continue
        if polygon_inside_pipe(pg, pipe_centre, pipe_radius):
            g_i.deactivate(soil_cluster, phase1_s)

    for ll in g_i.LineLoads:
        g_i.activate(ll, phase1_s)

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

    # ---- solve with failure-safe handling ----
    calc_ok = True
    try:
        g_i.calculate()
    except Exception as e:
        calc_ok = False
        print(f"[WARN] Calculation failed for "
              f"embed={embedment_factor}, angle={berm_angle_deg_val}, "
              f"{strength_label}, V={vert_load_knm_val}: {e}")

    # ---- save model with status suffix ----
    status = "OK" if calc_ok else "FAILED"
    if drainage == "Drained":
        fname = (
            f"{model_name}_e{tag(embedment_factor)}d_a{tag(berm_angle_deg_val)}_"
            f"{strength_label}_phi{tag(phi_val)}_psi{tag(psi_val)}_V{tag(vert_load_knm_val)}kNm_{status}.p2dx"
        )
    else:
        fname = (
            f"{model_name}_e{tag(embedment_factor)}d_a{tag(berm_angle_deg_val)}_"
            f"{strength_label}_su{tag(su_mud_val)}_ksu{tag(ksu_val)}_St{tag(St_val)}_V{tag(vert_load_knm_val)}kNm_{status}.p2dx"
        )
    save_dir = Path(plaxis_path).resolve()
    save_dir.mkdir(parents=True, exist_ok=True)
    save_path = save_dir / fname

    try:
        g_i.save(str(save_path))  # save to explicit location (first save requires path)
        print(f"Saved: {save_path}")
    except Exception as e:
        print(f"[ERROR] Save failed for {fname}: {e}")
        # Optional: try saving again without a path (only works after a successful initial save)
        try:
            g_i.save()
            print(f"[INFO] Fallback save() executed for current project.")
        except Exception as e2:
            print(f"[ERROR] Fallback save() also failed: {e2}")

    return calc_ok


# -------------------------------------------------------------------------
# connect to PLAXIS servers & run selected combinations (organized entry point)
# -------------------------------------------------------------------------
if __name__ == "__main__":
    # connect once for batch
    s_i, g_i = new_server(address=plaxis_address, port=plaxis_port_in,  password=plaxis_password)
    s_o, g_o = new_server(address=plaxis_address, port=plaxis_port_out, password=plaxis_password)

    response = s_i.new()
    if response == "OK":
        print("✅ connection to plaxis input established.")
    else:
        print("❌ connection failure")
        raise SystemExit

    # run batch (skip failing cases and continue)
    if RUN_6_CASES:
        # Resolve explicit lists with fallback to global selections (index-wise)
        emb_list = selected_embedments_explicit or selected_embedments
        ang_list = selected_angles_explicit or selected_angles

        if drainage == "Drained":
            lbl_list = selected_strength_labels_explicit or selected_strength_labels
            V_list   = selected_vert_loads_explicit or selected_vert_loads
            if not emb_list or not ang_list or not lbl_list or not V_list:
                print("[WARN] One or more selected lists are empty. Nothing to run.")
            else:
                n_cases = min(len(emb_list), len(ang_list), len(lbl_list), len(V_list))
                if len({len(emb_list), len(ang_list), len(lbl_list), len(V_list)}) != 1:
                    print(f"[INFO] Lists have different lengths "
                          f"(embedments={len(emb_list)}, angles={len(ang_list)}, "
                          f"labels={len(lbl_list)}, loads={len(V_list)}). "
                          f"Running {n_cases} cases using index-wise pairing.")
                for i in range(n_cases):
                    e_fac = float(emb_list[i])
                    lbl = lbl_list[i]
                    ang = float(ang_list[i])
                    V   = float(V_list[i])
                    if lbl not in strength_sets:
                        print(f"[WARN] Unknown label '{lbl}' at index {i}. Skipping.")
                        continue
                    phi_val, psi_val = strength_sets[lbl]
                    try:
                        ok = build_and_run_model(
                            embedment_factor=e_fac,
                            berm_angle_deg_val=ang,
                            strength_label=lbl,
                            phi_val=phi_val,
                            psi_val=psi_val,
                            vert_load_knm_val=V,
                        )
                    except Exception as ex:
                        print(f"[ERROR] Build/run failed for index {i} "
                            f"(e={e_fac}, ang={ang}, lbl={lbl}, V={V}): {ex}")
                        continue
        else:
            lbl_list = selected_undrained_labels_explicit or selected_undrained_labels
            V_list   = selected_vert_loads_explicit or selected_vert_loads
            if not emb_list or not ang_list or not lbl_list or not V_list:
                print("[WARN] One or more selected lists are empty. Nothing to run.")
            else:
                n_cases = min(len(emb_list), len(ang_list), len(lbl_list), len(V_list))
                if len({len(emb_list), len(ang_list), len(lbl_list), len(V_list)}) != 1:
                    print(f"[INFO] Lists have different lengths "
                          f"(embedments={len(emb_list)}, angles={len(ang_list)}, "
                          f"labels={len(lbl_list)}, loads={len(V_list)}). "
                          f"Running {n_cases} cases using index-wise pairing.")
                for i in range(n_cases):
                    e_fac = float(emb_list[i])
                    lbl = lbl_list[i]
                    ang = float(ang_list[i])
                    V   = float(V_list[i])
                    if lbl not in undrained_sets:
                        print(f"[WARN] Unknown label '{lbl}' at index {i}. Skipping.")
                        continue
                    su_val, ksu_v = undrained_sets[lbl]
                    St_val = st_sets[lbl]
                    try:
                        ok = build_and_run_model(
                            embedment_factor=e_fac,
                            berm_angle_deg_val=ang,
                            strength_label=lbl,
                            phi_val=None,
                            psi_val=None,
                            vert_load_knm_val=V,
                            su_mud_val=su_val,
                            ksu_val=ksu_v,
                            st_val=St_val,
                        )
                    except Exception as ex:
                        print(f"[ERROR] Build/run failed for index {i} "
                            f"(e={e_fac}, ang={ang}, lbl={lbl}, V={V}): {ex}")
                        continue
    else:
        # original flexible batch selection (Cartesian product)
        for e_fac in selected_embedments:
            for ang in selected_angles:
                if drainage == "Drained":
                    for lbl in selected_strength_labels:
                        phi_val, psi_val = strength_sets[lbl]
                        for V in selected_vert_loads:
                            try:
                                ok = build_and_run_model(
                                    embedment_factor=e_fac,
                                    berm_angle_deg_val=ang,
                                    strength_label=lbl,
                                    phi_val=phi_val,
                                    psi_val=psi_val,
                                    vert_load_knm_val=V,
                                )
                                # continue regardless; failures are marked in filename
                            except Exception as ex:
                                print(f"[ERROR] Build/run failed for combination "
                                      f"e={e_fac}, ang={ang}, lbl={lbl}, V={V}: {ex}")
                                continue
                else:
                    for lbl in selected_undrained_labels:
                        su_val, ksu_v, St_val = undrained_sets[lbl]
                        for V in selected_vert_loads:
                            try:
                                ok = build_and_run_model(
                                    embedment_factor=e_fac,
                                    berm_angle_deg_val=ang,
                                    strength_label=lbl,
                                    phi_val=None,
                                    psi_val=None,
                                    vert_load_knm_val=V,
                                    su_mud_val=su_val,
                                    ksu_val=ksu_v,
                                    st_val=St_val,
                                )
                            except Exception as ex:
                                print(f"[ERROR] Build/run failed for combination "
                                      f"e={e_fac}, ang={ang}, lbl={lbl}, V={V}: {ex}")
                                continue

# ... end of file ...