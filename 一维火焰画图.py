import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import os

# ======================
# 配置信息
# ======================
# 指向模拟脚本生成的 CSV 文件路径
CSV_PATH = r"C:\Users\14680\Desktop\article prepare\program\掺氢比电压0\all_results_corrected.csv"
OUTPUT_DIR = os.path.dirname(CSV_PATH)

# ======================
# 绘图设置（期刊风格）
# ======================
plt.rcParams["font.family"] = "Times New Roman"
plt.rcParams["mathtext.fontset"] = "stix"  # 使数学公式字体更接近 Times
sns.set_context("paper", font_scale=1.5)
sns.set_style("ticks")


def plot_nox_results(csv_path):
    if not os.path.exists(csv_path):
        print(f"❌ 错误：在路径 {csv_path} 下找不到数据文件！")
        return

    # 读取数据
    df = pd.read_csv(csv_path)

    # 确保电压是数值型并排序
    df = df.sort_values(by=["H2_Ratio", "Voltage"])

    # 获取所有的物种（NO, NO2 等）
    species_list = df['Species'].unique()

    for s in species_list:
        print(f"📊 正在绘制: {s} ...")
        plt.figure(figsize=(10, 7))

        # 筛选当前物种数据
        df_sub = df[df['Species'] == s].copy()

        # 将掺氢比转为带单位的字符串，方便图例显示
        df_sub['H2_Ratio_Label'] = df_sub['H2_Ratio'].apply(lambda x: f"$\mathrm{{H_2}}$: {x:.2f}")

        # 使用 Seaborn 绘图
        # hue: 不同机理颜色不同
        # style: 不同掺氢比线型不同
        ax = sns.lineplot(
            data=df_sub,
            x="Voltage",
            y="Value_ppm",
            hue="Mechanism",
            style="H2_Ratio_Label",
            markers=True,
            markersize=10,
            linewidth=2,
            alpha=0.8
        )

        # 设置标题和标签（支持 LaTeX）
        plt.title(f"Comparison of {s} Emissions (@15% $\mathrm{{O_2}}$ Ref)", fontsize=16, pad=15)
        plt.ylabel("Corrected Concentration (ppm)", fontsize=14)
        plt.xlabel("Voltage (kV)", fontsize=14)

        # 细节优化
        plt.grid(True, linestyle='--', alpha=0.5)
        sns.despine()  # 去掉上方和右侧的边框

        # 图例美化：放在图外右侧
        plt.legend(
            title="Mech & Hydrogen Fraction",
            bbox_to_anchor=(1.02, 1),
            loc='upper left',
            frameon=True,
            fontsize=11
        )

        # 自动调整布局防止文字遮挡
        plt.tight_layout()

        # 保存图片
        save_name = os.path.join(OUTPUT_DIR, f"Plot_{s}_Comparison.png")
        plt.savefig(save_name, dpi=600)  # 600 DPI 满足绝大多数期刊要求
        print(f"✅ 已保存: {save_name}")


if __name__ == "__main__":
    plot_nox_results(CSV_PATH)
    plt.show()