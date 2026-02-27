import pandas as pd
import matplotlib.pyplot as plt

# 读取 no2.xlsx 的数据
file_path = 'temperature2.xlsx'
df = pd.read_excel(file_path, sheet_name=0)  # 默认读取第一个sheet

# 打印前几行检查一下
print(df.head())

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']  # 设置中文字体
plt.rcParams['axes.unicode_minus'] = False    # 正确显示负号

# 自动识别列名
x_col = df.columns[0]        # 第一列默认是横坐标（约化电场）
y_cols = df.columns[1:]      # 后面的列是不同掺氢比的 NOx 数据

# 开始绘图
plt.figure(figsize=(10, 6))

for col in y_cols:
    plt.plot(df[x_col], df[col], marker='o', label=col)

# 添加图的细节
plt.title("温度与能量沉积的关系", fontsize=14)
plt.xlabel(x_col, fontsize=12)
plt.ylabel("Temperature[K]", fontsize=12)
plt.legend(fontsize=12)
plt.grid(True, linestyle='--', alpha=0.6)

# 可选：自动设置y轴范围，也可以手动设置
# plt.ylim(df[y_cols].min().min()*0.95, df[y_cols].max().max()*1.05)

plt.tight_layout()
plt.show()

# 可选保存
# plt.savefig("NOx自动绘图_no2.png", dpi=300, bbox_inches='tight')
