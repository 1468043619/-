import cantera as ct
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import logging
import os
import re
import seaborn as sns

print("Cantera version:", ct.__version__)

# ======================
# 格式化反应式，不加 $$
# ======================

def format_reaction_equation(eq):
    if pd.isna(eq):
        return ""
    eq_tex = re.sub(r'([A-Za-z])([0-9]+)', r'\1_{\2}', str(eq))
    return eq_tex

# ======================
# 全局配置
# ======================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("rop_analysis.log"),
        logging.StreamHandler()
    ]
)

plt.rcParams['figure.constrained_layout.use'] = True

BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\result2\0.30"
MECH_FILE = r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
INPUT_FILENAME = "finalOutputFile.csv"
target_species = 'OH'


def merge_excited_species(df):
    merged = {}
    for col in df.columns:
        if col == 'O(1D)':
            merged.setdefault('OX', 0.0)
            merged['OX'] += df[col].iloc[0]
        else:
            m = re.match(r"([A-Za-z0-9]+)\\(v\\d+\\)", col)
            if m:
                base_species = m.group(1)
                merged.setdefault(base_species, 0.0)
                merged[base_species] += df[col].iloc[0]
            else:
                merged.setdefault(col, 0.0)
                merged[col] += df[col].iloc[0]
    return pd.DataFrame([merged])


def normalize_mole_fractions(df):
    mole_fractions = df.iloc[0].to_dict()
    total = sum(mole_fractions.values())
    return {species: mole_fractions[species] / total for species in mole_fractions}


def calculate_total_ROP(gas, sim_times, rop_matrix, target_species):
    species_index = gas.species_index(target_species)
    reaction_contributions = []
    for r in range(gas.n_reactions):
        rop_values = [rop[r][species_index] for rop in rop_matrix]
        total_contrib = np.trapz(rop_values, sim_times)
        reaction_contributions.append(total_contrib)
    return np.array(reaction_contributions)


def run_rop(folder_path, target_species):
    logging.info(f"开始 ROP 分析：{folder_path} -> 物种 {target_species}")

    try:
        data = pd.read_csv(os.path.join(folder_path, INPUT_FILENAME))
        data = merge_excited_species(data)
        To = data['T_gas(K)'].iloc[0] if 'T_gas(K)' in data.columns and 100 < data['T_gas(K)'].iloc[0] < 5000 else 290
        To = To + 1100
        logging.info(f"输入温度: {To}")
    except Exception as e:
        logging.error(f"读取输入文件失败: {e}")
        return

    gas = ct.Solution(MECH_FILE)
    valid_species = [s for s in data.columns if s in gas.species_names and data[s].sum() > 1e-10]
    fuel_comp = normalize_mole_fractions(data[valid_species])

    if target_species not in gas.species_names:
        logging.error(f"物种 {target_species} 不存在于机理中")
        return

    gas.TPX = To, ct.one_atm, fuel_comp
    reactor = ct.IdealGasReactor(gas)
    sim = ct.ReactorNet([reactor])

    times = np.linspace(0, 10e-3, 10000)
    rop_matrix = []

    for t in times:
        sim.advance(t)

        partial_rop = []
        forward_rates = gas.forward_rates_of_progress
        reverse_rates = gas.reverse_rates_of_progress

        for r in range(gas.n_reactions):
            r_obj = gas.reaction(r)
            rop_r = forward_rates[r] - reverse_rates[r]
            reaction_rop = []
            for sp in gas.species_names:
                nu_prod = r_obj.products.get(sp, 0.0)
                nu_reac = r_obj.reactants.get(sp, 0.0)
                rop_species = (nu_prod - nu_reac) * rop_r
                reaction_rop.append(rop_species)
            partial_rop.append(reaction_rop)

        rop_matrix.append(partial_rop)

    rop_total = calculate_total_ROP(gas, times, rop_matrix, target_species)
    top_rop_idx = np.argsort(np.abs(rop_total))[::-1][:10]
    top_rop_values = rop_total[top_rop_idx]

    reaction_labels = []
    for i in top_rop_idx:
        eq = gas.reaction(i).equation
        eq_tex = format_reaction_equation(eq)
        reaction_labels.append(eq_tex)

    plt.figure(figsize=(10, 10))
    plt.barh(range(10)[::-1], top_rop_values[::-1], color='darkorange')
    plt.yticks(
        range(10)[::-1],
        [f"${label}$" for label in reaction_labels[::-1]]
    )
    plt.xlabel('Integrated ROP (kmol/m³)')
    plt.title(f'Top 10 ROP Contributors to {target_species}')
    plt.grid(True, axis='x')
    plt.tight_layout()

    save_path = os.path.join(folder_path, f'{target_species}_top10_rop.png')
    plt.savefig(save_path)
    plt.show()

    logging.info(f"ROP 图已保存为: {save_path}")

    return {
        "folder": os.path.basename(folder_path),
        "rop_indices": top_rop_idx,
        "rop_values": top_rop_values,
        "rop_labels": reaction_labels
    }


def plot_global_ROP(global_ROP_result, target_species, BASE_DIR):
    if not global_ROP_result:
        logging.warning("未找到任何 ROP CSV 数据，未生成跨工况对比图。")
        return

    # 统计每条反应出现次数
    reaction_counts = {
        rxn: len(entries) for rxn, entries in global_ROP_result.items()
    }

    # 挑出出现次数最多的前10条反应
    top_rxns = sorted(
        reaction_counts, key=reaction_counts.get, reverse=True
    )[:10]

    # 收集所有出现过的工况名称
    all_conditions = set()
    for rxn in top_rxns:
        for cond, val in global_ROP_result[rxn]:
            all_conditions.add(cond)

    # 排序工况，提取“-”后面的数字用于排序
    def extract_last_number(s):
        try:
            return float(s.strip().split("-")[-1])
        except Exception:
            return float("inf")

    all_conditions = sorted(all_conditions, key=extract_last_number)

    # 整理数据
    data = []
    for rxn in top_rxns:
        cond_val_dict = dict(global_ROP_result[rxn])
        values = [cond_val_dict.get(cond, 0.0) for cond in all_conditions]
        data.append(values)

    df_plot = pd.DataFrame(data, index=top_rxns, columns=all_conditions)

    # 按各反应绝对值平均大小排序
    mean_abs_vals = df_plot.abs().mean(axis=1)
    sorted_rxns = mean_abs_vals.sort_values(ascending=True).index.tolist()
    df_plot = df_plot.loc[sorted_rxns]

    # 变成长数据格式
    df_long = df_plot.reset_index().melt(
        id_vars='index',
        var_name='Condition',
        value_name='ROP'
    ).rename(columns={'index': 'Reaction'})

    # 格式化公式
    df_long['Reaction'] = df_long['Reaction'].apply(format_reaction_equation)
    df_long['Reaction'] = df_long['Reaction'].apply(lambda s: f"${s}$")

    # 绘图
    plt.figure(figsize=(10, 8))
    sns.barplot(
        data=df_long,
        y='Reaction',
        x='ROP',
        hue='Condition',
        orient='h'
    )
    plt.axvline(0, color='gray', linewidth=0.8)
    plt.xlabel("Integrated ROP [kmol/m³]")
    plt.ylabel("Reaction")
    plt.title(f"ROP Integral Comparison for Top 10 Reactions (Target: {target_species})")
    plt.legend(title='Condition', fontsize=8, loc='best')
    plt.tight_layout()

    combined_path = os.path.join(BASE_DIR, f"{target_species}_ROP_integrated_comparison_top10_bar_vertical.png")
    plt.savefig(combined_path)
    plt.close()

    logging.info(f"跨工况 ROP 对比柱状图已生成: {combined_path}")


if __name__ == "__main__":
    logging.info("开始批量 ROP 分析任务")

    all_results = []
    global_ROP_result = dict()

    for folder_name in os.listdir(BASE_DIR):
        folder_path = os.path.join(BASE_DIR, folder_name)
        if os.path.isdir(folder_path) and os.path.exists(os.path.join(folder_path, INPUT_FILENAME)):
            res = run_rop(folder_path, target_species)
            if res:
                all_results.append(res)
                for idx, value in zip(res["rop_indices"], res["rop_values"]):
                    rxn_eq = res["rop_labels"][list(res["rop_indices"]).index(idx)]
                    global_ROP_result.setdefault(rxn_eq, [])
                    global_ROP_result[rxn_eq].append((res["folder"], value))

    # 调用全局对比图
    plot_global_ROP(global_ROP_result, target_species, BASE_DIR)
