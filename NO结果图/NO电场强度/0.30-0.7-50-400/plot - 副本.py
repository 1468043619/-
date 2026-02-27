import numpy as np
import matplotlib.pyplot as plt
from matplotlib.ticker import LogLocator, LogFormatter
import pandas as pd

# -------- plot H2O --------
df1 = pd.read_csv("output_H2NH3AIR.csv")
df1.columns = [col.strip() for col in df1.columns]
t1 = df1['Time(s)'].values
ppm1 = 1e6*df1['H2O'].values/df1['N_gas(#/cm^3)'].values
plt.plot(t1, ppm1, linewidth=1.5, label=r'$\mathrm{H2O}$, ChemPlasKin', color='r')
plt.xlabel("Time (ms)", fontsize=14)
plt.ylabel("Mole Fraction (ppm)", fontsize=14)
plt.tick_params(axis='both', which='major', labelsize=12)
plt.ylim(0, 1000)
plt.xlim(0, 0.03)
plt.legend(fontsize=12, loc='upper left')
plt.tight_layout()
plt.show()
# -------- plot O2(a1) --------
df1 = pd.read_csv("output_H2NH3AIR.csv")
df1.columns = [col.strip() for col in df1.columns]
t1 = df1['Time(s)'].values
ppm1 = 1e6*df1['OH'].values/df1['N_gas(#/cm^3)'].values
plt.plot(t1, ppm1, linewidth=1.5, label=r'$\mathrm{OH}$, ChemPlasKin', color='b')
plt.xlabel("Time (ms)", fontsize=14)
plt.ylabel("Mole Fraction (ppm)", fontsize=14)
plt.tick_params(axis='both', which='major', labelsize=12)
plt.ylim(0, 1000)
plt.xlim(0, 0.03)
plt.legend(fontsize=12, loc='upper left')
plt.tight_layout()
plt.show()