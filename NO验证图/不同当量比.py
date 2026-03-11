import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

# =========================
# 1. 期刊风格
# =========================
mpl.rcParams['font.family'] = 'serif'
mpl.rcParams['font.serif'] = ['Times New Roman']
mpl.rcParams['font.size'] = 14
mpl.rcParams['axes.labelsize'] = 18
mpl.rcParams['xtick.labelsize'] = 16
mpl.rcParams['ytick.labelsize'] = 16
mpl.rcParams['legend.fontsize'] = 14
mpl.rcParams['lines.linewidth'] = 3.0

# =========================
# 2. 读取数据
# =========================
df = pd.read_excel("NO不同当量比.xlsx")
df.columns = df.columns.str.strip()

print("当前列名：")
print(df.columns)

# 如果你的 Excel 三列列名正好就是：
# 当量比, 12kV, 12kV.1
# 可以直接这样取
phi = df.iloc[:, 0].values          # 第1列：当量比
exp_val = df.iloc[:, 1].values      # 第2列：实验
sim_val = df.iloc[:, 2].values      # 第3列：模拟

x = np.arange(len(phi))
width = 0.35

# =========================
# 3. 作图
# =========================
fig, ax = plt.subplots(figsize=(7, 5))

# 实验：柱状图
ax.bar(
    x,
    exp_val,
    width=width,
    alpha=0.6,
    edgecolor='black',
    label="Experiment"
)

# 模拟：折线图
ax.plot(
    x,
    sim_val,
    marker='o',
    markersize=7,
    markerfacecolor='white',
    label="Simulation"
)

# 坐标轴
ax.set_xlabel("Equivalence Ratio", fontweight='bold')
ax.set_ylabel("NOx Concentration (ppm)", fontweight='bold')
ax.set_xticks(x)
ax.set_xticklabels(phi)

# 样式
ax.grid(axis='y', linestyle=':', alpha=0.5)
ax.tick_params(direction='in', top=True, right=True)
ax.legend(frameon=False)

plt.tight_layout()
plt.savefig("NOx_equivalence_ratio.png", dpi=600, bbox_inches='tight')
plt.show()