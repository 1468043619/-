import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os
import re

# ======================
# 路径设置
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同当量比"
CSV_FILE = os.path.join(BASE_DIR, "all_rop_data.csv")

# ======================
# 读取数据
# ======================
if not os.path.exists(CSV_FILE):
    print(f"错误：未找到文件 {CSV_FILE}")
    exit()

df = pd.read_csv(CSV_FILE)

if df.empty:
    print("数据为空，无法绘图")
    exit()

# ======================
# 反应式格式化（数字变下标）
# 例如 NH3 → NH₃
# ======================
def format_reaction_equation(eq):
    def repl(m):
        return r"$\mathrm{%s_{%s}}$" % (m.group(1), m.group(2))
    # 匹配字母后紧跟数字的情况
    return re.sub(r'([A-Za-z]+)(\d+)', repl, eq)

df["Reaction"] = df["Reaction"].apply(format_reaction_equation)

# ======================
# 按 ROP 平均值绝对值排序
# ======================
reaction_order = (
    df.groupby("Reaction")["ROP"]
    .mean()
    .abs()
    .sort_values()
)
df["sort_key"] = df["Reaction"].map(reaction_order)
df_sorted = df.sort_values("sort_key", ascending=True)

# Condition 排序
condition_order = sorted(df_sorted["Condition"].unique())


# ======================
# 终极字体统一设置
# ======================
plt.rcParams["font.family"] = "serif"
plt.rcParams["font.serif"] = ["Times New Roman"]

# 关键：这两行强制 LaTeX 渲染器使用和正文完全一样的字体文件
plt.rcParams["mathtext.fontset"] = "custom"
plt.rcParams["mathtext.rm"] = "Times New Roman"
plt.rcParams["mathtext.it"] = "Times New Roman:italic"
plt.rcParams["mathtext.bf"] = "Times New Roman:bold"

# 解决负号显示为方块的问题
plt.rcParams["axes.unicode_minus"] = False

# 建议不要在绘图函数里再次调用 sns.set_context，
# 因为它有时会重置 rcParams。直接用 plt 调整。
plt.rcParams["font.size"] = 32
plt.rcParams["axes.labelsize"] = 30
plt.rcParams["xtick.labelsize"] = 32
plt.rcParams["ytick.labelsize"] = 32
# ======================
# 创建画布
# ======================
fig = plt.figure(figsize=(20, 10))

# ======================
# 绘制横向柱状图
# ======================
ax = sns.barplot(
    data=df_sorted,
    y="Reaction",
    x="ROP",
    hue="Condition",
    hue_order=condition_order,
    orient="h",
    edgecolor="none",
    alpha=0.85,
    dodge=True,
    width=0.7
)

# 添加 x=0 参考线
plt.axvline(0, color="black", lw=1.5)

# 坐标轴标签
plt.xlabel("Integrated ROP (mol/m³·s)", fontsize=30, fontweight="bold")
plt.ylabel("")
plt.xticks(fontsize=32)
plt.yticks(fontsize=32)

# ======================
# 图例格式化与位置控制
# ======================
handles, labels = ax.get_legend_handles_labels()

def format_legend_label(text):
    # 数字变下标
    def repl(m):
        return r"%s_{%s}" % (m.group(1), m.group(2))
    text = re.sub(r'([A-Za-z]+)(\d+)', repl, str(text))
    # 转义特殊符号并处理空格
    text = text.replace("%", r"\%").replace(" ", r"\ ")
    return r"$\mathbf{%s}$" % text

new_labels = [format_legend_label(label) for label in labels]

# 创建图例
# loc="upper left", bbox_to_anchor=(1.02, 1) 表示图例左上角位于绘图区右侧外一点点
legend = plt.legend(
    handles,
    new_labels,
    fontsize=32,
    frameon=False,
    loc="upper left",
    bbox_to_anchor=(0.68, 1),
    borderaxespad=0.
)

# ======================
# 关键布局调整
# ======================
# left=0.3 给左侧长反应式留空间
# right=0.8 给右侧图例留出 20% 的画布宽度
plt.subplots_adjust(left=0.3, right=0.8, top=0.9, bottom=0.1)

# 去掉右边框和上边框
sns.despine()

# ======================
# 保存图片
# ======================
save_path = os.path.join(BASE_DIR, "ROP_integrated_comparison.png")

# 使用 bbox_extra_artists 确保 legend 被计入裁剪范围
plt.savefig(
    save_path,
    dpi=300,
    bbox_inches="tight",
    bbox_extra_artists=(legend,)
)

plt.show()

print(f"成功！图表已保存至: {save_path}")