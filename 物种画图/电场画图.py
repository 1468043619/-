import os
import pandas as pd
import matplotlib.pyplot as plt
import numpy as np

# ========== 基本参数 ==========
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力"
CSV_NAME = "EN_outputFile.csv"
PRESSURES = ["0.2","0.3","0.4","0.5","0.6","0.7","0.8","0.9","1.0"]

# ========== 画图风格（针对 CNF 投稿优化） ==========
plt.rcParams.update({
    "font.family": "serif",        # 推荐使用衬线字体，符合科技论文习惯
    "font.serif": ["Times New Roman"],
    "font.size": 16,               # 【修改】全局字体加大
    "axes.linewidth": 2.0,         # 【修改】外框边框加粗
    "axes.labelsize": 18,          # 【修改】坐标轴标题字体加大
    "xtick.direction": "in",
    "ytick.direction": "in",
    "xtick.major.size": 8,
    "ytick.major.size": 8,
    "xtick.major.width": 1.5,      # 【修改】刻度线加粗
    "ytick.major.width": 1.5,      # 【修改】刻度线加粗
    "xtick.minor.visible": True,
    "ytick.minor.visible": True,
    "legend.frameon": False,
    "legend.fontsize": 12          # 【修改】图例字体保持适中，避免遮挡曲线
})

fig, ax1 = plt.subplots(figsize=(8.5, 6)) # 略微调整比例

# ===== 左轴：E/N =====
colors = plt.cm.viridis(np.linspace(0, 1, len(PRESSURES)))

for folder, color in zip(PRESSURES, colors):
    csv_path = os.path.join(BASE_DIR, folder, CSV_NAME)
    if not os.path.isfile(csv_path):
        continue

    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()

    time_ms = df["Time(s)"] * 1e3
    en = df["E/N(Td)"]

    ax1.plot(
        time_ms,
        en,
        color=color,
        linewidth=2.5, # 【修改】曲线略微加粗提高辨识度
        label=f"{folder} bar"
    )

ax1.set_xlabel("Time (ms)", fontweight='bold') # 【修改】标签加粗
ax1.set_ylabel("E/N (Td)", fontweight='bold')
ax1.set_xlim(0.37499, 0.3754)
ax1.set_ylim(0, 200)

# ===== 右轴：POWER_DENSITY（仅 0.2 bar）=====
ax2 = ax1.twinx()
csv_path = os.path.join(BASE_DIR, "0.2", CSV_NAME)

if os.path.isfile(csv_path):
    df = pd.read_csv(csv_path)
    df.columns = df.columns.str.strip()
    time_ms = df["Time(s)"] * 1e3

    ax2.plot(
        time_ms,
        df["POWER_DENSITY"],
        linestyle="--",
        color="black",
        linewidth=2.5,
        label="Power density"
    )

ax2.set_ylabel("Power density (W·cm$^{-3}$)", fontweight='bold')
ax2.set_ylim(0, 2750)
ax2.spines['right'].set_linewidth(2.0) # 【修改】确保右侧副轴边框也加粗

# ===== 合并图例 =====
lines1, labels1 = ax1.get_legend_handles_labels()
lines2, labels2 = ax2.get_legend_handles_labels()

# 将图例放在图外或者调整位置避免遮挡
ax1.legend(
    lines1 + lines2,
    labels1 + labels2,
    loc="upper right",
    ncol=2,
    columnspacing=0.8, # 调整列间距
    handletextpad=0.4  # 调整图标与文字间距
)

# ===== 标题 =====
ax1.set_title("Temporal evolution of reduced electric field and power density",
             fontsize=16, fontweight='bold', pad=15)

plt.tight_layout()

# 保存建议：CNF 要求高分辨率
# plt.savefig("Pressure_Effect_EN.png", dpi=600, bbox_inches='tight')

plt.show()