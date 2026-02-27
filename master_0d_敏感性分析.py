import cantera as ct
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import logging
import os
import re

print("Cantera version:", ct.__version__)

# ======================
# 全局配置
# ======================

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("sensitivity_analysis.log"),
        logging.StreamHandler()
    ]
)

plt.rcParams['figure.constrained_layout.use'] = True

BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同掺氢比2"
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


def run_sensitivity(folder_path, target_species):
    logging.info(f"开始敏感性分析：{folder_path} -> 物种 {target_species}")

    try:
        data = pd.read_csv(os.path.join(folder_path, INPUT_FILENAME))
        data = merge_excited_species(data)
        To = data['T_gas(K)'].iloc[0] if 'T_gas(K)' in data.columns and 100 < data['T_gas(K)'].iloc[0] < 5000 else 290
        To = To + 1600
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

    sim.rtol = 1e-6
    sim.atol = 1e-15
    sim.rtol_sensitivity = 1e-6
    sim.atol_sensitivity = 1e-6

    for i in range(gas.n_reactions):
        reactor.add_sensitivity_reaction(i)

    times = np.linspace(0, 10e-3, 10000)
    sensitivities = []

    for t in times:
        sim.advance(t)
        S = [sim.sensitivity(target_species, i) for i in range(gas.n_reactions)]
        sensitivities.append(S)

    S_matrix = np.array(sensitivities)

    # -----------------------------
    # ✅ 两种方式二选一，注释掉不想用的部分
    # -----------------------------

    # -------【方法1：取平均值】-------
    final_S = np.mean(S_matrix, axis=0)
    t_info = "mean of all times"

    # -------【方法2：取绝对值最大点】-------
    # time_idx, rxn_idx = np.unravel_index(np.argmax(np.abs(S_matrix)), S_matrix.shape)
    # final_S = S_matrix[time_idx, :]
    # t_info = f"at t = {times[time_idx] * 1e3:.4f} ms"
    # -----------------------------

    # 接下来继续画图
    top_indices = np.argsort(np.abs(final_S))[::-1][:10]

    plt.figure(figsize=(10, 10))
    plt.barh(range(10)[::-1], final_S[top_indices][::-1])

    reaction_labels = []
    for i in top_indices:
        eq = gas.reaction(i).equation
        eq_tex = re.sub(r'([A-Za-z])([0-9]+)', r'\1_{\2}', eq)
        reaction_labels.append(f'${eq_tex}$')

    plt.yticks(range(10)[::-1], reaction_labels[::-1])
    plt.xlabel('Sensitivity Coefficient')
    plt.title(f'Top 10 Reactions Affecting {target_species} {t_info}')
    plt.grid(True, axis='x')
    plt.tight_layout()

    save_path = os.path.join(folder_path, f'{target_species}_sensitivity.png')
    plt.savefig(save_path)
    plt.show()

    logging.info(f"敏感性图已保存为: {save_path}")

    return {
        "folder": os.path.basename(folder_path),
        "top_indices": top_indices,
        "sensitivities": final_S[top_indices],
        "labels": reaction_labels
    }


if __name__ == "__main__":
    logging.info("开始批量敏感性分析任务")

    all_results = []

    for folder_name in os.listdir(BASE_DIR):
        folder_path = os.path.join(BASE_DIR, folder_name)
        if os.path.isdir(folder_path) and os.path.exists(os.path.join(folder_path, INPUT_FILENAME)):
            res = run_sensitivity(folder_path, target_species)
            if res:
                all_results.append(res)


    # ==========================
    # 新增：跨工况敏感性对比图
    # ==========================
    if all_results:
        import seaborn as sns

        # 收集所有工况中出现过的 reaction label
        all_reactions = set()
        for result in all_results:
            all_reactions.update(result["labels"])

        all_reactions = sorted(all_reactions)


        # 按电压大小排序工况，电压是文件夹名最后一段数字
        def extract_voltage(folder_name):
            try:
                return float(folder_name.split('-')[-1])
            except:
                return float('inf')  # 异常放后面


        # 按电压排序 all_results
        all_results_sorted = sorted(all_results, key=lambda x: extract_voltage(x["folder"]))

        # 构造 DataFrame，行是 reaction，列是工况，值是敏感性
        data = {}
        for result in all_results_sorted:
            folder = result["folder"]
            sensitivities = result["sensitivities"]
            labels = result["labels"]

            # 先对所有反应都填 0
            reaction_sens = dict.fromkeys(all_reactions, 0.0)

            # 填入该工况实际值
            for label, sens in zip(labels, sensitivities):
                reaction_sens[label] = sens

            data[folder] = reaction_sens

        df_plot = pd.DataFrame(data)

        # 按敏感系数绝对值平均值排序
        mean_abs_vals = df_plot.abs().mean(axis=1)
        top_N = 8
        top_reactions = mean_abs_vals.sort_values(ascending=False).index[:top_N]
        df_plot = df_plot.loc[top_reactions]

        # 若希望图中小上大下排列，则反转
        df_plot = df_plot.iloc[::-1]

        # 转成长格式
        df_long = df_plot.reset_index().melt(
            id_vars='index',
            var_name='Condition',
            value_name='Sensitivity'
        ).rename(columns={'index': 'Reaction'})

        # 绘图
        plt.figure(figsize=(12, 8))
        sns.barplot(
            data=df_long,
            y='Reaction',
            x='Sensitivity',
            hue='Condition',
            orient='h'
        )
        plt.axvline(0, color='gray', linewidth=0.8)
        plt.xlabel("Average Sensitivity Coefficient")
        plt.ylabel("Reaction")
        plt.title(f"Sensitivity Comparison for Top {top_N} Reactions (Target: {target_species})")
        plt.legend(title='Condition', fontsize=8, loc='best')
        plt.tight_layout()

        combined_path = os.path.join(BASE_DIR, f"{target_species}_sensitivity_comparison_top{top_N}_bar_vertical.png")
        plt.savefig(combined_path)
        plt.show()

        logging.info(f"跨工况敏感性对比柱状图已生成: {combined_path}")

    else:
        logging.warning("未找到任何敏感性分析结果，未生成跨工况对比图。")