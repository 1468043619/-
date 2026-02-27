import pandas as pd
import os

# ========== 参数 ==========
FILE = r"C:\Users\14680\Desktop\article prepare\program\不同压力2\0.4\ROP_result.csv"
TARGET = "NH"   # 目标分子
TOP_N = 50      # 前N个

# ========== 读文件 ==========
df = pd.read_csv(FILE)

if TARGET not in df.columns:
    raise ValueError(f"在CSV文件中找不到目标物种 {TARGET}")

# 筛选目标列
df_target = df[["Reaction", TARGET]]

# 生成 & 消耗
gen = df_target[df_target[TARGET] > 0].copy()
cons = df_target[df_target[TARGET] < 0].copy()

# 排序取前N
top_gen = gen.sort_values(by=TARGET, ascending=False).head(TOP_N)
top_cons = cons.sort_values(by=TARGET, ascending=True).head(TOP_N)

# 归一化（百分比）
top_gen["Percent"] = top_gen[TARGET] / top_gen[TARGET].sum() * 100
top_cons["Percent"] = top_cons[TARGET] / top_cons[TARGET].sum() * 100

# 添加类型标记
top_gen["Type"] = "Generation"
top_cons["Type"] = "Consumption"

# 合并结果
result = pd.concat([top_gen, top_cons], ignore_index=True)

# ========== 保存 ==========
out_file = os.path.splitext(FILE)[0] + f"_{TARGET}_ROP_Top{TOP_N}.csv"
result.to_csv(out_file, index=False, encoding="utf-8-sig")

print(f"结果已保存到：{out_file}")
