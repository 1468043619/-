import pandas as pd
import os

# ------------------ 参数 ------------------
input_csv = r"C:\Users\14680\Desktop\sensitivity_NO.csv"
output_dir = r"C:\Users\14680\Desktop\sensitivity_csv"
os.makedirs(output_dir, exist_ok=True)

# ------------------ 读取数据 ------------------
df = pd.read_csv(input_csv)

# ------------------ 区分反应类型 ------------------
def classify_reaction(reac_str):
    if "=>" in reac_str and "<=>" not in reac_str:
        return "Plasma"       # 放电反应
    elif "<=>" in reac_str:
        return "Oxidation"    # 氧化反应
    else:
        return "Other"

df["reaction_type"] = df["reaction"].apply(classify_reaction)

# ------------------ 添加绝对值列 ------------------
df["abs_sensitivity"] = df["sensitivity"].abs()

# ------------------ 分表并排序 ------------------
df_plasma = df[df["reaction_type"] == "Plasma"].sort_values(by="abs_sensitivity", ascending=False)
df_oxidation = df[df["reaction_type"] == "Oxidation"].sort_values(by="abs_sensitivity", ascending=False)

# ------------------ 保存 ------------------
csv_plasma = os.path.join(output_dir, "OH_sensitivity_plasma_sorted.csv")
csv_oxidation = os.path.join(output_dir, "OH_sensitivity_oxidation_sorted.csv")

df_plasma.to_csv(csv_plasma, index=False)
df_oxidation.to_csv(csv_oxidation, index=False)

print(f"Plasma reactions saved to: {csv_plasma}")
print(f"Oxidation reactions saved to: {csv_oxidation}")

# ================== 参数 ==================
input_dir = r"C:\Users\14680\Desktop\sensitivity_csv"
output_dir = r"C:\Users\14680\Desktop\sensitivity_plots"
os.makedirs(output_dir, exist_ok=True)

csv_plasma = os.path.join(input_dir, "OH_sensitivity_plasma_sorted.csv")
csv_oxidation = os.path.join(input_dir, "OH_sensitivity_oxidation_sorted.csv")

