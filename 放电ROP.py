import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re
import logging
import numpy as np

# ==============================
# ① 先设置 seaborn（必须最前）
# ==============================
sns.set_theme(style="ticks", context="paper")

# ==============================
# ② 再统一 matplotlib 字体
# ==============================
plt.rcParams.update({
    "figure.constrained_layout.use": True,

    "font.family": "Times New Roman",
    "font.serif": ["Times New Roman"],

    "mathtext.fontset": "stix",
    "mathtext.rm": "Times New Roman",
    "mathtext.it": "Times New Roman:italic",
    "mathtext.bf": "Times New Roman:bold",

    "axes.unicode_minus": False,

    "font.size": 18,
    "axes.titlesize": 18,
    "axes.labelsize": 18,
    "xtick.labelsize": 18,
    "ytick.labelsize": 18,
    "legend.fontsize": 18,

    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# ==============================
# 路径设置
# ==============================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力2"
TARGET_SPECIES = "N2D"
ROP_CSV_NAME = f"{TARGET_SPECIES}_rop.csv"

# ==============================
# 日志
# ==============================
logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# ==============================
# 反应式格式化（修正版）
# ==============================
def format_reaction_equation(eq_str):

    # NH3 → NH_3
    eq_str = re.sub(r'([A-Za-z]+)(\d+)', r'\1_{\2}', eq_str)

    # O(1D) → O(^{1}D)
    eq_str = re.sub(r'([A-Za-z])\((\d+)([A-Za-z])\)',
                    r'\1(^{\2}\3)', eq_str)

    return r"$\mathrm{" + eq_str + "}$"

# ==============================
# 工况排序函数（适用于 0.2bar）
# ==============================
def extract_pressure(s):
    try:
        number = re.findall(r"[\d.]+", s)[0]
        return float(number)
    except:
        return float("inf")

# ==============================
# 收集所有 ROP 数据
# ==============================
global_ROP_result = {}

for folder_name in os.listdir(BASE_DIR):
    folder_path = os.path.join(BASE_DIR, folder_name)

    if os.path.isdir(folder_path):
        rop_csv_path = os.path.join(folder_path, ROP_CSV_NAME)

        if os.path.exists(rop_csv_path):
            df = pd.read_csv(rop_csv_path)

            for _, row in df.iterrows():
                eq = row["Reaction"]
                rop_val = row["Integrated_ROP"]

                if eq not in global_ROP_result:
                    global_ROP_result[eq] = []

                global_ROP_result[eq].append((folder_name, rop_val))

            logging.info(f"读取 {rop_csv_path}")
        else:
            logging.warning(f"未找到文件: {rop_csv_path}")

# ==============================
# 数据处理 + 绘图
# ==============================
if global_ROP_result:

    # 选平均绝对值最大的前10条反应
    reaction_mean_abs = {
        rxn: np.mean([abs(val) for _, val in entries])
        for rxn, entries in global_ROP_result.items()
    }

    top_rxns = sorted(reaction_mean_abs,
                      key=reaction_mean_abs.get,
                      reverse=True)[:10]

    # 收集所有工况
    all_conditions = set()
    for rxn in top_rxns:
        for cond, _ in global_ROP_result[rxn]:
            all_conditions.add(cond)

    # 正确排序 0.2bar 0.4bar ...
    all_conditions = sorted(all_conditions, key=extract_pressure)

    # 构造矩阵
    data = []
    for rxn in top_rxns:
        cond_dict = dict(global_ROP_result[rxn])
        values = [cond_dict.get(cond, 0.0) for cond in all_conditions]
        data.append(values)

    df_plot = pd.DataFrame(data,
                           index=top_rxns,
                           columns=all_conditions)

    # 小的在上，大的在下
    mean_abs_vals = df_plot.abs().mean(axis=1)
    sorted_rxns = mean_abs_vals.sort_values().index.tolist()
    df_plot = df_plot.loc[sorted_rxns]

    # 转为长格式
    df_long = df_plot.reset_index().melt(
        id_vars='index',
        var_name='Condition',
        value_name='ROP'
    ).rename(columns={'index': 'Reaction'})

    # 格式化反应式
    df_long['Reaction'] = df_long['Reaction'].apply(format_reaction_equation)

    # ==============================
    # 开始画图
    # ==============================
    plt.figure(figsize=(11, 8))

    ax = sns.barplot(
        data=df_long,
        y='Reaction',
        x='ROP',
        hue='Condition',
        orient='h',
        edgecolor="none",
        alpha=0.9
    )

    # 中轴线
    plt.axvline(0, color='black', linewidth=1)

    # 对称对数
    USE_LOG_X = True
    if USE_LOG_X:
        plt.xscale('symlog', linthresh=1e-11)

    # 网格
    plt.grid(axis="x", linestyle="--", linewidth=0.6, alpha=0.5)

    # 去边框
    sns.despine(top=True, right=True)

    plt.xlabel("Integrated ROP (kmol m$^{-3}$ s$^{-1}$)")
    plt.ylabel("Reaction")
    plt.title(r"Integrated ROP of Top 10 Reactions for $\mathrm{O(^{1}D)}$")

    # 图例
    plt.legend(
        title="Condition",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        frameon=False
    )

    plt.tight_layout()

    save_path = os.path.join(
        BASE_DIR,
        f"{TARGET_SPECIES}_ROP_integrated_comparison_top10_BAR_symlog.png"
    )

    plt.savefig(save_path, dpi=600, bbox_inches="tight")
    plt.show()

    logging.info(f"图已生成: {save_path}")

else:
    logging.warning("未找到任何 ROP 数据")