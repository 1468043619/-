import os
import pandas as pd
import matplotlib.pyplot as plt

# 主目录路径（请根据你的路径修改）
main_dir = r"C:\Users\14680\Desktop\article prepare\program\burnflame\plasma_on"

# 你要对比的物种（列名）
species_list = ['O1D']  # 你可以改成你需要的物种列表

# 创建一个字典用于保存最大值
max_values = {}

# 遍历每个物种，分别画图并记录最大值
for species in species_list:
    plt.figure(figsize=(10, 6))

    for folder_name in os.listdir(main_dir):
        folder_path = os.path.join(main_dir, folder_name)
        csv_path = os.path.join(folder_path, "flame_species_profile.csv")

        if os.path.isdir(folder_path) and os.path.exists(csv_path):
            try:
                df = pd.read_csv(csv_path)

                # 自动识别 Position 列和物种列
                position_col = next(col for col in df.columns if 'position' in col.lower())
                species_col = next(col for col in df.columns if col.strip().lower() == species.lower())

                # 画图
                plt.plot(df[position_col], df[species_col], label=folder_name)

                # 提取最大值
                max_val = df[species_col].max()

                # 保存到字典里
                if folder_name not in max_values:
                    max_values[folder_name] = {}
                max_values[folder_name][species] = max_val

            except Exception as e:
                print(f"跳过 {folder_name} 中的 {species}：原因：{e}")

    # 图形美化
    plt.xlabel("Position (cm)")
    plt.ylabel(f"{species} (ppm)")
    plt.title(f"{species} vs Position")
    plt.legend(title="Condition")
    plt.grid(True)
    plt.tight_layout()

    # 保存图像
    output_img = os.path.join(main_dir, f"{species}_vs_position.png")
    plt.savefig(output_img, dpi=300)
    plt.show()
    print(f"{species} 图像已保存到：{output_img}")

# 把最大值字典转成 DataFrame 并保存
max_df = pd.DataFrame.from_dict(max_values, orient='index')
max_csv_path = os.path.join(main_dir, "max_species_values_summary.csv")
max_df.to_csv(max_csv_path)

print(f"\n所有物种的最大值已保存为表格：{max_csv_path}")
