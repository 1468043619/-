import os
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import logging
import numpy as np
import re

# ==================================================
# 统一风格（字体统一放大）
# ==================================================
sns.set_theme(
    style="ticks",
    context="paper",
    font_scale=2.4  # 🔥 这里控制整体字体大小（推荐2.0）
)

plt.rcParams.update({
    "figure.constrained_layout.use": True,

    "font.family": "Times New Roman",
    "font.serif": ["Times New Roman"],

    "mathtext.fontset": "stix",
    "mathtext.rm": "Times New Roman",
    "mathtext.it": "Times New Roman:italic",
    "mathtext.bf": "Times New Roman:bold",

    "axes.unicode_minus": False,

    "pdf.fonttype": 42,
    "ps.fonttype": 42,
})

# ==================================================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力2"
CSV_NAME = "sensitivity_NO.csv"

logging.basicConfig(level=logging.INFO,
                    format='%(asctime)s - %(levelname)s - %(message)s')

# ==================================================
# O(1D) 正确显示
# ==================================================
def format_reaction_equation(eq_str):

    eq_str = re.sub(r'([A-Za-z]+)(\d+)', r'\1_{\2}', eq_str)

    eq_str = re.sub(r'([A-Za-z])\((\d+)([A-Za-z])\)',
                    r'\1(^{\2}\3)', eq_str)

    return r"$\mathrm{" + eq_str + "}$"

# ==================================================
# 工况排序
# ==================================================
def extract_pressure(s):
    try:
        num = re.findall(r"[\d.]+", s)[0]
        return float(num)
    except:
        return float("inf")

# ==================================================
# 数据读取
# ==================================================
plasma_dict = {}
oxidation_dict = {}

for folder_name in os.listdir(BASE_DIR):

    folder_path = os.path.join(BASE_DIR, folder_name)
    file_path = os.path.join(folder_path, CSV_NAME)

    if os.path.exists(file_path):

        df = pd.read_csv(file_path)[["reaction", "sensitivity"]]

        df_plasma = df[
            df["reaction"].str.contains("=>") &
            ~df["reaction"].str.contains("<=>")
        ]

        df_oxid = df[df["reaction"].str.contains("<=>")]

        df_plasma_top10 = df_plasma.loc[
            df_plasma["sensitivity"].abs()
            .sort_values(ascending=False)
            .index[:10]
        ]

        df_oxid_top10 = df_oxid.loc[
            df_oxid["sensitivity"].abs()
            .sort_values(ascending=False)
            .index[:10]
        ]

        plasma_dict[folder_name] = df_plasma_top10.set_index("reaction")["sensitivity"]
        oxidation_dict[folder_name] = df_oxid_top10.set_index("reaction")["sensitivity"]

        logging.info(f"读取 {file_path}")


# ==================================================
# 画图函数（字体统一版）
# ==================================================
def plot_sensitivity_signed(data_dict, title, save_name, top_N=8):

    if not data_dict:
        logging.warning(f"{title} 没有数据")
        return

    df = pd.DataFrame(data_dict)

    # 工况排序
    df = df.reindex(sorted(df.columns, key=extract_pressure), axis=1)

    mean_abs = df.abs().mean(axis=1).sort_values(ascending=False)
    top_rxns = mean_abs.index[:top_N]

    df = df.loc[top_rxns].iloc[::-1]

    df = df.rename_axis("reaction").reset_index()

    df_long = df.melt(
        id_vars="reaction",
        var_name="Condition",
        value_name="Sensitivity"
    )

    df_long["reaction"] = df_long["reaction"].apply(format_reaction_equation)

    # ===============================
    # 画图
    # ===============================
    plt.figure(figsize=(12, 8))

    palette = sns.color_palette("deep", n_colors=len(df.columns))

    ax = sns.barplot(
        data=df_long,
        y="reaction",
        x="Sensitivity",
        hue="Condition",
        orient="h",
        palette=palette,
        edgecolor="none",
        alpha=0.9
    )

    plt.xscale("symlog", linthresh=1e-4)

    plt.axvline(0, color="black", linewidth=1)

    plt.grid(axis="x", linestyle="--", linewidth=0.6, alpha=0.45)

    sns.despine(top=True, right=True)

    # ===============================
    # 注意：全部删掉 fontsize
    # ===============================
    plt.xlabel("Sensitivity (symlog)")
    plt.ylabel("Reaction")
    plt.title(title)

    plt.legend(
        title="Condition",
        bbox_to_anchor=(1.02, 1),
        loc="upper left",
        frameon=False
    )

    plt.tight_layout()

    out_path = os.path.join(BASE_DIR, save_name)
    plt.savefig(out_path, dpi=600, bbox_inches="tight")
    plt.show()

    logging.info(f"图已保存: {out_path}")


# ==================================================
# 执行
# ==================================================
plot_sensitivity_signed(
    plasma_dict,
    "NO Sensitivity - Plasma Reactions",
    "NO_sensitivity_plasma_signedlog.png",
    top_N=8
)

plot_sensitivity_signed(
    oxidation_dict,
    "NO Sensitivity - Oxidation Reactions",
    "NO_sensitivity_oxidation_signedlog.png",
    top_N=8
)