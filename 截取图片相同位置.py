import pandas as pd
import re

df = pd.read_csv(r"C:\Users\14680\Desktop\article prepare\program\不同压力2\0.6bar\ROP_result_H2_ROP_Top50.csv")

def split_species(side):
    species = [s.strip() for s in side.split('+')]
    species = [re.sub(r'^\d+\s*', '', s) for s in species]  # 去掉系数
    return species

def get_ROP_percent(chem1, chem2):
    results = []

    for idx, row in df.iterrows():
        reaction = row['Reaction']
        if '<=>' in reaction:
            left, right = reaction.split('<=>')
        elif '=>' in reaction:
            left, right = reaction.split('=>')
        else:
            continue

        left_species = split_species(left)
        right_species = split_species(right)

        # 可逆判断：chem1在一边，chem2在另一边
        if (chem1 in left_species and chem2 in right_species) or (chem2 in left_species and chem1 in right_species):
            results.append(row)

    if not results:
        print(f"没有找到 {chem1} 与 {chem2} 分别在两边的反应。")
        return None

    df_target = pd.DataFrame(results)
    total_percent = df_target['Percentage (%)'].sum()

    print(f"\n===== {chem1} ↔ {chem2} 的反应筛选结果 =====")
    print(df_target[['Reaction', 'Percentage (%)']])
    print(f"\n👉 总百分比（{chem1} ↔ {chem2}）：{total_percent:.6f} %")

    return df_target, total_percent

# 示例调用
get_ROP_percent("HNO", "NO")
get_ROP_percent("NH", "NO")
get_ROP_percent("NH2", "NO")
get_ROP_percent("NO", "N2")
get_ROP_percent("NO", "NNH")
