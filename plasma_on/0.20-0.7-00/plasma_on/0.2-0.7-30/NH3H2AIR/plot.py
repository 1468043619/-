import numpy as np
import matplotlib.pyplot as plt
import pandas as pd

def plot_species(dataframe, species_column, label, color, ylim, xlabel="Time (ms)"):
    """
    通用绘图函数，用于绘制某特定物种的摩尔分数（ppm）随时间变化。
    """
    t = dataframe['Time(s)'].values * 1e3  # 转换时间为毫秒
    ppm = 1e6 * dataframe[species_column].values / dataframe['N_gas(#/cm^3)'].values
    plt.plot(t, ppm, linewidth=1.5, label=label, color=color)
    plt.xlabel(xlabel, fontsize=14)
    plt.ylabel("Mole Fraction (ppm)", fontsize=14)
    plt.tick_params(axis='both', which='major', labelsize=12)
    plt.ylim(ylim)
    plt.xlim(0, 210)  # 时间范围0-30ms
    plt.legend(fontsize=12, loc='upper left')
    plt.tight_layout()
    plt.show()

# 读取数据
data = pd.read_csv("output_H2NH3AIR.csv")
data.columns = [col.strip() for col in data.columns]  # 去除列名的多余空格

# 绘制 H2O
plot_species(data, species_column='H2O', label=r'$\mathrm{H_2O}$, ChemPlasKin', color='r', ylim=(0, 1000))

# 绘制 OH
plot_species(data, species_column='OH', label=r'$\mathrm{OH}$, ChemPlasKin', color='b', ylim=(0, 10))

# 绘制 N2O
plot_species(data, species_column='N2O', label=r'$\mathrm{N_2O}$, ChemPlasKin', color='g', ylim=(0, 100))

# 绘制 NO
plot_species(data, species_column='NO', label=r'$\mathrm{NO}$, ChemPlasKin', color='m', ylim=(0, 100))