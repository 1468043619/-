import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

# =========================
# 1. 期刊风格全局设置
# =========================
mpl.rcParams['font.family'] = 'serif'
mpl.rcParams['font.serif'] = ['Times New Roman']
mpl.rcParams['font.size'] = 14
mpl.rcParams['axes.labelsize'] = 18
mpl.rcParams['xtick.labelsize'] = 16
mpl.rcParams['ytick.labelsize'] = 16
mpl.rcParams['legend.fontsize'] = 14
mpl.rcParams['lines.linewidth'] = 3.0
mpl.rcParams['axes.linewidth'] = 1.2
mpl.rcParams['xtick.major.width'] = 1.2
mpl.rcParams['ytick.major.width'] = 1.2

# =========================
# 2. 读取 Excel
# =========================
file_path = "no.xlsx"
sheet_name = "Sheet1"

try:
    df = pd.read_excel(file_path, sheet_name=sheet_name)
    print("成功读取Excel文件。")
except FileNotFoundError:
    print("未找到文件，使用模拟数据。")
    data = {
        'Voltage(kV)': [5, 6, 7, 8, 9],
        'H2=0.20,Exp': [200, 500, 1000, 1500, 2000],
        'H2=0.25,Exp': [300, 700, 1300, 1800, 2300],
        'H2=0.30,Exp': [400, 850, 1600, 2100, 2500],
        'H2=0.20,Sim': [250, 550, 1050, 1550, 2050],
        'H2=0.25,Sim': [350, 750, 1350, 1850, 2350],
        'H2=0.30,Sim': [450, 900, 1650, 2150, 2550],
        'Err1': [10, 20, 30, 40, 50],
        'Err2': [15, 25, 35, 45, 55],
        'Err3': [20, 30, 40, 50, 60]
    }
    df = pd.DataFrame(data)

# =========================
# 3. 数据准备
# =========================
x = df.iloc[:, 0].values
bar_columns = df.columns[1:4]
line_columns = df.columns[4:7]
error_columns = df.columns[7:10]

yerrs = [df[col].values for col in error_columns]

bar_labels = ['H₂=0.20, Exp', 'H₂=0.25, Exp', 'H₂=0.30, Exp']
line_labels = ['H₂=0.20, Sim', 'H₂=0.25, Sim', 'H₂=0.30, Sim']

colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
markers = ['o', 's', 'D']

width = 0.2
x_pos = np.arange(len(x))

# =========================
# 4. 创建图形
# =========================
fig, ax = plt.subplots(figsize=(8, 5))

# ---- 误差棒参数 ----
error_params = dict(
    ecolor='black',
    elinewidth=1.2,
    capsize=4,
    capthick=1.2
)

# =========================
# 5. 绘制柱状图（实验）
# =========================
for i, col in enumerate(bar_columns):
    ax.bar(
        x_pos + i * width,
        df[col],
        width=width,
        color=colors[i],
        alpha=0.6,
        edgecolor='black',
        linewidth=0.8,
        yerr=yerrs[i],
        error_kw=error_params,
        label=bar_labels[i],
        zorder=1
    )

# =========================
# 6. 绘制折线图（模拟）
# =========================
for i, col in enumerate(line_columns):
    ax.plot(
        x_pos + i * width,
        df[col],
        color=colors[i],
        marker=markers[i],
        markersize=7,
        markerfacecolor='white',
        markeredgewidth=1.2,
        label=line_labels[i],
        zorder=3
    )

# =========================
# 7. 坐标轴设置
# =========================
ax.set_xlabel("Voltage (kV)", fontweight='bold')
ax.set_ylabel("NO Concentration (ppm)", fontweight='bold')

# X轴刻度放在组中心
ax.set_xticks(x_pos + width)
ax.set_xticklabels(x)

ax.set_ylim(0, 4500)
ax.set_xlim(-width, x_pos[-1] + 3 * width)

# 网格
ax.grid(axis='y', linestyle=':', alpha=0.5)

# 刻度方向
ax.tick_params(direction='in', top=True, right=True)

# 图例
ax.legend(loc='upper left', frameon=False, ncol=2)

plt.tight_layout()
plt.show()