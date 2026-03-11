import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

# ======================
# 全局风格
# ======================
mpl.rcParams['font.family'] = 'serif'
mpl.rcParams['font.serif'] = ['Times New Roman']
mpl.rcParams['font.size'] = 13
mpl.rcParams['axes.labelsize'] = 16
mpl.rcParams['legend.fontsize'] = 11
mpl.rcParams['axes.linewidth'] = 1.2

# ======================
# 读取数据
# ======================
df = pd.read_excel("no.xlsx")

x = df.iloc[:, 0]
x_pos = np.arange(len(x))

exp_cols = df.iloc[:, 1:4].columns
han_cols = df.iloc[:, 4:7].columns
err_cols = df.iloc[:, 7:10].columns
wang_cols = df.iloc[:, 10:13].columns
pan_cols = df.iloc[:, 13:16].columns
zhang_cols = df.iloc[:, 16:19].columns

mechanisms = [
    (han_cols, 'Han', '-'),
    (wang_cols, 'Wang', '--'),
    (pan_cols, 'Pan', '-.'),
    (zhang_cols, 'Zhang', ':')
]

colors = ['#1f77b4', '#ff7f0e', '#2ca02c']

fig, axes = plt.subplots(3, 1, figsize=(8, 12), sharex=True)

for i in range(3):

    ax = axes[i]

    # 实验柱
    ax.bar(
        x_pos,
        df[exp_cols[i]],
        color=colors[i],
        alpha=0.6,
        edgecolor='black',
        yerr=df[err_cols[i]],
        capsize=4,
        label='Experiment'
    )

    # 四套机理
    for mech_cols, mech_name, style in mechanisms:
        ax.plot(
            x_pos,
            df[mech_cols[i]],
            linestyle=style,
            color='black',
            linewidth=2,
            label=mech_name
        )

    ax.set_ylabel("NO (ppm)")
    ax.set_title(f"H$_2$ = {['0.20','0.25','0.30'][i]}")

    ax.tick_params(direction='in', top=True, right=True)
    ax.grid(axis='y', linestyle=':', alpha=0.4)

    if i == 0:
        ax.legend(frameon=False)

axes[-1].set_xlabel("Voltage (kV)")
plt.tight_layout()
plt.show()