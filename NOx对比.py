
import cantera as ct
import pandas as pd
import matplotlib.pyplot as plt
import os
import seaborn as sns
import re

# ======================
# 配置信息
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\掺氢比电压0"
INPUT_FILENAME = "finalOutputFile.csv"
SAVE_CSV_NAME = "all_results_corrected.csv"

MECHANISMS = {
    "Wang": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\wang-NH3H2\CEU-NH3.yaml",
    "Zhang": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\zhang-NH3H2\mechanism.yaml",
    "Pan": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\pan-NH3H2\chem_LTNGNH3.yaml",
    "han": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
}

TARGET_SPECIES = ['NO', 'NO2']


def parse_folder_name(name):
    """从文件夹名提取掺氢比和电压，例如 '0.30-12.5' -> (0.3, 12.5)"""
    match = re.match(r"(\d+\.?\d*)-(\d+\.?\d*)", name)
    if match:
        return float(match.group(1)), float(match.group(2))
    return None, None


def run_simulations_to_csv():
    """第一部分：运行所有模拟并保存到 CSV"""
    all_results = []
    folders = [f for f in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, f))]

    print(f"🚀 开始模拟，共检测到 {len(folders)} 个工况...")

    for folder_name in folders:
        h2_ratio, voltage = parse_folder_name(folder_name)
        if h2_ratio is None: continue

        folder_path = os.path.join(BASE_DIR, folder_name)
        input_file = os.path.join(folder_path, INPUT_FILENAME)
        if not os.path.exists(input_file): continue

        input_data = pd.read_csv(input_file)

        for mech_name, mech_path in MECHANISMS.items():
            print(f"正在计算: {folder_name} | 机理: {mech_name}")
            try:
                gas = ct.Solution(mech_path)
                valid_species = {s: input_data[s].iloc[0] for s in input_data.columns if s in gas.species_names}
                total = sum(valid_species.values())
                gas.TPX = input_data.get('T_gas(K)', pd.Series([300.0])).iloc[0], ct.one_atm, {k: v / total for k, v in
                                                                                               valid_species.items()}

                # 求解
                flame = ct.FreeFlame(gas, width=0.03)
                flame.set_refine_criteria(ratio=3, slope=0.1, curve=0.1)
                flame.solve(loglevel=0, auto=True)

                # 15% 氧浓度折算因子
                o2_idx = gas.species_index('O2')
                o2_meas_pct = min(max(flame.X[o2_idx, -1] * 100, 0.1), 20.5)
                dilution_factor = (21 - 15) / (21 - o2_meas_pct)

                for s in TARGET_SPECIES:
                    if s in gas.species_names:
                        val_raw_ppm = flame.X[gas.species_index(s), -1] * 1e6
                        all_results.append({
                            "H2_Ratio": h2_ratio,
                            "Voltage": voltage,
                            "Mechanism": mech_name,
                            "Species": s,
                            "Value_ppm": val_raw_ppm * dilution_factor,
                            "Raw_O2_pct": o2_meas_pct
                        })
            except Exception as e:
                print(f"  ❌ 失败: {mech_name} @ {folder_name}: {e}")

    # 保存 CSV
    df = pd.DataFrame(all_results)
    csv_path = os.path.join(BASE_DIR, SAVE_CSV_NAME)
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"\n💾 所有结果已存入: {csv_path}")
    return df


def plot_from_csv(csv_path):
    """第二部分：读取 CSV 并绘图"""
    if not os.path.exists(csv_path):
        print("错误：找不到结果 CSV 文件，请先运行模拟。")
        return

    df = pd.read_csv(csv_path)
    print("📊 正在根据 CSV 数据生成图表...")

    # 设置期刊风格字体
    plt.rcParams["font.family"] = "Times New Roman"
    sns.set_context("paper", font_scale=1.2)
    sns.set_style("ticks")

    for s in TARGET_SPECIES:
        plt.figure(figsize=(9, 6))
        df_sub = df[df['Species'] == s].sort_values("Voltage")

        # 将 H2_Ratio 转为 category 确保图例整齐
        df_sub['H2_Ratio_Str'] = df_sub['H2_Ratio'].apply(lambda x: f"{x:.2f} H2")

        # 绘图：横轴-电压，颜色-机理，线型-掺氢比
        ax = sns.lineplot(
            data=df_sub,
            x="Voltage",
            y="Value_ppm",
            hue="Mechanism",
            style="H2_Ratio_Str",
            markers=True,
            markersize=8,
            dashes=True,
            linewidth=1.5
        )

        plt.title(f"Predicted {s} Emissions (@15% $O_2$ Ref)", fontsize=14)
        plt.ylabel("Concentration (ppm)")
        plt.xlabel("Voltage (kV)")
        plt.grid(True, linestyle=':', alpha=0.6)

        # 优化图例放置
        plt.legend(title="Mech & Hydrogen", bbox_to_anchor=(1.02, 1), loc='upper left', frameon=True)

        plt.tight_layout()
        save_path = os.path.join(BASE_DIR, f"{s}_Comparison_Trend.png")
        plt.savefig(save_path, dpi=300)
        print(f"✅ 已生成图表: {save_path}")


# ======================
# 主程序
# ======================
if __name__ == "__main__":
    # 1. 先计算并储存
    results_df = run_simulations_to_csv()

    # 2. 再根据储存的文件画图
    plot_from_csv(os.path.join(BASE_DIR, SAVE_CSV_NAME))

    plt.show()