import pandas as pd
import matplotlib.pyplot as plt

# 从Excel文件读取数据
file_path = 'no1.xlsx'  # 确保文件路径正确
df = pd.read_excel(file_path, sheet_name='Sheet1')

# 检查数据读取是否正确
print(df.head())  # 打印前几行数据确认

# 设置中文字体
plt.rcParams['font.sans-serif'] = ['SimHei']  # 替换为系统中已有的中文字体
plt.rcParams['axes.unicode_minus'] = False    # 解决负号显示问题

# 绘制折线图
plt.figure(figsize=(10, 6))
plt.plot(df["约化电场"], df["0.2掺氢比"], marker='o', label='0.2掺氢比')
plt.plot(df["约化电场"], df["0.25掺氢比"], marker='s', label='0.25掺氢比')
plt.plot(df["约化电场"], df["0.3掺氢比"], marker='^', label='0.3掺氢比')

# 添加标题和标签
plt.title("NOx排放与约化电场的关系", fontsize=14)
plt.xlabel("约化电场", fontsize=12)
plt.ylabel("NOx排放", fontsize=12)
plt.legend(fontsize=12)
plt.grid(True, linestyle='--', alpha=0.6)
plt.ylim(2300, 3500)

# 显示图表
plt.tight_layout()
plt.show()

# 可选：保存图表
# plt.savefig("NOx排放与约化电场的关系.png", dpi=300, bbox_inches='tight')