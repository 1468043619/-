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
SPECIES_NEW = "OH"    # 右轴：物种浓度（n_i / N_gas）
SPECIES_EXTRA = "NO"  # 右轴：再增加一条曲线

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


def read_first_last(csv_path: str):
    """读取 CSV 的第一行和最后一行，返回两个 DataFrame"""
    df = read_csv_full(csv_path)
    df_first = df.head(1).copy()
    df_last = df.tail(1).copy()
    return df_first, df_last


# ========== 主循环：读取主文件 ==========
res_cons_left = []   # (condition, NH3 消耗量 ppm)
res_cons_right = []  # (condition, H2 消耗量 ppm)
res_frac_new = []    # (condition, OH 峰值浓度分数 n_i/N_gas)
res_frac_extra = []  # (condition, NO 峰值浓度分数 n_i/N_gas)

for folder_name in os.listdir(BASE_DIR):
    folder_path = os.path.join(BASE_DIR, folder_name)
    csv_main_path = os.path.join(folder_path, CSV_MAIN)

    if not os.path.isfile(csv_main_path):
        logging.warning(f"跳过（缺文件）: {folder_name}")
        continue

    try:
        df_first_main, df_last_main = read_first_last(csv_main_path)

        if "N_gas(#/cm^3)" not in df_first_main.columns:
            logging.warning(f"{folder_name} 主文件缺失列 'N_gas(#/cm^3)'，已跳过该工况。")
            continue

        N_init_main = float(df_first_main["N_gas(#/cm^3)"].iloc[0])
        N_final_main = float(df_last_main["N_gas(#/cm^3)"].iloc[0])

        if N_init_main == 0 or N_final_main == 0:
            logging.warning(f"{folder_name} 中 N_gas 出现 0，已跳过该工况。")
            continue

        # 计算 NH3、H2 消耗量
        for sp, bucket in [(SPECIES_LEFT, res_cons_left), (SPECIES_RIGHT, res_cons_right)]:
            if sp in df_first_main.columns and sp in df_last_main.columns:
                x_init = float(df_first_main[sp].iloc[0]) / N_init_main
                x_final = float(df_last_main[sp].iloc[0]) / N_final_main
                cons = (x_init - x_final) * 1e6 if x_init != 0 else np.nan
                bucket.append((folder_name, cons))
            else:
                logging.warning(f"{folder_name} 主文件缺少物种列：{sp}")

        # --- 处理 OH & NO 峰值 ---
        df_main = read_csv_full(csv_main_path)

        for sp, bucket in [(SPECIES_NEW, res_frac_new), (SPECIES_EXTRA, res_frac_extra)]:
            if sp in df_main.columns and "N_gas(#/cm^3)" in df_main.columns:
                values = pd.to_numeric(df_main[sp], errors='coerce')
                if values.isna().all() or values.empty:
                    conc_frac = np.nan
                else:
                    peak_idx = values.idxmax()
                    peak_val = float(values[peak_idx])
                    N_at_peak = float(
                        pd.to_numeric(df_main["N_gas(#/cm^3)"], errors='coerce').iloc[peak_idx]
                    )
                    conc_frac = peak_val / N_at_peak * 1e6 if N_at_peak != 0 else np.nan
                bucket.append((folder_name, conc_frac))
            else:
                logging.warning(f"{folder_name} 主文件缺少列：{sp}")
                bucket.append((folder_name, np.nan))

    except Exception as e:
        logging.exception(f"{folder_name} 处理失败：{e}")


# ========== 对四个序列排序 ==========
res_cons_left.sort(key=lambda x: extract_number(x[0]))
res_cons_right.sort(key=lambda x: extract_number(x[0]))
res_frac_new.sort(key=lambda x: extract_number(x[0]))
res_frac_extra.sort(key=lambda x: extract_number(x[0]))


# ========== 统一横坐标 ==========
all_conditions = sorted(
    set([c for c, _ in res_cons_left] +
        [c for c, _ in res_cons_right] +
        [c for c, _ in res_frac_new] +
        [c for c, _ in res_frac_extra]),
    key=extract_number
)

def align(series):
    d = dict(series)
    return [d.get(c, np.nan) for c in all_conditions]

values_left = align(res_cons_left)     # NH3 消耗量 ppm
values_right = align(res_cons_right)   # H2 消耗量 ppm
values_new = align(res_frac_new)       # OH 峰值浓度分数
values_extra = align(res_frac_extra)   # NO 峰值浓度分数


# ========== 导出结果 ==========
df_out = pd.DataFrame({
    "Condition": all_conditions,
    f"{SPECIES_LEFT}_Consumption(ppm)": values_left,
    f"{SPECIES_RIGHT}_Consumption(ppm)": values_right,
    f"{SPECIES_NEW}_Fraction(ppm)": values_new,
    f"{SPECIES_EXTRA}_Fraction(ppm)": values_extra
})

csv_output_path = os.path.join(BASE_DIR, f"{SPECIES_LEFT}_{SPECIES_RIGHT}_{SPECIES_NEW}_{SPECIES_EXTRA}_summary.csv")
df_out.to_csv(csv_output_path, index=False)
logging.info(f"结果数据已保存到: {csv_output_path}")


# ========== 绘图 ==========
plt.style.use('default')
fig, ax1 = plt.subplots(figsize=(8, 6))

# 左轴：消耗量
line1, = ax1.plot(all_conditions, values_left, 'o-', label=SPECIES_LEFT, linewidth=2, markersize=8)
line2, = ax1.plot(all_conditions, values_right, 's-', label=SPECIES_RIGHT, linewidth=2, markersize=8)
ax1.set_xlabel("pressure(bar)")
ax1.set_ylabel("NH3/H2 Consumption (ppm)")

# 右轴：OH & NO
ax2 = ax1.twinx()
line3, = ax2.plot(all_conditions, values_new, 'd-.', label=SPECIES_NEW, linewidth=2, markersize=8)
line4, = ax2.plot(all_conditions, values_extra, 'x--', color="red", label=SPECIES_EXTRA, linewidth=2, markersize=8)

ax2.set_ylabel("OH/NO Fraction (ppm)")

# 合并图例
lines = [line1, line2, line3, line4]
labels = [SPECIES_LEFT, SPECIES_RIGHT, SPECIES_NEW, SPECIES_EXTRA]
ax1.legend(lines, labels, loc='best', handlelength=6, fontsize=10)

plt.xticks(rotation=30, ha="right")
plt.title(f"Consumptions of {SPECIES_LEFT}/{SPECIES_RIGHT} and {SPECIES_NEW}/{SPECIES_EXTRA} Fractions under Various Conditions")
plt.tight_layout()

fig_output_path = os.path.join(BASE_DIR, f"{SPECIES_LEFT}_{SPECIES_RIGHT}_{SPECIES_NEW}_{SPECIES_EXTRA}_doubleY.png")
plt.savefig(fig_output_path, dpi=300)
plt.show()
logging.info(f"双 Y 轴图已保存到: {fig_output_path}")

# ========== 绘制 NO / NH3 消耗比 图 ==========
ratio_no_nh3 = []
for no_val, nh3_val in zip(values_extra, values_left):
    if nh3_val == 0 or np.isnan(no_val) or np.isnan(nh3_val):
        ratio_no_nh3.append(np.nan)
    else:
        ratio_no_nh3.append(no_val / nh3_val)

plt.figure(figsize=(9, 6))
plt.plot(all_conditions, ratio_no_nh3, 'o-', color='darkred', linewidth=2, markersize=8, label="NO/NH3 consumption ratio")

plt.xlabel("pressure (bar)")
plt.ylabel("NO / NH3 consumption ratio")
plt.title("NO production per NH3 consumed under various conditions")
plt.grid(True, linestyle="--", alpha=0.5)
plt.legend()
plt.xticks(rotation=30, ha="right")
plt.tight_layout()

fig_ratio_path = os.path.join(BASE_DIR, "NO_to_NH3_ratio.png")
plt.savefig(fig_ratio_path, dpi=300)
plt.show()

logging.info(f"NO/NH3 消耗比图已保存到: {fig_ratio_path}")

print("\n=== NO/NH3 consumption ratio ===")
for cond, ratio in zip(all_conditions, ratio_no_nh3):
    if np.isnan(ratio):
        print(f"{cond}: 数据缺失或无效")
    else:
        print(f"{cond}: {ratio:.4f}")
# ========== 三 Y 轴综合绘图 ==========
# ========== 三 Y 轴（左×2 + 右×1）综合绘图 ==========
plt.style.use('default')
fig, ax1 = plt.subplots(figsize=(11, 6))

# ---------------- 左轴 ①：NH3 / H2 消耗 ----------------
l1, = ax1.plot(all_conditions, values_left, 'o-', linewidth=2, markersize=7, label="NH3")
l2, = ax1.plot(all_conditions, values_right, 's-', linewidth=2, markersize=7, label="H2")

ax1.set_xlabel("pressure (bar)")
ax1.set_ylabel("NH3 / H2 consumption (ppm)")
ax1.tick_params(axis='y')

# ---------------- 左轴 ②：OH / NO 数密度 ----------------
ax2 = ax1.twinx()
ax2.spines["right"].set_visible(False)                 # 关键：关掉右边
ax2.spines["left"].set_position(("axes", -0.15))       # 关键：往左挪
ax2.yaxis.set_label_position("left")
ax2.yaxis.set_ticks_position("left")

l3, = ax2.plot(all_conditions, values_new, 'd-.', linewidth=2, markersize=7, label="OH")
l4, = ax2.plot(all_conditions, values_extra, 'x--', linewidth=2, markersize=7, label="NO")

ax2.set_ylabel("OH / NO number density (ppm)")
ax2.tick_params(axis='y')

# ---------------- 右轴：NO / NH3 消耗比 ----------------
ax3 = ax1.twinx()
l5, = ax3.plot(all_conditions, ratio_no_nh3, 'o-', color='darkred',
               linewidth=2, markersize=7, label="NO/NH3")

ax3.set_ylabel("NO / NH3 consumption ratio")
ax3.tick_params(axis='y', colors='darkred')

# ---------------- 合并图例 ----------------
lines = [l1, l2, l3, l4, l5]
labels = [line.get_label() for line in lines]
ax1.legend(
    lines, labels,
    loc="lower center",
    bbox_to_anchor=(0.5, 1.02),   # 图外上方
    ncol=3,
    frameon=False
)


# ---------------- 其它格式 ----------------
plt.xticks(rotation=30, ha="right")
plt.title("NH3/H2 consumption, OH/NO number densities and NO production per NH3 consumed under various pressure")
plt.tight_layout()

# 保存
fig_output_path = os.path.join(BASE_DIR, "NH3_H2_OH_NO_ratio_3Y_left2_right1.png")
plt.savefig(fig_output_path, dpi=300)
plt.show()

logging.info(f"三 Y 轴（左×2 + 右×1）图已保存到: {fig_output_path}")
