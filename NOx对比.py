import cantera as ct
import pandas as pd
import matplotlib.pyplot as plt
import os
import seaborn as sns
import re

# ======================
# 配置信息
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同掺氢比2"
INPUT_FILENAME = "finalOutputFile.csv"
SAVE_CSV_NAME = "all_results_corrected.csv"

MECHANISMS = {
    "han": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
}

TARGET_SPECIES = ['NO', 'NO2']


def parse_folder_name(name):
    """
    从文件夹名中尽量鲁棒地提取 H2_Ratio 和 Voltage
    兼容示例：
    - H2=0.20 Voltage=12.0kV
    - H2=0.20_Voltage=12.0kV
    - h2 0.20 voltage 12.0
    - 0.20-12.0
    """
    text = name.strip()

    # 方案1：优先匹配带标签的写法
    h2_match = re.search(r'(?i)H2\s*=?\s*([0-9]+(?:\.[0-9]+)?)', text)
    voltage_match = re.search(r'(?i)Voltage\s*=?\s*([0-9]+(?:\.[0-9]+)?)\s*k?V?', text)

    if h2_match and voltage_match:
        return float(h2_match.group(1)), float(voltage_match.group(1))

    # 方案2：兼容最原始的 0.20-12.0
    simple_match = re.match(r'^\s*([0-9]+(?:\.[0-9]+)?)\s*-\s*([0-9]+(?:\.[0-9]+)?)\s*$', text)
    if simple_match:
        return float(simple_match.group(1)), float(simple_match.group(2))

    # 方案3：兜底，若字符串里恰好只有两个数字，则默认第一个是 H2，第二个是 Voltage
    nums = re.findall(r'([0-9]+(?:\.[0-9]+)?)', text)
    if len(nums) == 2:
        return float(nums[0]), float(nums[1])

    return None, None


def safe_float(val, default=None):
    try:
        return float(val)
    except (TypeError, ValueError):
        return default


def run_simulations_to_csv():
    all_results = []
    folders = [f for f in os.listdir(BASE_DIR) if os.path.isdir(os.path.join(BASE_DIR, f))]

    print(f"🚀 开始模拟，共检测到 {len(folders)} 个工况...")

    for folder_name in folders:
        print(f"\n检查文件夹: {folder_name}")

        h2_ratio, voltage = parse_folder_name(folder_name)
        if h2_ratio is None or voltage is None:
            print(f"  ⚠️ 文件夹名无法解析，跳过: {folder_name}")
            continue

        folder_path = os.path.join(BASE_DIR, folder_name)
        input_file = os.path.join(folder_path, INPUT_FILENAME)

        if not os.path.exists(input_file):
            print(f"  ⚠️ 找不到输入文件: {input_file}")
            continue

        print(f"  ✅ 识别工况: H2={h2_ratio}, Voltage={voltage}")
        print(f"  ✅ 找到输入文件: {input_file}")

        try:
            input_data = pd.read_csv(input_file)
        except Exception as e:
            print(f"  ❌ CSV读取失败: {e}")
            continue

        if input_data.empty:
            print("  ⚠️ 输入 CSV 为空，跳过")
            continue

        for mech_name, mech_path in MECHANISMS.items():
            print(f"  正在计算: {folder_name} | 机理: {mech_name}")
            try:
                gas = ct.Solution(mech_path)

                valid_species = {}
                for col in input_data.columns:
                    if col in gas.species_names:
                        val = safe_float(input_data[col].iloc[0], default=None)
                        if val is not None and val > 0:
                            valid_species[col] = val

                if not valid_species:
                    print("    ⚠️ 没有可用物种组分，跳过")
                    continue

                total = sum(valid_species.values())
                if total <= 0:
                    print("    ⚠️ 有效组分总和 <= 0，跳过")
                    continue

                T_gas = 300.0
                if 'T_gas(K)' in input_data.columns:
                    T_gas = safe_float(input_data['T_gas(K)'].iloc[0], default=300.0)

                gas.TPX = T_gas, ct.one_atm, {k: v / total for k, v in valid_species.items()}

                flame = ct.FreeFlame(gas, width=0.03)
                flame.set_refine_criteria(ratio=3, slope=0.1, curve=0.1)
                flame.solve(loglevel=0, auto=True)

                o2_idx = gas.species_index('O2')
                o2_raw_pct = flame.X[o2_idx, -1] * 100.0
                o2_meas_pct = min(max(o2_raw_pct, 0.1), 20.5)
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
                            "Raw_Value_ppm": val_raw_ppm,
                            "Raw_O2_pct": o2_raw_pct,
                            "Corrected_O2_pct": o2_meas_pct,
                            "Dilution_Factor": dilution_factor
                        })

                print(f"    ✅ 计算完成，已写入 {len(TARGET_SPECIES)} 条结果")

            except Exception as e:
                print(f"    ❌ 失败: {mech_name} @ {folder_name}: {e}")

    if not all_results:
        print("\n⚠️ 没有任何有效结果，不写入 CSV。")
        return pd.DataFrame()

    df = pd.DataFrame(all_results)
    df = df.sort_values(["Species", "H2_Ratio", "Voltage", "Mechanism"]).reset_index(drop=True)

    csv_path = os.path.join(BASE_DIR, SAVE_CSV_NAME)
    df.to_csv(csv_path, index=False, encoding='utf-8-sig')
    print(f"\n💾 所有结果已存入: {csv_path}")
    return df


def plot_from_csv(csv_path):
    if not os.path.exists(csv_path):
        print("❌ 错误：找不到结果 CSV 文件，请先运行模拟。")
        return

    if os.path.getsize(csv_path) == 0:
        print("❌ 错误：结果 CSV 是空文件，无法绘图。")
        return

    try:
        df = pd.read_csv(csv_path)
    except pd.errors.EmptyDataError:
        print("❌ 错误：结果 CSV 没有内容，无法绘图。")
        return
    except Exception as e:
        print(f"❌ 读取结果 CSV 失败: {e}")
        return

    required_cols = {"H2_Ratio", "Voltage", "Mechanism", "Species", "Value_ppm"}
    if df.empty or not required_cols.issubset(df.columns):
        print("❌ 结果 CSV 为空或缺少必要列，无法绘图。")
        return

    print("📊 正在根据 CSV 数据生成图表...")

    plt.rcParams["font.family"] = "Times New Roman"
    sns.set_context("paper", font_scale=1.2)
    sns.set_style("ticks")

    n_mech = df["Mechanism"].nunique()

    for s in TARGET_SPECIES:
        df_sub = df[df["Species"] == s].copy()
        if df_sub.empty:
            print(f"⚠️ 无 {s} 数据，跳过绘图。")
            continue

        df_sub = df_sub.sort_values(["Voltage", "H2_Ratio"])
        df_sub["H2_Ratio_Str"] = df_sub["H2_Ratio"].map(lambda x: f"{x:.2f} H2")

        plt.figure(figsize=(9, 6))

        if n_mech > 1:
            ax = sns.lineplot(
                data=df_sub,
                x="Voltage",
                y="Value_ppm",
                hue="Mechanism",
                style="H2_Ratio_Str",
                markers=True,
                dashes=True,
                linewidth=1.5,
                markersize=8
            )
            legend_title = "Mechanism / H2 Ratio"
        else:
            ax = sns.lineplot(
                data=df_sub,
                x="Voltage",
                y="Value_ppm",
                hue="H2_Ratio_Str",
                style="H2_Ratio_Str",
                markers=True,
                dashes=True,
                linewidth=1.5,
                markersize=8
            )
            legend_title = "H2 Ratio"

        ax.set_title(f"Predicted {s} Emissions (@15% $O_2$ Ref)", fontsize=14)
        ax.set_ylabel("Concentration (ppm)")
        ax.set_xlabel("Voltage (kV)")
        ax.grid(True, linestyle=":", alpha=0.6)

        plt.legend(
            title=legend_title,
            bbox_to_anchor=(1.02, 1),
            loc="upper left",
            frameon=True
        )

        plt.tight_layout()
        save_path = os.path.join(BASE_DIR, f"{s}_Comparison_Trend.png")
        plt.savefig(save_path, dpi=300, bbox_inches="tight")
        print(f"✅ 已生成图表: {save_path}")


if __name__ == "__main__":
    results_df = run_simulations_to_csv()

    if not results_df.empty:
        plot_from_csv(os.path.join(BASE_DIR, SAVE_CSV_NAME))
        plt.show()
    else:
        print("⚠️ 没有有效模拟结果，跳过绘图。")