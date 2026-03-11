import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import re
import logging
import numpy as np

# ==============================
# ① 设置绘图风格与字体
# ==============================
sns.set_theme(style="ticks", context="paper")
plt.rcParams.update({
    "figure.constrained_layout.use": True,
    "font.family": "Times New Roman",
    "mathtext.fontset": "stix",
    "font.size": 18,
    "axes.labelsize": 18,
    "xtick.labelsize": 18,
    "ytick.labelsize": 18,
    "legend.fontsize": 16,
    "axes.unicode_minus": False,
})

# ==============================
# ② 路径与目标设置
# ==============================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\新建文件夹"
TARGET_SPECIES = "OH"  # 对应 CSV 里的列名
# 现在的统一文件名
ROP_CSV_NAME = "ROP_result.csv"

# 日志
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')


# 反应式 LaTeX 格式化
def format_reaction_equation(eq_str):
    if not isinstance(eq_str, str): return eq_str
    eq_str = re.sub(r'([A-Za-z]+)(\d+)', r'\1_{\2}', eq_str)
    eq_str = re.sub(r'([A-Za-z])\((\d+)([A-Za-z])\)', r'\1(^{\2}\3)', eq_str)
    return r"$\mathrm{" + eq_str + "}$"


# ==============================
# ③ 收集所有 ROP 数据
# ==============================
global_ROP_result = {}
all_conditions = []

# 获取所有子文件夹并排序（保证绘图顺序）
folders = sorted([f for f in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, f))])

for folder_name in folders:
    folder_path = os.path.join(BASE_DIR, folder_name)
    rop_csv_path = os.path.join(folder_path, ROP_CSV_NAME)

    if os.path.exists(rop_csv_path):
        # 读取 CSV
        df = pd.read_csv(rop_csv_path)

        # 检查必要的列是否存在
        if "Reaction" not in df.columns or TARGET_SPECIES not in df.columns:
            logging.warning(f"文件 {rop_csv_path} 中缺少 'Reaction' 或 '{TARGET_SPECIES}' 列")
            continue

        all_conditions.append(folder_name)

        for _, row in df.iterrows():
            eq = row["Reaction"]
            # 获取目标种族（如 H2）在那一行的 ROP 值
            rop_val = row[TARGET_SPECIES]

            if eq not in global_ROP_result:
                global_ROP_result[eq] = {}

            # 记录该工况下的值
            global_ROP_result[eq][folder_name] = rop_val

        logging.info(f"成功读取: {folder_name}")
    else:
        logging.warning(f"未找到文件: {rop_csv_path}")

# ==============================
# ④ 数据筛选与排序
# ==============================
if global_ROP_result:
    # 计算每条反应在所有工况下的平均绝对值，用于筛选前10
    reaction_importance = {}
    for rxn, cond_dict in global_ROP_result.items():
        vals = list(cond_dict.values())
        reaction_importance[rxn] = np.mean([abs(v) for v in vals])

    # 选出最重要的前10条
    top_rxns = sorted(reaction_importance, key=reaction_importance.get, reverse=True)[:10]

    # 构造绘图 DataFrame
    plot_data = []
    for rxn in top_rxns:
        for cond in all_conditions:
            val = global_ROP_result[rxn].get(cond, 0.0)
            plot_data.append({
                "Reaction": rxn,
                "Condition": cond,
                "ROP": val
            })

    df_plot = pd.DataFrame(plot_data)

    # 反应式美化
    df_plot['Formatted_Reaction'] = df_plot['Reaction'].apply(format_reaction_equation)

    # 排序：让平均绝对值大的排在图表上方（或根据需求调整）
    # 这里通过转换 Categorical 来控制 y 轴顺序
    rank = df_plot.groupby('Formatted_Reaction')['ROP'].apply(lambda x: x.abs().mean()).sort_values().index
    df_plot['Formatted_Reaction'] = pd.Categorical(df_plot['Formatted_Reaction'], categories=rank, ordered=True)

    # ==============================
    # ⑤ 开始画图
    # ==============================
    plt.figure(figsize=(14, 8))

    ax = sns.barplot(
        data=df_plot,
        y='Formatted_Reaction',
        x='ROP',
        hue='Condition',
        orient='h',
        edgecolor="black",
        linewidth=0.5
    )

    plt.axvline(0, color='black', linewidth=1.2)
    plt.grid(axis="x", linestyle="--", alpha=0.4)
    sns.despine()

    plt.xlabel(f"Net Production Rate of {TARGET_SPECIES} (kmol m$^{{-3}}$ s$^{{-1}}$)")
    plt.ylabel("Key Reactions")
    plt.title(f"Top 10 Reactions Contribution to {TARGET_SPECIES}")

    plt.legend(title="Condition", bbox_to_anchor=(1.02, 1), loc="upper left")
    plt.tight_layout()

    # 保存
    save_name = f"{TARGET_SPECIES}_Contribution_Comparison.png"
    plt.savefig(os.path.join(BASE_DIR, save_name), dpi=600)
    plt.show()

    logging.info(f"分析完成，图表已保存至 BASE_DIR")
else:
    logging.error("没有找到有效数据，请检查 TARGET_SPECIES 是否与 CSV 列名完全一致。")