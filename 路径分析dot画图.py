import pandas as pd
import re

def get_species_flux(csv_file, reaction_species="N2"):
    """
    计算某个物种在反应中的去向分布，自动剔除激发态/离子态
    :param csv_file: ROP结果CSV文件路径
    :param reaction_species: 反应物种（严格匹配，比如"N2"）
    :return: DataFrame (Reaction, Flux, Percent)
    """
    # 读取数据
    df = pd.read_csv(csv_file)

    if "Reaction" not in df.columns:
        raise ValueError("CSV 必须包含 'Reaction' 列")

    # 严格匹配 reaction_species 本体（排除括号、+号、数字等）
    pattern_main = rf'(^|\s|\+|<=>|\=){re.escape(reaction_species)}(?![\(\+\d])(\s|\+|$|<=>|\=)'
    df_species = df[df["Reaction"].str.contains(pattern_main, regex=True)].copy()

    if df_species.empty:
        print(f"⚠ 没有找到包含 '{reaction_species}' 的反应")
        return None

    # 剔除含有激发态/离子态的反应，例如 N2(V1)、N2+、N2(1A)
    exclude_pattern = rf'{re.escape(reaction_species)}[\(\+]'   # N2(…) 或 N2+
    df_species = df_species[~df_species["Reaction"].str.contains(exclude_pattern, regex=True)]

    if df_species.empty:
        print(f"⚠ 剔除激发态/离子态后，没有剩余的 {reaction_species} 相关反应")
        return None

    # 通量 = 绝对值（因为可能是生成/消耗）
    df_species["Flux"] = df_species.drop(columns=["Reaction"]).abs().sum(axis=1)

    # 总通量
    total_flux = df_species["Flux"].sum()

    # 百分比
    df_species["Percent"] = df_species["Flux"] / total_flux * 100

    return df_species[["Reaction", "Flux", "Percent"]].sort_values(by="Flux", ascending=False)


# ===================== 使用示例 =====================
if __name__ == "__main__":
    csv_file = r"C:\Users\14680\Desktop\article prepare\program\不同压力2\0.2bar\ROP_result.csv"

    result = get_species_flux(csv_file, reaction_species="NH3")
    print("===  去向分布（剔除激发态/离子态） ===")
    print(result)
    # print(result.head(20))  # 只显示前 20 行
    # # 保存 CSV
    # if result is not None:
    #     result.to_csv(r"C:\Users\14680\Desktop\N2_flux_distribution_clean.csv", index=False)
