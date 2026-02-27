import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

# 通用单个物种绘图函数（保留原来的）
def plot_species(dataframe, species_column, label, color, ylim, xlabel="Time (ms)"):
    t = dataframe['Time(s)'].values * 1e3  # 转换时间为毫秒
    ppm = 1e6 * dataframe[species_column].values / dataframe['N_gas(#/cm^3)'].values
    plt.plot(t, ppm, linewidth=1.5, label=label, color=color)
    plt.xlabel(xlabel, fontsize=14)
    plt.ylabel("Mole Fraction (ppm)", fontsize=14)
    plt.tick_params(axis='both', which='major', labelsize=12)
    plt.ylim(ylim)
    plt.xlim(0, 210)
    plt.legend(fontsize=12, loc='upper left')
    plt.tight_layout()
    plt.show()

# 自动调整纵轴范围的多物种绘图函数
def plot_multiple_species(dataframe, species_list, label_list, color_list, title, xlabel="Time (ms)"):
    t = dataframe['Time(s)'].values * 1e3
    max_ppm = 0

    for species, label, color in zip(species_list, label_list, color_list):
        ppm = 1e6 * dataframe[species].values / dataframe['N_gas(#/cm^3)'].values
        plt.plot(t, ppm, linewidth=1.5, label=label, color=color)
        max_ppm = max(max_ppm, ppm.max())

    plt.xlabel(xlabel, fontsize=14)
    plt.ylabel("Mole Fraction (ppm)", fontsize=14)
    plt.tick_params(axis='both', which='major', labelsize=12)
    plt.ylim(0, max_ppm * 1.1)
    plt.xlim(0, 210)
    plt.title(title, fontsize=14)
    plt.legend(fontsize=12, loc='upper left')
    plt.tight_layout()
    plt.show()

# 读取数据
data = pd.read_csv("output_H2NH3AIR.csv")
data.columns = [col.strip() for col in data.columns]  # 去除列名空格

# 原始示例：绘制 H2O、OH、N2O、NO（可选）
plot_species(data, species_column='H2O', label=r'$\mathrm{H_2O}$, ChemPlasKin', color='r', ylim=(0, 1000))
plot_species(data, species_column='OH', label=r'$\mathrm{OH}$, ChemPlasKin', color='b', ylim=(0, 10))
plot_species(data, species_column='N2O', label=r'$\mathrm{N_2O}$, ChemPlasKin', color='g', ylim=(0, 100))
plot_species(data, species_column='NO', label=r'$\mathrm{NO}$, ChemPlasKin', color='m', ylim=(0, 100))

# 图1：H2 振动态
plot_multiple_species(
    data,
    species_list=['H2(v=1)', 'H2(v=2)', 'H2(v=3)'],
    label_list=[r'$\mathrm{H_2(v=1)}$', r'$\mathrm{H_2(v=2)}$', r'$\mathrm{H_2(v=3)}$'],
    color_list=['red', 'green', 'blue'],
    title='Vibrational States of H₂'
)

# 图2：O2 振动态
plot_multiple_species(
    data,
    species_list=['O2(v=1)', 'O2(v=2)'],
    label_list=[r'$\mathrm{O_2(v=1)}$', r'$\mathrm{O_2(v=2)}$'],
    color_list=['purple', 'orange'],
    title='Vibrational States of O₂'
)

# 图3：N2 振动态
plot_multiple_species(
    data,
    species_list=['N2(v=1)', 'N2(v=2)', 'N2(v=3)'],
    label_list=[r'$\mathrm{N_2(v=1)}$', r'$\mathrm{N_2(v=2)}$', r'$\mathrm{N_2(v=3)}$'],
    color_list=['cyan', 'magenta', 'brown'],
    title='Vibrational States of N₂'
)
