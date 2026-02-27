import os
import re
import logging
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt

# ========== 基本参数设置 ==========
BASE_DIR   = r"C:\Users\14680\Desktop\article prepare\program\不同掺氢比"
CSV_MAIN   = "output_H2NH3AIR.csv"     # 含 N_gas 的主文件
CSV_NEW    = "finalOutputFile.csv"     # 新 y 轴来源文件
SPECIES_LEFT  = "NH3"                  # 左轴：转化率
SPECIES_RIGHT = "H2"                   # 左轴：转化率
SPECIES_NEW   = "OH"                   # 右轴：物种浓度（n_i / N_gas）
PLOT_SPECIES_NEW = False               # 新增：控制是否绘制 SPECIES_NEW 右轴和曲线

logging.basicConfig(level=logging.INFO, format="%(asctime)s - %(levelname)s - %(message)s")

# ========== 小工具函数 ==========

def extract_number(s: str) -> float:
    """提取字符串中的最后一个数字，例如 '0.25-0.7-12.5' -> 12.5"""
    nums = re.findall(r"[\d\.]+", s)  # 匹配所有数字（含小数点）
    return float(nums[-1]) if nums else float("inf")

def read_first_last(csv_path: str):
    """读取 CSV 的第一行和最后一行，返回两个 DataFrame"""
    with open(csv_path, "r", encoding="utf-8", errors="ignore") as f:
        first_line = f.readline()
    sep = "\t" if "\t" in first_line else ","
    df = pd.read_csv(csv_path, sep=sep)
    df_first = df.head(1).copy()
    df_last  = df.tail(1).copy()
    df_first.columns = df_first.columns.str.strip()
    df_last.columns  = df_last.columns.str.strip()
    return df_first, df_last

# ========== 主循环：一次性读取两个 CSV ==========
res_conv_left  = []   # (condition, NH3 转化率 %)
res_conv_right = []   # (condition, H2  转化率 %)
res_frac_new   = []   # (condition, 新物种浓度分数 n_i/N_gas)

for folder_name in os.listdir(BASE_DIR):
    folder_path   = os.path.join(BASE_DIR, folder_name)
    csv_main_path = os.path.join(folder_path, CSV_MAIN)
    csv_new_path  = os.path.join(folder_path, CSV_NEW)

    if not (os.path.isfile(csv_main_path) and os.path.isfile(csv_new_path)):
        logging.warning(f"跳过（缺文件）: {folder_name}")
        continue

    try:
        # --- 读取主文件（用于 NH3/H2 转化率 + 提供 N_gas 归一化）---
        df_first_main, df_last_main = read_first_last(csv_main_path)

        if "N_gas(#/cm^3)" not in df_first_main.columns:
            logging.warning(f"{folder_name} 主文件缺失列 'N_gas(#/cm^3)'，已跳过该工况。")
            continue

        N_init_main = float(df_first_main["N_gas(#/cm^3)"].iloc[0])
        N_final_main = float(df_last_main["N_gas(#/cm^3)"].iloc[0])

        # 安全：避免除零
        if N_init_main == 0 or N_final_main == 0:
            logging.warning(f"{folder_name} 中 N_gas 出现 0，已跳过该工况。")
            continue

        # 计算 NH3、H2 转化率（仍按你原逻辑）
        for sp, bucket in [(SPECIES_LEFT, res_conv_left), (SPECIES_RIGHT, res_conv_right)]:
            if sp in df_first_main.columns and sp in df_last_main.columns:
                init = float(df_first_main[sp].iloc[0]) / N_init_main
                final = float(df_last_main[sp].iloc[0]) / N_final_main
                if init == 0:
                    logging.warning(f"{folder_name} 中 {sp} 初始分数为 0，转化率置 NaN。")
                    conv = np.nan
                else:
                    conv = 100.0 * (1.0 - (final / init))
                bucket.append((folder_name, conv))
            else:
                logging.warning(f"{folder_name} 主文件缺少物种列：{sp}")

        # --- 读取新文件（右轴：物种浓度 = 最后一行该物种浓度 / 主文件 N_gas_final）---
        df_first_new, df_last_new = read_first_last(csv_new_path)
        if SPECIES_NEW in df_last_new.columns:
            # 按你的要求：直接用“读取的数据 / N_gas”，这里取“最后一行 / N_final_main”
            conc_frac = float(df_last_new[SPECIES_NEW].iloc[0]) / N_final_main * 1e6
            res_frac_new.append((folder_name, conc_frac))
        else:
            logging.warning(f"{folder_name} 新文件缺少物种列：{SPECIES_NEW}")

    except Exception as e:
        logging.exception(f"{folder_name} 处理失败：{e}")

# ========== 对三个序列分别排序 ==========
res_conv_left.sort(key=lambda x: extract_number(x[0]))
res_conv_right.sort(key=lambda x: extract_number(x[0]))
res_frac_new.sort(key=lambda x: extract_number(x[0]))

# ========== 统一横坐标（避免某些工况缺失导致对不齐）==========
all_conditions = sorted(
    set([c for c, _ in res_conv_left] + [c for c, _ in res_conv_right] + [c for c, _ in res_frac_new]),
    key=extract_number
)

def align(series):
    d = dict(series)
    return [d.get(c, np.nan) for c in all_conditions]

values_left  = align(res_conv_left)     # NH3 转化率 %
values_right = align(res_conv_right)    # H2  转化率 %
values_new   = align(res_frac_new)      # 新物种浓度分数 n_i/N_gas

# ========== 导出结果 ==========
df_out = pd.DataFrame({
    "Condition": all_conditions,
    f"{SPECIES_LEFT}_Conversion(%)": values_left,
    f"{SPECIES_RIGHT}_Conversion(%)": values_right,
    f"{SPECIES_NEW}_Fraction(n_i/N_gas)": values_new
})
csv_output_path = os.path.join(BASE_DIR, f"{SPECIES_LEFT}_{SPECIES_RIGHT}_{SPECIES_NEW}_summary.csv")
df_out.to_csv(csv_output_path, index=False)
logging.info(f"结果数据已保存到: {csv_output_path}")

# ========== 绘图 ==========
plt.style.use('default')
fig, ax1 = plt.subplots(figsize=(8, 6))

# 左轴：转化率
line1, = ax1.plot(all_conditions, values_left,  'o-',  label=SPECIES_LEFT,  linewidth=2)
line2, = ax1.plot(all_conditions, values_right, 's-', label=SPECIES_RIGHT, linewidth=2)
ax1.set_xlabel("Condition (H$_2$/(NH$_3$+H$_2$) ratio)")
ax1.set_ylabel("Final Conversion (%)")
ax1.tick_params(axis='y')

# 合并图例和曲线列表（初始只包括左轴的 NH3 和 H2）
lines = [line1, line2]
labels = [SPECIES_LEFT, SPECIES_RIGHT]

# 右轴：物种浓度（分数），仅当 PLOT_SPECIES_NEW 为 True 时绘制
if PLOT_SPECIES_NEW:
    ax2 = ax1.twinx()
    line3, = ax2.plot(all_conditions, values_new, 'd-', label=SPECIES_NEW, linewidth=2)
    ax2.set_ylabel(f"{SPECIES_NEW} Fraction (ppm)")
    ax2.tick_params(axis='y')
    # 添加 SPECIES_NEW 到图例
    lines.append(line3)
    labels.append(f"{SPECIES_NEW} (fraction)")

# 设置图例
ax1.legend(lines, labels, loc='best')

plt.xticks(rotation=30, ha="right")
# 动态设置标题，反映是否包含 SPECIES_NEW
title = f"Conversions of {SPECIES_LEFT}/{SPECIES_RIGHT}"
if PLOT_SPECIES_NEW:
    title += f" and {SPECIES_NEW} Fraction"
title += " under Various Conditions"
plt.title(title)
plt.tight_layout()

# 动态设置输出文件名，反映是否包含 SPECIES_NEW
fig_output_name = f"{SPECIES_LEFT}_{SPECIES_RIGHT}"
if PLOT_SPECIES_NEW:
    fig_output_name += f"_{SPECIES_NEW}"
fig_output_name += "_doubleY.png"
fig_output_path = os.path.join(BASE_DIR, fig_output_name)
plt.savefig(fig_output_path, dpi=300)
plt.show()

logging.info(f"{'双 Y 轴图' if PLOT_SPECIES_NEW else '单 Y 轴图'}已保存到: {fig_output_path}")