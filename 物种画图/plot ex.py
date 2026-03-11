import os
import pandas as pd
import matplotlib.pyplot as plt

# --- 配置参数 ---
# 修改为你电脑上的实际主路径
root_path = r'C:\Users\14680\Desktop\article prepare\program\新建文件夹'
# 你想要对比的物种名称（必须和 CSV 中的表头完全一致）
target_species = [' H2']
# 输出图片的保存路径
output_fig_path = os.path.join(root_path, 'comparison_plots.png')


def plot_species_comparison(root_dir, species_list):
    plt.figure(figsize=(10, 6))

    # 遍历 root_dir 下的所有子文件夹
    for subdir in os.listdir(root_dir):
        folder_path = os.path.join(root_dir, subdir)

        if os.path.isdir(folder_path):
            file_path = os.path.join(folder_path, 'output_H2NH3AIR.csv')

            if os.path.exists(file_path):
                try:
                    # 读取数据
                    df = pd.read_csv(file_path)

                    # 提取时间轴 (假设第一列是 Time(s))
                    time = df['Time(s)']

                    # 为每个指定的物种绘图
                    for species in species_list:
                        if species in df.columns:
                            # 这里的 label 包含了文件夹名和物种名，方便区分工况
                            label_name = f"{subdir}"
                            plt.plot(time, df[species], label=label_name)
                        else:
                            print(f"警告: 在 {subdir} 中未找到物种 {species}")
                except Exception as e:
                    print(f"读取 {subdir} 出错: {e}")

    # 图表修饰
    plt.xlabel('Time (s)')
    plt.ylabel('Concentration / Number Density')
    plt.title(r'H$_2$ Evolution Comparison', fontsize=14)
    # plt.xscale('log')  # 通常这类数据时间跨度大，建议用对数坐标
    # plt.yscale('log')  # 浓度跨度大也可以开启对数坐标
    plt.legend(bbox_to_anchor=(1.05, 1), loc='upper left', fontsize='small')
    plt.grid(False)
    plt.tight_layout()
    plt.xlim(0, 0.01)
    plt.ylim(1.20e18, 1.40e18)
    # 保存并显示
    plt.savefig(output_fig_path, dpi=300)
    plt.show()


if __name__ == "__main__":
    plot_species_comparison(root_path, target_species)