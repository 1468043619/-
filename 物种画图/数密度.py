import os
import re
import logging
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ========== 基本参数设置 ==========
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力"
CSV_MAIN = "output_H2NH3AIR.csv"  # 含 N_gas、NH3、H2、OH、NO 的主文件

SPECIES_LEFT = "NH3"  # 左轴：消耗量
SPECIES_RIGHT = "H2"  # 左轴：消耗量
SPECIES_NEW = "OH"    # 右轴：直接读取数密度
SPECIES_EXTRA = "NO"  # 右轴：直接读取数密度

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s"
)

# ========== 小工具函数 ==========
def extract_number(s: str) -> float:
    """提取字符串中的最后一个数字，例如 '0.25-0.7-12.5' -> 12.5"""
    nums = re.findall(r"[\d\.]+", s)
    return float(nums[-1]) if nums else float("inf")


def read_csv_full(csv_path: str):
    """读取整个 CSV 文件，返回 DataFrame"""
    with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
        first_line = f.readline()
        sep = "\t" if "\t" in first_line else ","
    df = pd.read_csv(csv_path, sep=sep)
    df.columns = df.columns.str.strip()
    return df


def read_first_last(df: pd.DataFrame):
    """返回 DataFrame 的第一行和最后一行"""
    df_first = df.head(1).copy()
    df_last = df.tail(1).copy()
    return df_first, df_last


# ========== 主循环 ==========
res_cons_left = []   # (condition, NH3 消耗数密度)
res_cons_right = []  # (condition, H2 消耗数密度)
res_val_new = []     # (condition, OH 数密度)
res_val_extra = []   # (condition, NO 数密度)

for folder_name in os.listdir(BASE_DIR):
    folder_path = os.path.join(BASE_DIR, folder_name)
    csv_main_path = os.path.join(folder_path, CSV_MAIN)

    if not os.path.isfile(csv_main_path):
        logging.warning(f"跳过（缺文件）: {folder_name}")
        continue

    try:
        df_main = read_csv_full(csv_main_path)
        df_first_main, df_last_main = read_first_last(df_main)

        if "N_gas(#/cm^3)" not in df_first_main.columns:
            logging.warning(f"{folder_name} 主文件缺失列 'N_gas(#/cm^3)'，已跳过该工况。")
            continue

        N_init_main = float(df_first_main["N_gas(#/cm^3)"].iloc[0])
        N_final_main = float(df_last_main["N_gas(#/cm^3)"].iloc[0])

        # === 计算 NH3、H2 的数密度消耗量 ===
        for sp, bucket in [(SPECIES_LEFT, res_cons_left), (SPECIES_RIGHT, res_cons_right)]:
            if sp in df_first_main.columns and sp in df_last_main.columns:
                n_init = float(df_first_main[sp].iloc[0])
                n_final = float(df_last_main[sp].iloc[0])
                x_init = n_init / N_init_main
                x_final = n_final / N_final_main
                cons_density = (x_init - x_final) * 1e6  # 单位：#/cm³
                bucket.append((folder_name, cons_density))
            else:
                logging.warning(f"{folder_name} 主文件缺少物种列：{sp}")

        # === 直接读取 OH & NO 的最终数密度 ===
        for sp, bucket in [(SPECIES_NEW, res_val_new), (SPECIES_EXTRA, res_val_extra)]:
            if sp in df_last_main.columns:
                n_val = float(pd.to_numeric(df_last_main[sp], errors='coerce').iloc[0])
                ppm_val = (n_val / N_final_main) * 1e6
                bucket.append((folder_name, ppm_val))
            else:
                logging.warning(f"{folder_name} 主文件缺少列：{sp}")
                bucket.append((folder_name, np.nan))

    except Exception as e:
        logging.exception(f"{folder_name} 处理失败：{e}")


# ========== 排序与统一横坐标 ==========
res_cons_left.sort(key=lambda x: extract_number(x[0]))
res_cons_right.sort(key=lambda x: extract_number(x[0]))
res_val_new.sort(key=lambda x: extract_number(x[0]))
res_val_extra.sort(key=lambda x: extract_number(x[0]))

all_conditions = sorted(
    set([c for c, _ in res_cons_left] +
        [c for c, _ in res_cons_right] +
        [c for c, _ in res_val_new] +
        [c for c, _ in res_val_extra]),
    key=extract_number
)

def align(series):
    d = dict(series)
    return [d.get(c, np.nan) for c in all_conditions]

values_left = align(res_cons_left)
values_right = align(res_cons_right)
values_new = align(res_val_new)
values_extra = align(res_val_extra)


# ========== 导出结果 ==========
df_out = pd.DataFrame({
    "Condition": all_conditions,
    f"{SPECIES_LEFT}_Consumption(#/cm³)": values_left,
    f"{SPECIES_RIGHT}_Consumption(#/cm³)": values_right,
    f"{SPECIES_NEW}_Density(#/cm³)": values_new,
    f"{SPECIES_EXTRA}_Density(#/cm³)": values_extra
})

csv_output_path = os.path.join(BASE_DIR, f"{SPECIES_LEFT}_{SPECIES_RIGHT}_{SPECIES_NEW}_{SPECIES_EXTRA}_summary.csv")
df_out.to_csv(csv_output_path, index=False)
logging.info(f"结果数据已保存到: {csv_output_path}")

# ================= 计算 NO / NH3 消耗比 =================
ratio_no_nh3 = []
for nh3, no in zip(values_left, values_extra):
    if nh3 == 0 or np.isnan(nh3):
        ratio_no_nh3.append(np.nan)
    else:
        ratio_no_nh3.append(no / nh3)

# # ========== 绘图 ==========
# ========== 三 Y 轴（左×2 + 右×1）综合绘图 ==========
plt.style.use('default')
from matplotlib import rcParams

rcParams["mathtext.fontset"] = "stix"
rcParams["mathtext.rm"] = "Times New Roman"
rcParams["mathtext.it"] = "Times New Roman:italic"
rcParams["mathtext.bf"] = "Times New Roman:bold"
rcParams["axes.titlesize"] = 18
rcParams["axes.labelsize"] = 16
rcParams["xtick.labelsize"] = 14
rcParams["ytick.labelsize"] = 14
rcParams["legend.fontsize"] = 14
rcParams["figure.titlesize"] = 18
fig, ax1 = plt.subplots(figsize=(10, 6))

# ---------------- 左轴 ①：NH3 / H2 消耗 ----------------
l1, = ax1.plot(all_conditions, values_left, 'o-', linewidth=2, markersize=7, label=r"$\mathrm{NH_3}$")
l2, = ax1.plot(all_conditions, values_right, 's-', linewidth=2, markersize=7, label=r"$\mathrm{H_2}$")

ax1.set_xlabel("Pressure (bar)")
ax1.set_ylabel(r"$\mathrm{NH_3}$ / $\mathrm{H_2}$ consumption (ppm)")
ax1.tick_params(axis='y')

# ---------------- 左轴 ②：OH / NO 数密度 ----------------
ax2 = ax1.twinx()
ax2.spines["right"].set_visible(False)                 # 关键：关掉右边
ax2.spines["left"].set_position(("axes", -0.15))       # 关键：往左挪
ax2.yaxis.set_label_position("left")
ax2.yaxis.set_ticks_position("left")

l3, = ax2.plot(all_conditions, values_new, 'd-.', linewidth=2, markersize=7, label=r"$\mathrm{OH}$")
l4, = ax2.plot(all_conditions, values_extra, 'x--', linewidth=2, markersize=7, label=r"$\mathrm{NO}$")

ax2.set_ylabel(r"$\mathrm{OH}$ / $\mathrm{NO}$ concentration (ppm)")
ax2.tick_params(axis='y')

# ---------------- 右轴：NO / NH3 消耗比 ----------------
ax3 = ax1.twinx()
l5, = ax3.plot(all_conditions, ratio_no_nh3, 'o-', color='darkred',
               linewidth=2, markersize=7, label=r"$\mathrm{NO}/\mathrm{NH_3}$")

ax3.set_ylabel(r"$\mathrm{NO}/\mathrm{NH_3}$ yield")
ax3.tick_params(axis='y', colors='darkred')

# ---------------- 合并图例 ----------------
lines = [l1, l2, l3, l4, l5]
labels = [line.get_label() for line in lines]
ax1.legend(lines, labels, ncol=3, frameon=False, bbox_to_anchor=(0.4, 0.9))

# ---------------- 其它格式 ----------------
plt.xticks(rotation=30, ha="right")
plt.title(r"Effect of pressure on $\mathrm{NH_3}$, $\mathrm{H_2}$ consumption and $\mathrm{OH}$, $\mathrm{NO}$ formation")
plt.tight_layout()

# 保存
fig_output_path = os.path.join(BASE_DIR, "NH3_H2_OH_NO_ratio_3Y_left2_right1.png")
plt.savefig(fig_output_path, dpi=300)
plt.show()

logging.info(f"三 Y 轴（左×2 + 右×1）图已保存到: {fig_output_path}")