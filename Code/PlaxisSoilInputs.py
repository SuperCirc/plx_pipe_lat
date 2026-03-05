import pandas as pd
import numpy as np


def Get_Plaxis_Soil(filename) -> None:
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
    Plaxis_Soil_df = Format_Plaxis_Soil(Soil_df)
    return Plaxis_Soil_df


def Format_Plaxis_Soil(Soil_df) -> None:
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
    Dummy_Row = Soil_df.iloc[-1]
    Soil_df.loc[len(Soil_df)] = Dummy_Row
    Soil_df = Soil_df.iloc[::2, :]
    Soil_df = Soil_df.ffill()    #Deprecated: Soil_df = Soil_df.fillna(method="ffill")
    return Soil_df


def Get_Plaxis_Foundation(filename) -> None:
    Plaxis_Foundation_df = pd.read_excel(
        filename, header=[0, 1], dtype={"Width": float, "Skirt Depth": float}
    )
    return Plaxis_Foundation_df


def Plaxis_Create_Soils(Plaxis_Soil_df, g_i) -> None:
    Soil_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        if (
            Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Drained"
            or Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained A"
            and Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Mohr-Coulomb"
        ):
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer],
                    "phi",
                    Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                    "psi",
                    Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif (
            Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained B"
            and Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Mohr-Coulomb"
        ):
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif (
            Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained C"
            and Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Mohr-Coulomb"
        ):
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nuU",
                    0.495,
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Model"].iloc[Layer, 0] == "NGI-ADP":
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GURsUARatio",
                    Plaxis_Soil_df["G/su"].iloc[Layer],
                    "nuU",
                    0.495,
                    "sUARef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                    "sUAInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "sUPsUARatio",
                    Plaxis_Soil_df["su-E/su-C"].iloc[Layer, 0],
                    "sUDSSsUARatio",
                    Plaxis_Soil_df["su-DSS/su-C"].iloc[Layer, 0],
                    "gammaFC",
                    Plaxis_Soil_df["γfC"].iloc[Layer, 0],
                    "gammaFE",
                    Plaxis_Soil_df["γfE"].iloc[Layer, 0],
                    "gammaFDSS",
                    Plaxis_Soil_df["γfDSS"].iloc[Layer, 0],
                    "tau0sUARatio",
                    Plaxis_Soil_df["τ0/su-A"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Model"].iloc[Layer, 0] == "UDCAM-S":
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GMaxtauCRatio",
                    Plaxis_Soil_df["G/su"].iloc[Layer],
                    "nuU",
                    0.495,
                    "tauCRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                    "tauCInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "tauEtauCRatio",
                    Plaxis_Soil_df["su-E/su-C"].iloc[Layer, 0],
                    "tauDSStauCRatio",
                    Plaxis_Soil_df["su-DSS/su-C"].iloc[Layer, 0],
                    "gammaFC",
                    Plaxis_Soil_df["γfC"].iloc[Layer, 0],
                    "gammaFE",
                    Plaxis_Soil_df["γfE"].iloc[Layer, 0],
                    "gammaFDSS",
                    Plaxis_Soil_df["γfDSS"].iloc[Layer, 0],
                    "tau0sUARatio",
                    Plaxis_Soil_df["τ0/su-A"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif (
            Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Linear Elastic"
            and Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained A"
        ):
            Soil_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
    return Soil_Material


def Plaxis_Create_Plug(Plaxis_Soil_df, g_i) -> None:
    Plug_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        if (
            Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Drained"
            or Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained A"
            and Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Mohr-Coulomb"
        ):
            Plug_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Plug_Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0] * 100,
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "phi",
                    Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                    "psi",
                    Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif (
            Plaxis_Soil_df["Drainage"].iloc[Layer, 0] == "Undrained C"
            and Plaxis_Soil_df["Model"].iloc[Layer, 0] == "Mohr-Coulomb"
        ):
            Plug_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Plug_Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0] * 100,
                    "nuU",
                    0.495,
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Model"].iloc[Layer, 0] == "NGI-ADP":
            Plug_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Plug_Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GURsUARatio",
                    Plaxis_Soil_df["G/su"].iloc[Layer] * 100,
                    "nuU",
                    0.495,
                    "sUARef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "sUAInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "sUPsUARatio",
                    Plaxis_Soil_df["su-E/su-C"].iloc[Layer, 0],
                    "sUDSSsUARatio",
                    Plaxis_Soil_df["su-DSS/su-C"].iloc[Layer, 0],
                    "gammaFC",
                    Plaxis_Soil_df["γfC"].iloc[Layer, 0],
                    "gammaFE",
                    Plaxis_Soil_df["γfE"].iloc[Layer, 0],
                    "gammaFDSS",
                    Plaxis_Soil_df["γfDSS"].iloc[Layer, 0],
                    "tau0sUARatio",
                    Plaxis_Soil_df["τ0/su-A"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Model"].iloc[Layer, 0] == "UDCAM-S":
            Plug_Material.append(
                g_i.soilmat(
                    "Identification",
                    "Plug_Layer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GMaxtauCRatio",
                    Plaxis_Soil_df["G/su"].iloc[Layer] * 100,
                    "nuU",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "tauCRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "tauCInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "tauEtauCRatio",
                    Plaxis_Soil_df["su-E/su-C"].iloc[Layer, 0],
                    "tauDSStauCRatio",
                    Plaxis_Soil_df["su-DSS/su-C"].iloc[Layer, 0],
                    "gammaFC",
                    Plaxis_Soil_df["γfC"].iloc[Layer, 0],
                    "gammaFE",
                    Plaxis_Soil_df["γfE"].iloc[Layer, 0],
                    "gammaFDSS",
                    Plaxis_Soil_df["γfDSS"].iloc[Layer, 0],
                    "tau0sUARatio",
                    Plaxis_Soil_df["τ0/su-A"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
    return Plug_Material


def Plaxis_Create_Interface(Plaxis_Soil_df, g_i) -> None:
    Interface_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        if (
            Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Drained"
            or Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained A"
        ):
            Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "InterfaceLayer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "phi",
                    Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                    "psi",
                    Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained C":
            Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "InterfaceLayer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nuU",
                    0.495,
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
    return Interface_Material


def Plaxis_Create_Rigid_Interface(Plaxis_Soil_df, g_i) -> None:
    Rigid_Interface_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        if (
            Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Drained"
            or Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained A"
        ):
            Rigid_Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "InterfaceLayerTension_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0] * 100,
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "phi",
                    Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                    "psi",
                    Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                    "TensionCutOff",
                    False,
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained C":
            Rigid_Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "InterfaceLayerTension_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0] * 100,
                    "nuU",
                    0.495,
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer] * 100,
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0] * 100,
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer] * 100,
                    "TensionCutOff",
                    False,
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
    return Rigid_Interface_Material


def Plaxis_Create_SHANSEP(Plaxis_Soil_df, g_i) -> None:
    SHANSEP_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        SHANSEP_Material.append(
            g_i.soilmat(
                "Identification",
                "shansep Layer_" + str(Layer + 1),
                "SoilModel",
                "User-defined",
                "DllFile",
                "shansep64.dll",
                "ModelInDll",
                "MC Shansep",
                "DrainageType",
                "Undrained A",
                "gammasat",
                Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                "gammaUnsat",
                Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                "User1",
                Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                "User2",
                Plaxis_Soil_df["SHANSEP v"].iloc[Layer, 0],
                "User7",
                Plaxis_Soil_df["SHANSEP Alpha"].iloc[Layer, 0],
                "User8",
                Plaxis_Soil_df["SHANSEP m"].iloc[Layer, 0],
                "User9",
                Plaxis_Soil_df["SHANSEP G/su"].iloc[Layer, 0],
                "EoedInter",
                Plaxis_Soil_df["Gref"].iloc[Layer, 0]
                * (1 - Plaxis_Soil_df["SHANSEP v"].iloc[Layer, 0])
                / (
                    (1 + Plaxis_Soil_df["SHANSEP v"].iloc[Layer, 0])
                    * (1 - 2 * Plaxis_Soil_df["SHANSEP v"].iloc[Layer, 0])
                )
                * (2 * (1 + Plaxis_Soil_df["SHANSEP v"].iloc[Layer, 0])),
                "CInter",
                1,
            )
        )
    return SHANSEP_Material


def Plaxis_Create_MC_GRID(Plaxis_Soil_df, g_i) -> None:
    GRID_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        GRID_Material.append(
            g_i.soilmat(
                "Identification",
                "GRID Layer_" + str(Layer + 1),
                "SoilModel",
                "User-defined",
                "DllFile",
                "mcgrid64.dll",
                "ModelInDll",
                "MC",
                "DrainageType",
                "Undrained A",
                "gammasat",
                Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                "gammaUnsat",
                Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                "User1",
                Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                "User2",
                0.495,
                "User3",
                Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
                "User4",
                Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                "User5",
                Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                "EoedInter",
                Plaxis_Soil_df["Gref"].iloc[Layer, 0]
                * (1 - Plaxis_Soil_df["ν"].iloc[Layer, 0])
                / (
                    (1 + Plaxis_Soil_df["ν"].iloc[Layer, 0])
                    * (1 - 2 * Plaxis_Soil_df["ν"].iloc[Layer, 0])
                )
                * (2 * (1 + Plaxis_Soil_df["ν"].iloc[Layer, 0])),
                "CInter",
                Plaxis_Soil_df["su-ss"].iloc[Layer, 0],
            )
        )
    return GRID_Material


def Plaxis_Create_Elastic_UndrainedA(Plaxis_Soil_df, g_i) -> None:
    Elastic_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        Elastic_Material.append(
            g_i.soilmat(
                "Identification",
                "Elastic Layer_" + str(Layer + 1),
                "SoilModel",
                "Linear Elastic",
                "DrainageType",
                "Undrained A",
                "gammasat",
                Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                "gammaUnsat",
                Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                "GRef",
                Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                "nu",
                Plaxis_Soil_df["ν"].iloc[Layer, 0],
                "EInc",
                Plaxis_Soil_df["E-inc"].iloc[Layer],
                "VerticalRef",
                -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                "K0Determination",
                "manual",
                "K0Primary",
                Plaxis_Soil_df["K0"].iloc[Layer, 0],
            )
        )
    return Elastic_Material


def Plaxis_Create_Permeable_Interface(Plaxis_Soil_df, Found_Perm, g_i) -> None:
    Interface_Material = []
    for Layer in range(len(Plaxis_Soil_df["Layer"]) - 1):
        if (
            Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Drained"
            or Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained A"
        ):
            Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "PermeableInterfaceLayer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammasat",
                    Plaxis_Soil_df["γsat"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nu",
                    Plaxis_Soil_df["ν"].iloc[Layer, 0],
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "phi",
                    Plaxis_Soil_df["φ'"].iloc[Layer, 0],
                    "psi",
                    Plaxis_Soil_df["ψ'"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "CrossPermeability",
                    "Semi-permeable",
                    "HydraulicResistance",
                    Plaxis_Soil_df["Permeability-y"].iloc[Layer, 0] * (1 - Found_Perm),
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
        elif Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0] == "Undrained C":
            Interface_Material.append(
                g_i.soilmat(
                    "Identification",
                    "PermeableInterfaceLayer_" + str(Layer + 1),
                    "SoilModel",
                    Plaxis_Soil_df["Interface Model"].iloc[Layer, 0],
                    "DrainageType",
                    Plaxis_Soil_df["Interface Drainage"].iloc[Layer, 0],
                    "gammaUnsat",
                    Plaxis_Soil_df["γunsat"].iloc[Layer, 0],
                    "GRef",
                    Plaxis_Soil_df["Gref"].iloc[Layer, 0],
                    "nuU",
                    0.495,
                    "EInc",
                    Plaxis_Soil_df["E-inc"].iloc[Layer],
                    "VerticalRef",
                    -Plaxis_Soil_df["Depth"].iloc[Layer, 0],
                    "cRef",
                    Plaxis_Soil_df["su-ss"].iloc[Layer, 0]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "cInc",
                    Plaxis_Soil_df["su-ss-inc"].iloc[Layer]
                    * Plaxis_Soil_df["Rinter"].iloc[Layer, 0],
                    "TensionCutOff",
                    Plaxis_Soil_df["Tension Cutoff"].iloc[Layer, 0],
                    "CrossPermeability",
                    "Semi-permeable",
                    "HydraulicResistance",
                    Plaxis_Soil_df["Permeability-y"].iloc[Layer, 0] * (1 - Found_Perm),
                    "K0Determination",
                    "manual",
                    "K0Primary",
                    Plaxis_Soil_df["K0"].iloc[Layer, 0],
                )
            )
    return Interface_Material
