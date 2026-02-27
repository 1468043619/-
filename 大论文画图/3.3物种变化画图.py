import os
import pandas as pd
import matplotlib.pyplot as plt
import logging

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')

main_dir = r"C:\Users\14680\Desktop\article prepare\program\不同压力"
species_list = ['O1D']

for species in species_list:
    plt.figure(figsize=(7, 6))
    plotted_any = False   # 标记是否成功画出任何曲线

    for folder_name in os.listdir(main_dir):
        folder_path = os.path.join(main_dir, folder_name)
        csv_path = os.path.join(folder_path, "output_H2NH3AIR.csv")

        if os.path.isdir(folder_path) and os.path.exists(csv_path):
            try:
                df = pd.read_csv(csv_path)

                time_col = next((c for c in df.columns if 'time' in c.lower()), None)
                species_col = next((c for c in df.columns if c.strip().upper() == species.upper()), None)
                n_gas_col = next((c for c in df.columns if 'n_gas' in c.lower()), None)

                if not all([time_col, species_col, n_gas_col]):
                    logging.warning(f"跳过 {folder_name}：缺少必要列")
                    continue

                if (df[species_col] <= 0).any() or (df[n_gas_col] <= 0).any():
                    logging.warning(f"跳过 {folder_name}：存在非正数数据")
                    continue

                if (df[time_col] <= 0).any():
                    logging.warning(f"跳过 {folder_name}：时间存在<=0，无法对数")
                    continue

                species_ppm = (df[species_col] / df[n_gas_col]) * 1e6
                plt.plot(df[time_col], species_ppm, label=folder_name)

                plotted_any = True

            except Exception as e:
                logging.error(f"{folder_name} 发生错误：{e}")

    plt.xlim(1e-8, 0.03)
    plt.xlabel("Time (s)")
    plt.ylabel(f"{species} Concentration (ppm)")
    plt.title(f"{species} Concentration vs Time (ppm)")
    plt.legend(title="Condition")
    plt.grid(False)

    if plotted_any:
        try:
            plt.xscale('log')
            plt.yscale('log')
        except:
            plt.xscale('linear')
            plt.yscale('linear')

    plt.tight_layout()

    output_img = os.path.join(main_dir, f"{species}_ppm_vs_time.png")
    try:
        plt.savefig(output_img, dpi=300)
        logging.info(f"图像已保存：{output_img}")
    except:
        logging.error("保存失败")

    plt.show()
    plt.close()
