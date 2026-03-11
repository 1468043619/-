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
df = pd.read_excel("no.xlsx")
df.columns = df.columns.str.strip()

print("当前列名：")
print(df.columns)

# =========================
# 3. 图1：12kV 下不同掺氢比
# =========================
row_12 = df[df["VOLTAGE"] == 12].iloc[0]

h2_labels = [0.2, 0.25, 0.3]

exp_12 = row_12.iloc[1:4].values
sim_12 = row_12.iloc[4:7].values
err_12 = row_12.iloc[7:10].values

x1 = np.arange(len(h2_labels))
width = 0.35

fig1, ax1 = plt.subplots(figsize=(7,5))

ax1.bar(
    x1,
    exp_12,
    width=width,
    alpha=0.6,
    edgecolor='black',
    yerr=err_12,
    capsize=4,
    label="Experiment"
)

ax1.plot(
    x1,
    sim_12,
    marker='o',
    markersize=7,
    markerfacecolor='white',
    label="Simulation (HAN)"
)

ax1.set_xlabel("H₂ Blending Ratio", fontweight='bold')
ax1.set_ylabel("NO Concentration (ppm)", fontweight='bold')
ax1.set_xticks(x1)
ax1.set_xticklabels(h2_labels)

ax1.grid(axis='y', linestyle=':', alpha=0.5)
ax1.tick_params(direction='in', top=True, right=True)
ax1.legend(frameon=False)

plt.tight_layout()
plt.show()

# =========================
# 4. 图2：H2=0.3 下不同电压
# =========================

voltage = df["VOLTAGE"].values
exp_03 = df.iloc[:,3].values      # 第4列（0.3）
sim_03 = df.iloc[:,6].values      # 第7列（HAN 对应 0.3）
err_03 = df.iloc[:,9].values      # 第10列（误差 对应 0.3）

x2 = np.arange(len(voltage))

fig2, ax2 = plt.subplots(figsize=(7,5))

ax2.bar(
    x2,
    exp_03,
    width=width,
    alpha=0.6,
    edgecolor='black',
    yerr=err_03,
    capsize=4,
    label="Experiment"
)

ax2.plot(
    x2,
    sim_03,
    marker='s',
    markersize=7,
    markerfacecolor='white',
    label="Simulation (HAN)"
)

ax2.set_xlabel("Voltage (kV)", fontweight='bold')
ax2.set_ylabel("NO Concentration (ppm)", fontweight='bold')
ax2.set_xticks(x2)
ax2.set_xticklabels(voltage)

ax2.grid(axis='y', linestyle=':', alpha=0.5)
ax2.tick_params(direction='in', top=True, right=True)
ax2.legend(frameon=False)

plt.tight_layout()
plt.show()