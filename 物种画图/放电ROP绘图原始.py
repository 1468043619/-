import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# ======================
# 配置
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力2"
CSV_NAME = "sensitivity_NO.csv"   # CSV文件里假设格式：行=reactions，列=不同工况
target_species = "NO"

# ======================
# 读取CSV
# ======================
csv_path = os.path.join(BASE_DIR, CSV_NAME)
df = pd.read_csv(csv_path, index_col=0)  # 假设第一列是反应标签

# ======================
# 按敏感性绝对值排序，选top N反应
# ======================
top_N = 8
mean_abs_vals = df.abs().mean(axis=1)
top_reactions = mean_abs_vals.sort_values(ascending=False).index[:top_N]
df_top = df.loc[top_reactions].iloc[::-1]  # 为了绘图小上大下

# ======================
# 转成长格式
# ======================
df_long = df_top.reset_index().melt(
    id_vars='index',
    var_name='Condition',
    value_name='Sensitivity'
).rename(columns={'index': 'Reaction'})

# ======================
# 绘图
# ======================
plt.figure(figsize=(12, 8))
sns.barplot(
    data=df_long,
    y='Reaction',
    x='Sensitivity',
    hue='Condition',
    orient='h',
    dodge=True,      # 每个工况的条并排
    palette='tab10'  # 可改颜色
)
plt.axvline(0, color='gray', linewidth=0.8)
plt.xlabel("Sensitivity Coefficient")
plt.ylabel("Reaction")
plt.title(f"Sensitivity Comparison for Top {top_N} Reactions (Target: {target_species})")
plt.legend(title='Condition', fontsize=8, loc='best')
plt.tight_layout()

# 保存图
save_path = os.path.join(BASE_DIR, f"{target_species}_sensitivity_comparison_top{top_N}.png")
plt.savefig(save_path)
plt.show()

print(f"跨工况敏感性柱状图已保存：{save_path}")
