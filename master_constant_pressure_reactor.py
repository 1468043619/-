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

from master_1d_1029 import target_species

print("Cantera version:", ct.__version__)
print("Cantera path:", ct.__file__)

# ======================
# 全局配置
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同掺氢比2"
MECH_FILE = r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
INPUT_FILENAME = "finalOutputFile.csv"

# 需要生成 ROP CSV 的物种列表
TARGET_SPECIES_LIST = ["HO2"]
PLOT_ROP = True  # 是否绘制单工况 ROP 柱状图

# ======================
# 日志配置
# ======================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[logging.FileHandler("batch_simulation.log"), logging.StreamHandler()]
)

plt.rcParams['figure.constrained_layout.use'] = True


# ======================
# 数据预处理：把振动/激发态合并回基态（示例规则）
# ======================
def merge_excited_species(df):
    merged = {}
    for col in df.columns:
        # 特判 O(1D)->合并到 OX（示例）
        if col == 'O(1D)':
            merged.setdefault('OX', 0.0)
            merged['OX'] += df[col].iloc[0]
            continue

        # 匹配形如 SPEC(v1) 的激发态，合并为 SPEC
        m = re.match(r"^([A-Za-z0-9\+\-]+)\(v\d+\)$", col)
        if m:
            base_species = m.group(1)
            merged.setdefault(base_species, 0.0)
            merged[base_species] += df[col].iloc[0]
        else:
            # 正常物种直接累加（防止同名列）
            merged.setdefault(col, 0.0)
            merged[col] += df[col].iloc[0]
    return pd.DataFrame([merged])


# ======================
# 出口温度估算（经验式，保留你原函数结构）
# ======================
def outlet_temperature(T0, k, cp, rho, mu, Q, L=0.05, r=0.006, T_env=300, f_Nu=0.5):
    D = 2 * r
    A = math.pi * r**2
    v = Q / A
    Re = rho * v * D / mu
    Pr = cp * mu / k
    Nu = 1.86 * (Re * Pr * D / L)**(1/3)
    if (Re * Pr * D / L)**(1/3) < 2:
        Nu = 3.66
    Nu = f_Nu * Nu
    h = Nu * k / D
    m_dot = rho * Q
    Tout = T_env + (T0 - T_env) * math.exp(-h * (2 * math.pi * r) * L / (m_dot * cp))
    deltaT_max = 0.3 * (T0 - T_env)
    if (T0 - Tout) > deltaT_max:
        Tout = T0 - deltaT_max
    return Tout


# ======================
# 反应路径图生成（使用 Cantera ReactionPathDiagram）
# ======================
def run_path_analysis(folder_path, gas, flame, element='N', name='NO_path'):
    logging.info(f"开始 {element} 反应路径分析")
    try:
        dT_dx = np.gradient(flame.T, flame.flame.grid)
        index_max_grad = np.argmax(dT_dx)
        gas.TPY = flame.T[index_max_grad], flame.P, flame.Y[:, index_max_grad]
        diagram = ct.ReactionPathDiagram(gas, element)
        diagram.label_threshold = 0.01
        dot_path = os.path.join(folder_path, f"{name}.dot")
        png_path = os.path.join(folder_path, f"{name}.png")
        diagram.write_dot(dot_path)
        try:
            subprocess.run(['dot', '-Tpng', dot_path, '-o', png_path], check=True)
            logging.info(f"{element} 路径图已生成: {png_path}")
        except Exception as e:
            logging.error(f"生成 PNG 失败，请确认 dot 可用: {e}")
    except Exception as e:
        logging.error(f"反应路径分析失败: {e}")


# ======================
# ROP 分析函数（输出：所有反应的 CSV + top10 CSV；并在 CSV 中新增百分比列）
# ======================
def run_rop_analysis(folder_path, gas, flame, target_species, global_ROP_result, condition_name, plot=True):
    logging.info(f"开始 ROP 分析：目标物种 {target_species}")
    # 取 forward / reverse rates of progress（shape: n_reactions x n_points）
    forward_rates = flame.forward_rates_of_progress
    reverse_rates = flame.reverse_rates_of_progress
    n_reactions, n_points = forward_rates.shape
    grid = flame.flame.grid  # 网格位置（m）
    rop_contrib = np.zeros((n_reactions, n_points))
    try:
        s_idx = gas.species_index(target_species)
    except Exception as e:
        logging.error(f"目标物种 {target_species} 不在机理中: {e}")
        return

    # 逐反应计算该物种的净速率贡献：nu_net * (forward - reverse)
    for r in range(n_reactions):
        try:
            nu_prod = gas.product_stoich_coeff(s_idx, r)
            nu_reac = gas.reactant_stoich_coeff(s_idx, r)
        except Exception:
            # 一些旧版Cantera接口可能没有这两个函数；若报错保持为0
            nu_prod = 0.0
            nu_reac = 0.0
        nu_net = nu_prod - nu_reac
        net_rate_r = forward_rates[r, :] - reverse_rates[r, :]
        rop_contrib[r, :] = nu_net * net_rate_r

    # 对网格积分：积分结果单位与 Cantera 中 rates_of_progress 单位相关（保留原始计算方式）
    # 这里使用 trapz 对 rop_contrib 在空间上积分（单位示意：mol/m^2·s），并保留符号
    rop_integral = np.trapz(rop_contrib, grid, axis=1)  # integrated contribution per reaction (signed)

    # 计算总绝对贡献（用于归一化百分比）
    total_abs_all = np.sum(np.abs(rop_integral))
    if total_abs_all == 0:
        total_abs_all = 1e-20  # 防止除零

    # 构建包含所有反应的 DataFrame（全量输出）
    all_eqs = gas.reaction_equations()
    # 若反应数与方程数不匹配，截断或填充
    n_eqs = len(all_eqs)
    if n_eqs < n_reactions:
        all_eqs = all_eqs + [f"rxn_{i}" for i in range(n_eqs, n_reactions)]
    elif n_eqs > n_reactions:
        all_eqs = all_eqs[:n_reactions]

    df_all = pd.DataFrame({
        "Reaction": all_eqs,
        "ROP_integral (signed)": rop_integral,
        "Abs_ROP_integral": np.abs(rop_integral),
    })
    df_all["Percentage (%)"] = df_all["Abs_ROP_integral"] / total_abs_all * 100

    # 保存全量 CSV（按绝对贡献降序）
    df_all_sorted = df_all.sort_values(by="Abs_ROP_integral", ascending=False).reset_index(drop=True)
    all_csv_path = os.path.join(folder_path, f"{target_species}_ROP_integrated_all.csv")
    df_all_sorted.to_csv(all_csv_path, index=False)
    logging.info(f"{target_species} 全量 ROP CSV 已保存: {all_csv_path}")

    # 取 top10（按绝对值），用于绘图与单独输出
    top_n = 10
    top_df = df_all_sorted.head(top_n).copy()
    top_csv_path = os.path.join(folder_path, f"{target_species}_ROP_integrated_top{top_n}.csv")
    top_df.to_csv(top_csv_path, index=False)
    logging.info(f"{target_species} top{top_n} ROP CSV 已保存: {top_csv_path}")

    # 记录到全局结果字典（便于后续汇总）
    for _, row in top_df.iterrows():
        eq = row["Reaction"]
        val = row["ROP_integral (signed)"]
        if eq not in global_ROP_result:
            global_ROP_result[eq] = []
        global_ROP_result[eq].append((condition_name, float(val)))

    # 绘图（绘 top10，带正负显示）
    if plot:
        try:
            plt.figure(figsize=(10, 6))
            y = np.arange(len(top_df))
            vals = top_df["ROP_integral (signed)"].values[::-1]  # 反转使最大在上
            labels = top_df["Reaction"].values[::-1]
            plt.barh(y, vals)
            plt.yticks(y, labels)
            plt.xlabel("Integrated ROP Contribution (signed, units depend on Cantera rates)")
            plt.title(f"Top {top_n} Reactions Contributing to {target_species} ({condition_name})")
            plt.grid(True, axis='x')
            plt.tight_layout()
            png_path = os.path.join(folder_path, f"{target_species}_ROP_integrated_bar_top{top_n}.png")
            plt.savefig(png_path)
            plt.close()
            logging.info(f"{target_species} 单工况 ROP 图已保存: {png_path}")
        except Exception as e:
            logging.error(f"绘制 ROP 图失败: {e}")


# ======================
# 主模拟流程
# ======================
def run_simulation(folder_path, global_ROP_result, target_species_list, plot_rop=True):
    logging.info(f"开始处理文件夹: {folder_path}")
    input_file = os.path.join(folder_path, INPUT_FILENAME)
    try:
        data = pd.read_csv(input_file)
        logging.info(f"成功读取输入文件: {input_file}")
        data = merge_excited_species(data)
    except Exception as e:
        logging.error(f"读取输入文件失败: {e}")
        return

    # 获取初始温度（若无则用默认）
    try:
        To = float(data['T_gas(K)'].iloc[0])
        if not 100 < To < 5000:
            logging.warning(f"温度 {To} K 超出合理范围 (100-5000K)，已使用默认值 290 K")
            To = 290
    except Exception:
        To = 290
        logging.warning("未找到温度列 'T_gas(K)' 或解析失败，使用默认值 290 K")

    # 加载机制
    gas = ct.Solution(MECH_FILE)

    # 只保留在机理里存在且数值非零的物种列
    valid_species = [spec for spec in data.columns if spec in gas.species_names and data[spec].sum() > 1e-10]
    if len(valid_species) == 0:
        logging.error("没有在机理中找到有效的输入物种，跳过该工况")
        return
    data = data[valid_species]

    total = data.iloc[0].sum()
    fuel_comp = {s: data[s].iloc[0] / total for s in valid_species}

    # 估算出口/入火焰温度
    try:
        k = gas.thermal_conductivity
        cp = gas.cp_mass
        rho = gas.density
        mu = gas.viscosity
    except Exception:
        # 若某些属性不可用，给出合理默认或用标称值，避免报错
        k = 0.025
        cp = 1000.0
        rho = 1.2
        mu = 1.8e-5
        logging.warning("无法从 gas 获取某些热物性，使用默认近似值")

    Q = 1.6667e-4
    Tin = outlet_temperature(To, k, cp, rho, mu, Q)
    logging.info(f"进火焰温度: {Tin:.2f} K")

    Po = ct.one_atm
    width = 0.014
    gas.TPX = Tin, Po, fuel_comp

    # 建立自由火焰（1D）
    flame = ct.FreeFlame(gas, width=width)
    flame.set_refine_criteria(ratio=2, slope=0.05, curve=0.1)

    try:
        flame.solve(loglevel=1, auto=True)
        logging.info(f"火焰计算完成，火焰速度 = {flame.velocity[0]:.4f} m/s")
    except Exception as e:
        logging.error(f"火焰模拟失败: {e}")
        return

    profile = flame.to_array()

    # 输出物种分布 CSV（注意：这里只输出你在 TARGET_SPECIES_LIST 中关心的物种）
    output_data = {"Position (cm)": np.array(profile.grid * 100).flatten(), "Temperature (K)": profile.T.flatten()}
    for species in target_species_list:
        if species in gas.species_names:
            try:
                output_data[species] = np.array(profile(species).X).flatten()
            except Exception:
                # 兼容不同 Cantera 版本的 profile API
                try:
                    output_data[species] = np.array(profile.species(species)).flatten()
                except Exception:
                    logging.warning(f"无法从 profile 中提取物种 {species}")
    output_df = pd.DataFrame(output_data)
    species_csv_path = os.path.join(folder_path, "flame_species_profile.csv")
    output_df.to_csv(species_csv_path, index=False)
    logging.info(f"物种分布 CSV 已保存: {species_csv_path}")

    # 路径图
    run_path_analysis(folder_path, gas, flame, element='N', name='NO_path')
    run_path_analysis(folder_path, gas, flame, element='O', name='OH_path')

    # ROP分析（产生全量 CSV + top10 CSV + top10 图）
    condition_name = os.path.basename(folder_path)
    for ts in target_species_list:
        run_rop_analysis(folder_path, gas, flame, ts, global_ROP_result, condition_name, plot=plot_rop)


# ======================
# 主程序入口
# ======================
if __name__ == "__main__":
    logging.info("开始批量模拟任务")
    global_ROP_result = {}

    for folder_name in os.listdir(BASE_DIR):
        folder_path = os.path.join(BASE_DIR, folder_name)
        if os.path.isdir(folder_path) and os.path.exists(os.path.join(folder_path, INPUT_FILENAME)):
            run_simulation(folder_path, global_ROP_result, TARGET_SPECIES_LIST, plot_rop=PLOT_ROP)
        else:
            logging.warning(f"跳过 {folder_name}，缺少输入文件 {INPUT_FILENAME}")

    # 可选：把 global_ROP_result 汇总输出成 CSV（比如各工况下 top反应的值），下面是一个简单示例
    try:
        summary_rows = []
        for rxn, vals in global_ROP_result.items():
            for cond_name, v in vals:
                summary_rows.append({"Reaction": rxn, "Condition": cond_name, "Value": v})
        if summary_rows:
            summary_df = pd.DataFrame(summary_rows)
            summary_df.to_csv(os.path.join(BASE_DIR, "global_ROP_summary.csv"), index=False)
            logging.info("global_ROP_summary.csv 已保存")
    except Exception as e:
        logging.error(f"保存 global_ROP_summary 失败: {e}")

    logging.info("批量模拟任务完成")
