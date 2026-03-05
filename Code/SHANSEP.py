from scipy import integrate
import numpy as np
import pandas as pd
from pathlib import Path
from scipy import interpolate
import matplotlib.pyplot as plt
from matplotlib import colormaps


def Get_Soil(filename) -> None:
    Soil_df = pd.read_excel(filename, "Soil Inputs", header=[0, 1])
    Soil_df = Soil_df.astype(
        {
            "Layer": float,
            "Depth": float,
            "γunsat": float,
            "γsat": float,
            "Model": str,
            "Drainage": str,
            "ν": float,
            "su-ss": float,
            "Gref": float,
            "K0": float,
            "Tension Cutoff": str,
        }
    )
    Soil_df = Format_Soil(Soil_df)
    return Soil_df


def Format_Soil(Soil_df) -> None:
    Soil_df["su-ss-diff"] = Soil_df["su-ss"].diff(periods=-1)
    Soil_df["Depth-diff"] = Soil_df["Depth"].diff(periods=-1)
    Soil_df["su-ss-inc"] = Soil_df["su-ss-diff"] / Soil_df["Depth-diff"]
    Soil_df["Gdiff"] = Soil_df["Gref"].diff(periods=-1)
    Soil_df["G-inc"] = Soil_df["Gdiff"] / Soil_df["Depth-diff"]
    Soil_df["G_to_E"] = 2 * (Soil_df["ν"] + 1)
    Soil_df["E-inc"] = np.multiply(Soil_df["G-inc"], Soil_df["G_to_E"])
    Soil_df["G/su"] = Soil_df["Gref"].diff(periods=-1) / Soil_df["su-ss"].diff(
        periods=-1
    )
    Soil_df["γunsat_avg"] = (Soil_df["γunsat"].iloc[:, 0]).rolling(2).mean()[1::2]
    Soil_df["γsat_avg"] = (Soil_df["γsat"].iloc[:, 0]).rolling(2).mean()[1::2]
    Soil_df["γunsat_avg"] = Soil_df["γunsat_avg"].bfill()
    Soil_df["γsat_avg"] = Soil_df["γsat_avg"].bfill()
    Soil_df["γunsat"] = Soil_df["γunsat_avg"]
    Soil_df["γsat"] = Soil_df["γsat_avg"]
    return Soil_df


def YSR_GRID(
    Soil_Input_Full, X_coord, Z_coord, X_Map, Z_Map, s_v_eff, Output_Path
) -> None:
    SHANSEP_Soil_df = Get_Soil(Soil_Input_Full)
    cmap = colormaps["plasma"].reversed()
    Eff_UW = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["γunsat"].iloc[:, 0],
    )
    svo_effective_init = integrate.cumulative_trapezoid(Eff_UW, np.abs(Z_Map))
    svo_effective_init = np.append([0.01], svo_effective_init)
    su_ss = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["su-ss"].iloc[:, 0],
    )
    alpha = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["SHANSEP Alpha"].iloc[:, 0],
    )
    m = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["SHANSEP m"].iloc[:, 0],
    )
    a = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["Cyclic A"].iloc[:, 0],
    )
    b = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["Cyclic B"].iloc[:, 0],
    )
    c = np.interp(
        np.abs(Z_Map),
        SHANSEP_Soil_df["Depth"].iloc[:, 0],
        SHANSEP_Soil_df["Cyclic C"].iloc[:, 0],
    )
    YSR = (su_ss / svo_effective_init / alpha) ** (1 / m)
    s_P = YSR * svo_effective_init
    sv0_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), svo_effective_init)
    s_P_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), s_P)

    alpha_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), alpha)
    m_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), m)
    a_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), a)
    b_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), b)
    c_GRID = np.interp(np.abs(Z_coord), np.abs(Z_Map), c)

    s_P_GRID = np.maximum(s_P_GRID, np.abs(s_v_eff))
    YSR_2 = s_P_GRID / np.abs(s_v_eff)
    SU_GRID = (alpha_GRID * YSR_2**m_GRID) * np.abs(s_v_eff)
    SU_GRID_CYCLIC = (
        np.minimum(
            a_GRID * np.exp(b_GRID * SU_GRID / np.abs(s_v_eff)) + c_GRID,
            np.ones(len(a_GRID)),
        )
        * SU_GRID
    )

    # Check EPP
    fig, axs = plt.subplots(1, 2)
    CS1 = axs[0].tricontourf(
        X_coord, Z_coord, SU_GRID, cmap=cmap, levels=np.linspace(0, np.max(SU_GRID), 15)
    )
    axs[0].set_title("Consolidated Strength (kPa)")
    axs[0].set_xlabel("Lateral Coordinate (m)")
    axs[0].set_ylabel("Depth (m)")
    axs[0].grid("major", color="0.8")

    CS2 = axs[1].tricontourf(
        X_coord,
        Z_coord,
        SU_GRID_CYCLIC,
        cmap=cmap,
        levels=np.linspace(0, np.max(SU_GRID), 15),
    )
    axs[1].set_title("Cyclic Strength (kPa)")
    axs[1].set_xlabel("Lateral Coordinate (m)")

    axs[1].grid("major", color="0.8")
    fig.colorbar(CS1, ax=axs, location="bottom")
    plt.savefig(Path(Output_Path, "Strength GRID Check"))

    plt.close()

    np.savetxt(
        "Output1.txt",
        np.c_[X_coord, Z_coord, s_P_GRID, YSR_2, SU_GRID, s_v_eff],
        header="x,z,s_P,YSR,su,s_v",
        comments="",
    )

    np.savetxt(
        "Output2.txt",
        np.c_[Z_Map, svo_effective_init, su_ss, alpha, m, YSR, s_P],
        header="z,sv0,su-ss,alpha,m,YSR,s_p",
        comments="",
    )

    return SU_GRID_CYCLIC
