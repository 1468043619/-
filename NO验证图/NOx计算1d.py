import cantera as ct
import numpy as np
import pandas as pd
import matplotlib.pyplot as plt
import os
import re
import logging
import sys

# ======================
# 控制台 UTF-8 支持
# ======================
if hasattr(sys.stdout, "reconfigure"):
    sys.stdout.reconfigure(encoding="utf-8")

# ======================
# 日志配置
# ======================
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
    handlers=[
        logging.FileHandler("nox_only.log", mode="w", encoding="utf-8"),
        logging.StreamHandler(sys.stdout)
    ]
)

# ======================
# 路径设置
# ======================
BASE_DIR = r"C:\Users\14680\Desktop\article prepare\program\不同压力"
# BASE_DIR = r"D:\大论文\模拟结果\当量比"
MECH_FILE = r"C:\Users\14680\Desktop\article prepare\program\yamlfile\han-NH3H2\hno_new_mod.yaml"
INPUT_FILENAME = "finalOutputFile.csv"

# ======================
# 固定参数
# ======================
PRESSURE = ct.one_atm
FLAME_WIDTH = 0.014
REF_O2 = 15.0  # 折算氧含量基准


def merge_excited_species(df: pd.DataFrame) -> pd.DataFrame:
    """
    合并振动态物种。
    按第一行处理，适用于每个工况文件只有一行数据的情况。
    """
    if df.empty:
        raise ValueError("输入 CSV 为空")

    merged = {}
    row = df.iloc[0]

    for col in df.columns:
        value = row[col]

        if col == "O(1D)":
            merged.setdefault("OX", 0.0)
            merged["OX"] += value
            continue

        m = re.match(r"([A-Za-z0-9]+)\(v\d+\)", col)
        if m:
            base_species = m.group(1)
            merged.setdefault(base_species, 0.0)
            merged[base_species] += value
        else:
            merged.setdefault(col, 0.0)
            merged[col] += value

    return pd.DataFrame([merged])


def get_valid_mole_fractions(data: pd.DataFrame, gas: ct.Solution) -> dict:
    """
    从输入表中提取机理里存在的物种并归一化。
    """
    valid_species = [s for s in data.columns if s in gas.species_names]
    mole_fractions = {s: float(data[s].iloc[0]) for s in valid_species}

    total = sum(mole_fractions.values())
    if total <= 0:
        raise ValueError("输入摩尔分数总和为零")

    return {k: v / total for k, v in mole_fractions.items()}


def get_outlet_x(flame, gas, species_name: str) -> float:
    """
    获取出口端最后一个网格点的摩尔分数。
    """
    if species_name not in gas.species_names:
        return 0.0
    return float(flame.X[gas.species_index(species_name), -1])


def calculate_nox(flame, gas, condition_name: str) -> dict:
    """
    计算出口 NOx，并按湿基折算到 15% O2。
    使用公式：
        O2_percent = x_O2 * 100
        NO_ppm@15%O2  = ((21 - 15) / (21 - O2_percent)) * x_NO  * 1e6
        NO2_ppm@15%O2 = ((21 - 15) / (21 - O2_percent)) * x_NO2 * 1e6
        NOx_ppm@15%O2 = NO_ppm@15%O2 + NO2_ppm@15%O2
    """
    x_no = get_outlet_x(flame, gas, "NO")
    x_no2 = get_outlet_x(flame, gas, "NO2")
    x_o2 = get_outlet_x(flame, gas, "O2")

    o2_percent = x_o2
    denom = 21.0 - o2_percent

    no_ppm_wet = x_no * 1e6
    no2_ppm_wet = x_no2 * 1e6
    nox_ppm_wet = (x_no + x_no2) * 1e6

    if abs(denom) < 1e-12:
        no_ppm_15 = np.nan
        no2_ppm_15 = np.nan
        nox_ppm_15 = np.nan
    else:
        factor = (21.0 - REF_O2) / denom
        no_ppm_15 = factor * x_no * 1e6
        no2_ppm_15 = factor * x_no2 * 1e6
        nox_ppm_15 = no_ppm_15 + no2_ppm_15

    return {
        "Condition": condition_name,
        "O2_x_outlet": x_o2,
        "O2_percent": o2_percent,
        "NO_ppm_wet": no_ppm_wet,
        "NO2_ppm_wet": no2_ppm_wet,
        "NOx_ppm_wet": nox_ppm_wet,
        "NO_ppm_at_15pct_O2": no_ppm_15,
        "NO2_ppm_at_15pct_O2": no2_ppm_15,
        "NOx_ppm_at_15pct_O2": nox_ppm_15,
    }


def run_one_case(folder_path: str):
    """
    读取单个工况并计算 NOx。
    """
    input_file = os.path.join(folder_path, INPUT_FILENAME)
    if not os.path.exists(input_file):
        logging.warning(f"缺少输入文件，跳过: {folder_path}")
        return None

    logging.info(f"开始处理: {folder_path}")

    try:
        data = pd.read_csv(input_file)
        data = merge_excited_species(data)
    except Exception as e:
        logging.error(f"读取输入文件失败: {folder_path}, {e}")
        return None

    try:
        gas = ct.Solution(MECH_FILE)
    except Exception as e:
        logging.error(f"加载机理失败: {e}")
        return None

    try:
        mole_fractions = get_valid_mole_fractions(data, gas)
        T0 = float(data.get("T_gas(K)", pd.Series([300.0])).iloc[0])
        gas.TPX = T0, PRESSURE, mole_fractions
        logging.info(f"入口温度: {T0:.2f} K")
    except Exception as e:
        logging.error(f"设置入口状态失败: {folder_path}, {e}")
        return None

    try:
        flame = ct.FreeFlame(gas, width=FLAME_WIDTH)
        flame.set_refine_criteria(ratio=2.0, slope=0.05, curve=0.1)
        flame.solve(loglevel=0, auto=True)
    except Exception as e:
        logging.error(f"火焰求解失败: {folder_path}, {e}")
        return None

    result = calculate_nox(flame, gas, os.path.basename(folder_path))
    logging.info(
        f"完成: {result['Condition']} | "
        f"O2={result['O2_percent']:.3f}% | "
        f"NOx(wet)={result['NOx_ppm_wet']:.3f} ppm | "
        f"NOx@15%O2={result['NOx_ppm_at_15pct_O2']:.3f} ppm"
    )
    return result


def save_results_and_plot(base_dir: str, results: list):
    """
    保存 NOx 结果并画图。
    """
    if not results:
        logging.warning("没有有效结果可保存")
        return

    df = pd.DataFrame(results)
    df = df.sort_values("Condition")

    csv_path = os.path.join(base_dir, "NOx_summary.csv")
    df.to_csv(csv_path, index=False, encoding="utf-8-sig")
    logging.info(f"NOx 汇总表已保存: {csv_path}")

    plt.figure(figsize=(10, 6))
    plt.plot(df["Condition"], df["NOx_ppm_at_15pct_O2"], marker="o")
    plt.ylabel("NOx @ 15% O2 (ppm)")
    plt.xlabel("Condition")
    plt.xticks(rotation=45, ha="right")
    plt.tight_layout()

    fig_path = os.path.join(base_dir, "NOx_at_15pct_O2.png")
    plt.savefig(fig_path, dpi=300)
    plt.show()

    logging.info(f"NOx 图已保存: {fig_path}")


def main():
    if not os.path.isdir(BASE_DIR):
        logging.error(f"BASE_DIR 不存在: {BASE_DIR}")
        return

    if not os.path.exists(MECH_FILE):
        logging.error(f"机理文件不存在: {MECH_FILE}")
        return

    results = []

    for folder_name in sorted(os.listdir(BASE_DIR)):
        folder_path = os.path.join(BASE_DIR, folder_name)
        input_file = os.path.join(folder_path, INPUT_FILENAME)

        if os.path.isdir(folder_path) and os.path.exists(input_file):
            result = run_one_case(folder_path)
            if result is not None:
                results.append(result)

    save_results_and_plot(BASE_DIR, results)
    logging.info("全部完成")


if __name__ == "__main__":
    main()