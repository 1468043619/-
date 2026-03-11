import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl
import numpy as np

# =========================
# 1. 期刊风格全局设置
# =========================
mpl.rcParams['font.family'] = 'serif'
mpl.rcParams['font.serif'] = ['Times New Roman']
mpl.rcParams['font.size'] = 20
mpl.rcParams['axes.labelsize'] = 15
mpl.rcParams['xtick.labelsize'] = 16
mpl.rcParams['ytick.labelsize'] = 18
mpl.rcParams['legend.fontsize'] = 20
mpl.rcParams['lines.linewidth'] = 2.5
mpl.rcParams['axes.linewidth'] = 1.2
mpl.rcParams['xtick.major.width'] = 1.2
mpl.rcParams['ytick.major.width'] = 1.2

# =========================
# 2. 读取 Excel
# =========================
file_path = "no.xlsx"
df = pd.read_excel(file_path)

# =========================
# 3. 数据列划分
# =========================
x = df.iloc[:, 0].values
x_pos = np.arange(len(x))

exp_columns   = df.columns[1:4]
han_columns   = df.columns[4:7]
error_columns = df.columns[7:10]
wang_columns  = df.columns[10:13]
pan_columns   = df.columns[13:16]
zhang_columns = df.columns[16:19]

yerrs = [df[col].values for col in error_columns]

mechanisms = {
    "Han": han_columns,
    "Wang": wang_columns,
    "Pan": pan_columns,
    "Zhang": zhang_columns
}

colors = ['#1f77b4', '#ff7f0e', '#2ca02c']
markers = ['o', 's', 'D']
width = 0.2

# =========================
# 4. 创建 2×2 子图
# =========================
fig, axes = plt.subplots(2, 2, figsize=(12, 9), sharex=True, sharey=True)
axes = axes.flatten()

error_params = dict(
    ecolor='black',
    elinewidth=1.0,
    capsize=3,
    capthick=1.0
)

# =========================
# 5. 循环绘图
# =========================
for idx, (mech_name, mech_cols) in enumerate(mechanisms.items()):
    ax = axes[idx]

    # ---- 实验柱状图 ----
    for i, col in enumerate(exp_columns):
        ax.bar(
            x_pos + i * width,
            df[col],
            width=width,
            color=colors[i],
            alpha=0.5,
            edgecolor='black',
            linewidth=0.6,
            yerr=yerrs[i],
            error_kw=error_params,
            zorder=1
        )

    # ---- 模拟折线图 ----
    for i, col in enumerate(mech_cols):
        ax.plot(
            x_pos + i * width,
            df[col],
            color=colors[i],
            marker=markers[i],
            markersize=6,
            markerfacecolor='white',
            markeredgewidth=1.0,
            zorder=3
        )

    # 子图标题
    ax.set_title(f"({chr(97+idx)}) {mech_name} Mechanism", fontweight='bold')

    # 坐标轴
    ax.set_xticks(x_pos + width)
    ax.set_xticklabels(x)
    ax.set_xlim(-width, x_pos[-1] + 3 * width)
    ax.set_ylim(0, 4500)

    ax.grid(axis='y', linestyle=':', alpha=0.4)
    ax.tick_params(direction='in', top=True, right=True)

# =========================
# 6. 公共坐标轴标签
# =========================
fig.text(0.5, 0.04, "Voltage (kV)", ha='center', fontweight='bold', fontsize=26)
fig.text(0.04, 0.5, "NO Concentration (ppm)", va='center',
         rotation='vertical', fontweight='bold', fontsize=26)

# =========================
# 7. 统一图例
# =========================
legend_labels = [
    "Exp (20% H₂)", "Exp (25% H₂)", "Exp (30% H₂)",
    "Sim (20% H₂)", "Sim (25% H₂)", "Sim (30% H₂)"
]

# 手动构建图例
handles = []

# 柱子示例
for i in range(3):
    handles.append(
        plt.Rectangle((0,0),1,1,color=colors[i],alpha=0.5,edgecolor='black')
    )

# 线示例
for i in range(3):
    handles.append(
        plt.Line2D([0],[0],
                   color=colors[i],
                   marker=markers[i],
                   markerfacecolor='white')
    )

fig.legend(handles, legend_labels,
           loc='upper center',
           ncol=3,
           frameon=False,
           bbox_to_anchor=(0.5, 1))

plt.tight_layout(rect=[0.05, 0.06, 1, 0.93])
plt.show()