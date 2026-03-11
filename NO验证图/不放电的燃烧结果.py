import cantera as ct
import pandas as pd
import matplotlib.pyplot as plt
import os

# ======================
# 配置信息
# ======================
MECHANISMS = {
    "Wang": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\wang-NH3H2\CEU-NH3.yaml",
    "Zhang": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\zhang-NH3H2\mechanism.yaml",
    "Pan": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\pan-NH3H2\chem_LTNGNH3.yaml",
    "han": r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
}

# 设定工况
H2_RATIOS = [0.2, 0.25, 0.3]
T_IN = 290.0  # K
P_IN = ct.one_atm  # Pa
PHI = 0.7  # 当量比
TARGET_SPECIES = ['NO', 'NO2']
SAVE_DIR = r"C:\Users\14680\Desktop\article prepare\program\no_discharge_results"

if not os.path.exists(SAVE_DIR):
    os.makedirs(SAVE_DIR)


def run_specific_simulations():
    all_results = []

    for h2_ratio in H2_RATIOS:
        nh3_ratio = 1.0 - h2_ratio
        # 构造燃料组成字符串，例如 "NH3:0.8, H2:0.2"
        fuel_comp = f"NH3:{nh3_ratio}, H2:{h2_ratio}"

        for mech_name, mech_path in MECHANISMS.items():
            print(f"🚀 正在计算: H2={h2_ratio} | 机理: {mech_name}")
            try:
                gas = ct.Solution(mech_path)
                # 设置当量比: 燃料(NH3+H2), 氧化剂(Air), 当量比Phi, 温度, 压力
                gas.set_equivalence_ratio(PHI, fuel_comp, 'O2:1.0, N2:3.76')
                gas.TP = T_IN, P_IN

                # 建立一维自由火焰模型 (层流燃烧速度/结构)
                flame = ct.FreeFlame(gas, width=0.03)
                flame.set_refine_criteria(ratio=3, slope=0.05, curve=0.05)
                flame.solve(loglevel=0, auto=True)

                # --- 15% 氧浓度折算因子计算 ---
                # 获取火焰末端（烧后区）的 O2 浓度
                o2_idx = gas.species_index('O2')
                o2_meas_pct = flame.X[o2_idx, -1] * 100
                # 避免分母为0或负数（针对极端富燃情况，但在Phi=0.7时通常稳定）
                o2_meas_pct = min(max(o2_meas_pct, 0.1), 20.5)
                dilution_factor = (21 - 15) / (21 - o2_meas_pct)

                for s in TARGET_SPECIES:
                    if s in gas.species_names:
                        val_raw_ppm = flame.X[gas.species_index(s), -1] * 1e6
                        all_results.append({
                            "H2_Ratio": h2_ratio,
                            "Mechanism": mech_name,
                            "Species": s,
                            "Value_ppm": val_raw_ppm * dilution_factor,
                            "Raw_Value_ppm": val_raw_ppm,
                            "O2_Exit_pct": o2_meas_pct
                        })
            except Exception as e:
                print(f"  ❌ 失败: {mech_name} @ H2={h2_ratio}: {e}")

    return pd.DataFrame(all_results)


def plot_results(df):
    plt.rcParams["font.family"] = "Times New Roman"
    for s in TARGET_SPECIES:
        plt.figure(figsize=(8, 5))
        df_sub = df[df['Species'] == s]

        # 绘制折线图：横轴是掺氢比，不同颜色代表不同机理
        for mech in df_sub['Mechanism'].unique():
            data = df_sub[df_sub['Mechanism'] == mech].sort_values("H2_Ratio")
            plt.plot(data['H2_Ratio'], data['Value_ppm'], marker='o', label=mech)

        plt.title(f"{s} Emissions vs H2 Ratio (Phi={PHI}, T={T_IN}K)", fontsize=12)
        plt.xlabel("Hydrogen Fraction ($X_{H2}$)")
        plt.ylabel("Concentration @15% $O_2$ (ppm)")
        plt.grid(True, linestyle='--', alpha=0.7)
        plt.legend(title="Mechanism")

        save_path = os.path.join(SAVE_DIR, f"NoDischarge_{s}_Trend.png")
        plt.savefig(save_path, dpi=300)
        print(f"✅ 已保存图表: {save_path}")


# ======================
# 执行
# ======================
if __name__ == "__main__":
    results_df = run_specific_simulations()

    if not results_df.empty:
        # 保存数据
        csv_path = os.path.join(SAVE_DIR, "no_discharge_results.csv")
        results_df.to_csv(csv_path, index=False, encoding='utf-8-sig')
        print(f"\n💾 数据已存入: {csv_path}")

        # 绘图
        plot_results(results_df)
        plt.show()