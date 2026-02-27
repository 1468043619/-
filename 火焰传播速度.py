import cantera as ct
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import logging
import os
import re
import subprocess
import math
import seaborn as sns
import sys

# ======================
# 控制台 UTF-8 支持
# ======================
sys.stdout.reconfigure(encoding='utf-8')

# ======================
# 日志配置
# ======================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("batch_simulation.log", mode='w', encoding='utf-8'),
        logging.StreamHandler(sys.stdout)
    ]
)

plt.rcParams['figure.constrained_layout.use'] = True

# ======================
# 全局路径与文件设置
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\掺氢比电压0"
MECH_FILE = r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
INPUT_FILENAME = "finalOutputFile.csv"

# ==================================================
# 辅助函数
# ==================================================
def merge_excited_species(df):
    merged = {}
    for col in df.columns:
        if col == 'O(1D)':
            merged.setdefault('OX', 0.0)
            merged['OX'] += df[col].iloc[0]
        else:
            m = re.match(r"([A-Za-z0-9]+)\(v\d+\)", col)
            if m:
                base = m.group(1)
                merged.setdefault(base, 0.0)
                merged[base] += df[col].iloc[0]
            else:
                merged.setdefault(col, 0.0)
                merged[col] += df[col].iloc[0]
    return pd.DataFrame([merged])


def outlet_temperature(T0, k, cp, rho, mu, Q, L=0.05, r=0.006, T_env=300, f_Nu=0.5):
    D = 2 * r
    A = math.pi * r ** 2
    v = Q / A
    Re = rho * v * D / mu
    Pr = cp * mu / k
    Nu = 1.86 * (Re * Pr * D / L) ** (1 / 3)
    if (Re * Pr * D / L) ** (1 / 3) < 2:
        Nu = 3.66
    Nu *= f_Nu
    h = Nu * k / D
    m_dot = rho * Q
    Tout = T_env + (T0 - T_env) * math.exp(-h * (2 * math.pi * r) * L / (m_dot * cp))
    return Tout


def run_path_analysis(folder_path, gas, flame, element, name):
    dT_dx = np.gradient(flame.T, flame.flame.grid)
    idx = np.argmax(dT_dx)
    gas.TPY = flame.T[idx], flame.P, flame.Y[:, idx]
    diagram = ct.ReactionPathDiagram(gas, element)
    diagram.label_threshold = 0.01
    dot = os.path.join(folder_path, f"{name}.dot")
    png = os.path.join(folder_path, f"{name}.png")
    diagram.write_dot(dot)
    try:
        subprocess.run(['dot', '-Tpng', dot, '-o', png], check=True)
    except Exception:
        logging.warning("Graphviz 未配置，跳过路径图")


def run_rop_analysis(folder_path, gas, flame, target, global_result, cond):
    fwd, rev = flame.forward_rates_of_progress, flame.reverse_rates_of_progress
    grid = flame.flame.grid
    s_idx = gas.species_index(target)

    rop = np.zeros_like(fwd)
    for r in range(gas.n_reactions):
        nu = gas.product_stoich_coeff(s_idx, r) - gas.reactant_stoich_coeff(s_idx, r)
        rop[r, :] = nu * (fwd[r, :] - rev[r, :])

    rop_int = np.trapz(rop, grid, axis=1)
    idx = np.argsort(np.abs(rop_int))[::-1][:8]

    for i in idx:
        eq = gas.reaction_equations()[i]
        global_result.setdefault(eq, []).append((cond, rop_int[i]))


# ==================================================
# 单工况计算
# ==================================================
def run_simulation(folder_path, global_rop, flame_speed_list):

    input_file = os.path.join(folder_path, INPUT_FILENAME)
    data = merge_excited_species(pd.read_csv(input_file))

    T0 = data.get('T_gas(K)', pd.Series([290.0])).iloc[0]

    gas = ct.Solution(MECH_FILE)
    species = {k: data[k].iloc[0] for k in data.columns if k in gas.species_names}
    total = sum(species.values())
    species = {k: v / total for k, v in species.items()}

    Tin = outlet_temperature(
        T0, gas.thermal_conductivity, gas.cp_mass,
        gas.density, gas.viscosity, Q=1.6667e-4
    )

    gas.TPX = Tin, ct.one_atm, species
    flame = ct.FreeFlame(gas, width=0.014)
    flame.set_refine_criteria(ratio=2, slope=0.05, curve=0.1)

    try:
        flame.solve(loglevel=0, auto=True)
    except Exception:
        logging.error(f"🔥 求解失败: {folder_path}")
        return

    # ========= 火焰传播速度 =========
    Su = flame.velocity[0]
    cond = os.path.basename(folder_path)

    flame_speed_list.append({
        "Condition": cond,
        "Flame_speed_m_s": Su
    })

    logging.info(f"[OK] {cond} 火焰传播速度 = {Su:.4f} m/s")

    run_path_analysis(folder_path, gas, flame, 'N', 'NO_path')
    run_path_analysis(folder_path, gas, flame, 'O', 'OH_path')
    run_rop_analysis(folder_path, gas, flame, 'NO', global_rop, cond)


# ==================================================
# 主程序
# ==================================================
if __name__ == "__main__":

    global_ROP = {}
    flame_speed_all = []

    for name in os.listdir(BASE_DIR):
        path = os.path.join(BASE_DIR, name)
        if os.path.isdir(path) and os.path.exists(os.path.join(path, INPUT_FILENAME)):
            run_simulation(path, global_ROP, flame_speed_all)

    # ================== 火焰速度汇总 ==================
    df_speed = pd.DataFrame(flame_speed_all)

    df_speed["Pressure_bar"] = (
        df_speed["Condition"].str.extract(r"([\d\.]+)").astype(float)
    )
    df_speed = df_speed.sort_values("Pressure_bar")

    df_speed.to_csv(
        os.path.join(BASE_DIR, "flame_speed_summary.csv"),
        index=False
    )

