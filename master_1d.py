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
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\新建文件夹"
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
                base_species = m.group(1)
                merged.setdefault(base_species, 0.0)
                merged[base_species] += df[col].iloc[0]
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
    deltaT_max = 0.3 * (T0 - T_env)
    if (T0 - Tout) > deltaT_max:
        Tout = T0 - deltaT_max
    return Tout


def run_path_analysis(folder_path, gas, flame, element='N', name='NO_path'):
    logging.info(f"开始 {element} 反应路径分析")
    dT_dx = np.gradient(flame.T, flame.flame.grid)
    idx = np.argmax(dT_dx)
    gas.TPY = flame.T[idx], flame.P, flame.Y[:, idx]
    diagram = ct.ReactionPathDiagram(gas, element)
    diagram.label_threshold = 0.01
    dot_path = os.path.join(folder_path, f"{name}.dot")
    png_path = os.path.join(folder_path, f"{name}.png")
    diagram.write_dot(dot_path)
    try:
        subprocess.run(['dot', '-Tpng', dot_path, '-o', png_path], check=True)
        logging.info(f"{element} 路径图生成成功: {png_path}")
    except Exception as e:
        logging.error(f"生成 PNG 失败，请检查 Graphviz 安装: {e}")


def run_rop_analysis(folder_path, gas, flame, target_species, global_result, condition_name):
    logging.info(f"开始 ROP 分析：目标物种 {target_species}")
    fwd, rev = flame.forward_rates_of_progress, flame.reverse_rates_of_progress
    n_reactions, n_points = fwd.shape
    grid = flame.flame.grid
    rop_contrib = np.zeros((n_reactions, n_points))
    s_idx = gas.species_index(target_species)

    for r in range(n_reactions):
        nu_net = gas.product_stoich_coeff(s_idx, r) - gas.reactant_stoich_coeff(s_idx, r)
        rop_contrib[r, :] = nu_net * (fwd[r, :] - rev[r, :])

    rop_integral = np.trapz(rop_contrib * 1e3, grid, axis=1)
    top_idx = np.argsort(np.abs(rop_integral))[::-1][:10]
    top_eqs = [gas.reaction_equations()[i] for i in top_idx]
    top_vals = rop_integral[top_idx]

    for eq, val in zip(top_eqs, top_vals):
        logging.info(f"{eq:<60} {val:+.3e} mol/m3·s")
        global_result.setdefault(eq, []).append((condition_name, val))


    pd.DataFrame({
        "Reaction": top_eqs,
        "ROP_integral (mol/m3·s)": top_vals
    }).to_csv(os.path.join(folder_path, f"{target_species}_ROP_top10.csv"), index=False)


def format_reaction_equation(eq):
    """格式化反应式里的数字为 LaTeX 下标"""
    def repl(m):
        return f"$\\mathrm{{{m.group(1)}_{m.group(2)}}}$"
    return re.sub(r'([A-Za-z]+)(\d+)', repl, eq)


def run_simulation(folder_path, global_result):
    logging.info(f"▶ 开始处理: {folder_path}")
    input_file = os.path.join(folder_path, INPUT_FILENAME)

    try:
        data = pd.read_csv(input_file)
        data = merge_excited_species(data)
    except Exception as e:
        logging.error(f"❌ 无法读取输入文件: {e}")
        return

    T0 = data.get('T_gas(K)', pd.Series([290.0])).iloc[0]

    gas = ct.Solution(MECH_FILE)
    valid_species = [s for s in data.columns if s in gas.species_names]
    mole_fractions = {s: data[s].iloc[0] for s in valid_species}
    total = sum(mole_fractions.values())
    if total <= 0:
        logging.warning("输入摩尔分数总和为零！")
        return
    mole_fractions = {k: v / total for k, v in mole_fractions.items()}

    Q = 1.6667e-4
    Tin = outlet_temperature(T0, gas.thermal_conductivity, gas.cp_mass, gas.density, gas.viscosity, Q)
    gas.TPX = Tin, ct.one_atm, mole_fractions
    flame = ct.FreeFlame(gas, width=0.014)
    flame.set_refine_criteria(ratio=2, slope=0.05, curve=0.1)

    try:
        flame.solve(loglevel=1, auto=True)
        logging.info(f"[OK] 火焰求解完成，速度 = {flame.velocity[0]:.4f} m/s")
    except Exception as e:
        logging.error(f"🔥 求解失败: {e}")
        return

    grid = flame.flame.grid * 100
    df_out = pd.DataFrame({"Position (cm)": grid, "Temperature (K)": flame.T})
    for sp in ["NH3", "H2", "O2", "N2", "H2O", "NO", "NO2", "N2O", "NH2", "OH"]:
        if sp in gas.species_names:
            df_out[sp] = flame.X[gas.species_index(sp), :]
    df_out.to_csv(os.path.join(folder_path, "flame_species_profile.csv"), index=False)

    plt.figure()
    plt.plot(grid, flame.T)
    plt.xlabel("Distance [cm]")
    plt.ylabel("Temperature [K]")
    plt.savefig(os.path.join(folder_path, "temperature_profile.png"))
    plt.close()

    run_path_analysis(folder_path, gas, flame, 'N', 'NO_path')
    run_path_analysis(folder_path, gas, flame, 'O', 'OH_path')
    run_rop_analysis(folder_path, gas, flame, 'HNO', global_result, os.path.basename(folder_path))


# ==================================================
# 主程序入口
# ==================================================
if __name__ == "__main__":
    logging.info("🚀 开始批量模拟任务")
    global_ROP_result = {}

    for folder_name in os.listdir(BASE_DIR):
        folder_path = os.path.join(BASE_DIR, folder_name)
        if os.path.isdir(folder_path) and os.path.exists(os.path.join(folder_path, INPUT_FILENAME)):
            run_simulation(folder_path, global_ROP_result)
        else:
            logging.warning(f"跳过: {folder_name}")

    if not global_ROP_result:
        logging.warning("未获得任何 ROP 结果。")
    else:
        # ======= 构造跨工况 ROP 表 =======
        all_conditions = sorted(set(cond for v in global_ROP_result.values() for cond, _ in v))

        data = []
        reactions = []
        for rxn, vals in global_ROP_result.items():
            cond_dict = dict(vals)
            data.append([cond_dict.get(c, 0.0) for c in all_conditions])
            reactions.append(rxn)

        df_plot = pd.DataFrame(data, index=reactions, columns=all_conditions)

        # 转成长表
        df_long = df_plot.reset_index().melt(
            id_vars='index',
            var_name='Condition',
            value_name='ROP'
        )
        df_long.rename(columns={'index': 'Reaction'}, inplace=True)


        # ======= Reaction LaTeX 优化 =======
        def format_reaction_equation_strict(eq):
            def repl(m):
                return r"$\mathrm{%s_{%s}}$" % (m.group(1), m.group(2))

            return re.sub(r'([A-Za-z]+)(\d+)', repl, eq)


        # ======= 上小下大排序 =======
        reaction_order = (
            df_long.groupby('Reaction')['ROP']
            .mean()
            .abs()
            .sort_values()
        )
        df_long['sort_key'] = df_long['Reaction'].map(reaction_order)
        df_long_sorted = df_long.sort_values('sort_key', ascending=True)

        # LaTeX 化
        df_long_sorted['Reaction'] = df_long_sorted['Reaction'].apply(format_reaction_equation_strict)

        # 图例顺序
        condition_order = sorted(df_long_sorted['Condition'].unique())

        # ======== Matplotlib 样式设置（期刊风格，但保留默认颜色） ========
        plt.rcParams["font.family"] = "Times New Roman"
        plt.rcParams["mathtext.fontset"] = "cm"
        plt.rcParams["axes.linewidth"] = 1.2
        plt.rcParams["figure.dpi"] = 300
        sns.set_style("ticks")
        sns.set_context("talk", font_scale=0.9)
        sns.despine(top=True, right=True)
        # ... 前面的代码保持不变 ...

        if __name__ == "__main__":
            logging.info("🚀 开始批量模拟任务")
            global_ROP_result = {}

            for folder_name in os.listdir(BASE_DIR):
                folder_path = os.path.join(BASE_DIR, folder_name)
                if os.path.isdir(folder_path) and os.path.exists(os.path.join(folder_path, INPUT_FILENAME)):
                    run_simulation(folder_path, global_ROP_result)

            if global_ROP_result:
                # 将结果转换为 DataFrame 并保存，供绘图脚本使用
                all_data = []
                for rxn, vals in global_ROP_result.items():
                    for cond, rop_val in vals:
                        all_data.append({"Reaction": rxn, "Condition": cond, "ROP": rop_val})

                df_save = pd.DataFrame(all_data)
                save_path = os.path.join(BASE_DIR, "all_rop_data.csv")
                df_save.to_csv(save_path, index=False, encoding='utf-8-sig')
                logging.info(f"💾 计算完成，数据已导出至: {save_path}")
            else:
                logging.warning("未获得任何 ROP 结果。")

        # ======== 绘图 ========
        plt.figure(figsize=(12, 6))
        sns.barplot(
            data=df_long_sorted,
            y="Reaction",
            x="ROP",
            hue="Condition",
            hue_order=condition_order,
            orient="h",
            edgecolor="none",
            alpha=0.85,
            dodge=True,
        )

        plt.axvline(0, color="black", lw=1.0, alpha=0.8)

        plt.xlabel("Integrated ROP (mol/m³·s)", fontsize=16)
        plt.ylabel("", fontsize=14)
        plt.grid(axis="x", linestyle="--", linewidth=0.6, alpha=0.45)
        plt.legend(
            title="Condition",
            fontsize=12,
            title_fontsize=13,
            frameon=False,
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
        )

        plt.subplots_adjust(left=0.30)

        plt.tight_layout()
        plt.savefig(os.path.join(BASE_DIR, "ROP_integrated_comparison.png"), dpi=300)
        plt.show()

        logging.info("📊 跨工况 ROP 对比图生成完成！")

if global_ROP_result:
    # 1. 构造扁平化数据列表
    all_data = []
    for rxn, vals in global_ROP_result.items():
        for cond, rop_val in vals:
            all_data.append({
                "Reaction": rxn,
                "Condition": cond,
                "ROP_Integral": rop_val,
                # 也可以在这里加上绝对值，方便后续筛选主要反应
                "Abs_ROP": abs(rop_val)
            })

    # 2. 转换为 DataFrame
    df_save = pd.DataFrame(all_data)

    # 3. 排序（可选）：按反应强度从大到小排列
    df_save = df_save.sort_values(by="Abs_ROP", ascending=False)

    # 4. 保存为 CSV
    # 使用 utf-8-sig 编码是为了确保 Excel 打开时中文和特殊符号（如希腊字母）不乱码
    save_path = os.path.join(BASE_DIR, "detailed_rop_analysis.csv")
    df_save.to_csv(save_path, index=False, encoding='utf-8-sig')

    logging.info(f"💾 ROP 数据已成功保存至: {save_path}")

    # 5. 展示前几行预览
    print("\n--- ROP 数据保存预览 ---")
    print(df_save.head(10))
else:
    logging.warning("未发现 ROP 数据，无法保存文件。")