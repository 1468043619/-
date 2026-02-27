import pandas as pd
import matplotlib.pyplot as plt
import matplotlib as mpl

# --- 1. 期刊风格设置 ---
# 设置全局字体为衬线字体 (Times New Roman 是学术界常用字体)
mpl.rcParams['font.family'] = 'serif'
mpl.rcParams['font.serif'] = ['Times New Roman']
mpl.rcParams['font.size'] = 12
mpl.rcParams['axes.labelsize'] = 14 # 轴标签大小
mpl.rcParams['xtick.labelsize'] = 18 # X轴刻度标签大小
mpl.rcParams['ytick.labelsize'] = 18 # Y轴刻度标签大小
mpl.rcParams['legend.fontsize'] = 18 # 图例字体大小
mpl.rcParams['lines.linewidth'] = 4.0 # 默认线宽
mpl.rcParams['axes.linewidth'] = 1.0 # 轴线宽度
mpl.rcParams['xtick.major.width'] = 1.0 # X轴主刻度线宽度
mpl.rcParams['ytick.major.width'] = 1.0 # Y轴主刻度线宽度

# 2. 读取Excel数据
file_path = "no.xlsx" # 请将此路径修改为您的文件实际路径
sheet_name = "Sheet1"

try:
    df = pd.read_excel(file_path, sheet_name=sheet_name)
    print("成功读取Excel文件。")
except FileNotFoundError:
    print(f"错误: 找不到文件 {file_path}。正在使用模拟数据进行演示。")
    # 创建模拟DataFrame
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


# 3. 准备数据
x = df.iloc[:, 0].astype(str)     # 第一列作为X轴，转为字符串方便刻度显示
bar_columns = df.columns[1:4]     # 第2-4列作为柱状图数据（实验）
line_columns = df.columns[4:7]    # 第5-7列作为折线图数据（模拟）

# 自动读取误差（最后三列）
error_columns = df.columns[-3:]
yerrs = [df[col].values for col in error_columns]

# 定义标签
bar_labels = ['H2=0.20,experiment', 'H2=0.25,experiment', 'H2=0.30,experiment']
line_labels = ['H2=0.20,simulation', 'H2=0.25,simulation', 'H2=0.30,simulation']

# 4. 绘图配置
# 选择对比度高的颜色（Tableau 10 调色板）
colors = ['#1f77b4', '#ff7f0e', '#2ca02c'] # Blue, Orange, Green
markers = ['o', 's', 'D'] # 圆圈, 方块, 菱形

width = 0.15 # 柱子的宽度
x_pos = range(len(x)) # 基础X轴位置

# 误差棒样式 (通过字典定义，避免使用不支持的全局参数)
error_params = dict(
    ecolor='black', # 误差棒颜色设为黑色
    elinewidth=1.2, # 误差棒线条宽度
    capsize=4,      # 误差棒帽子的长度
    capthick=1.2    # 误差棒帽子的宽度
)

# 5. 计算X轴刻度的中心位置
# 3组数据，中心点偏移量 = (3 - 1) / 2 * width = 1 * width
xticks_center = [p + width * 1 for p in x_pos]

# 6. 创建画布
fig, ax = plt.subplots(figsize=(10, 6)) # 调整图表大小，适合单栏或双栏

# 7. 绘制带误差棒的柱状图 (实验数据)
for i, col in enumerate(bar_columns):
    bar_x_pos = [p + width * i for p in x_pos]
    ax.bar(
        bar_x_pos,
        df[col],
        width=width,
        color=colors[i],
        alpha=0.6, # 适当透明度
        edgecolor='black', # 柱子边框为黑色
        linewidth=0.8,
        yerr=yerrs[i],
        error_kw=error_params, # 使用定义的误差棒样式
        label=bar_labels[i],
        zorder=1 # 柱状图在底层
    )

# 8. 绘制折线图 (模拟数据)
for i, col in enumerate(line_columns):
    line_x_pos = [p + width * i for p in x_pos]
    ax.plot(
        line_x_pos,
        df[col],
        color=colors[i],
        marker=markers[i],
        markersize=7,
        linewidth=mpl.rcParams['lines.linewidth'],
        markeredgecolor=colors[i], # 标记边框颜色与线相同
        markerfacecolor='white', # 标记内部颜色为白色，形成空心效果
        markeredgewidth=1.2, # 标记边框宽度
        label=line_labels[i],
        zorder=3 # 折线图在最上层
    )

# 9. 添加图表元素
ax.set_xlabel("Voltage (kV)", fontfamily='Times New Roman', fontsize=20, fontweight='bold')
# 修改Y轴标签字体：指定字体、大小、常规粗细
ax.set_ylabel("NO Concentration (ppm)", fontfamily='Times New Roman', fontsize=20, fontweight='bold ')

# 设置X轴刻度到中心点
ax.set_xticks(xticks_center)
ax.set_xticklabels(x)
ax.set_ylim(0, 4500)
# 调整X轴范围，留出一些空白
ax.set_xlim(xticks_center[0] - width * 2, xticks_center[-1] + width * 2)

# 图例设置：取消边框，可能分为两列
ax.legend(loc='upper left', frameon=False, ncol=2)

# 网格线设置：虚线网格，透明度低，在底层
ax.grid(axis='y', linestyle=':', alpha=0.5, zorder=0)

# 调整边框和刻度：刻度线向内，顶部和右侧也显示轴线和刻度
ax.tick_params(direction='in', top=True, right=True, which='both')

# 10. 自动调整布局并显示
plt.tight_layout()
plt.show()