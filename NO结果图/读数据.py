import os
import pandas as pd

# 替换为你的根目录路径
root_dir = r"C:\Users\14680\Desktop\article prepare\program\burnflame\NO结果图\NO能量沉积"  # 这里填你截图中这些文件夹所在的路径

# 用于保存结果
results = {}

# 遍历所有子文件夹
for folder_name in os.listdir(root_dir):
    folder_path = os.path.join(root_dir, folder_name)

    if os.path.isdir(folder_path):  # 确保是文件夹
        csv_path = os.path.join(folder_path, "output_plasma_final.csv")
        if os.path.exists(csv_path):
            try:
                df = pd.read_csv(csv_path)
                # 读取第一列第二行的数据（注意Python从0开始计数）
                value = df.iloc[1, 0]
                results[folder_name] = value
            except Exception as e:
                results[folder_name] = f"读取失败: {e}"
        else:
            results[folder_name] = "文件不存在"

# 打印结果
for folder, value in results.items():
    print(f"{folder}: {value}")
