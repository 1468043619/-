import os
import pandas as pd
import matplotlib.pyplot as plt

# ========== 基本参数 ==========
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力"
CSV_NAME = "EN_outputFile.csv"
# PRESSURES = ["20000","30000","40000","50000","60000","70000","80000","90000", "100000"]
PRESSURES = ["0.1","0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1.0"]
plt.style.use('default')
fig, ax1 = plt.subplots(figsize=(8, 6))

# ===== 左轴：E/N(Td) =====
for folder in PRESSURES:
    csv_path = os.path.join(BASE_DIR, folder, CSV_NAME)
    if not os.path.isfile(csv_path):
        print(f"⚠️ 缺文件: {csv_path}")
        continue

    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    time_ms = df["Time(s)"] * 1e3   # 转换为毫秒
    en = df["E/N(Td)"]

    ax1.plot(time_ms, en, label=f"{folder} bar - E/N", linewidth=2)

ax1.set_xlabel("Time (ms)")
ax1.set_ylabel("E/N (Td)")
ax1.set_xlim(0.37499, 0.3754)
ax1.set_ylim(0, 200)

# ===== 右轴：POWER_DENSITY（只取20000 Pa）=====
ax2 = ax1.twinx()
csv_path = os.path.join(BASE_DIR, "0.2", CSV_NAME)
if os.path.isfile(csv_path):
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    time_ms = df["Time(s)"] * 1e3
    ax2.plot(time_ms, df["POWER_DENSITY"], '-', color='black', label="POWER DENSITY", linewidth=2)

ax2.set_ylabel("POWER_DENSITY")
ax2.set_ylim(0, 2750)

# ===== 合并图例 =====
lines, labels = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()
ax1.legend(lines + lines2, labels + labels2, loc="upper right", fontsize=9)

plt.title("E/N(Td) and Power Density vs Time")
plt.tight_layout()
plt.show()
