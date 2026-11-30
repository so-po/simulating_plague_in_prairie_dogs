import os
import numpy as np
import matplotlib.pyplot as plt

from main import run_simulation
from parameters import disease_arrival_year

iterations = 10
sim_length = 365 * (disease_arrival_year + 10)  # h years proactive + 10 years of disease 
N0 = 200  # initial host population

T_COL, N_COL = 0, 8

os.makedirs("./data_output", exist_ok=True)

# RUN SIMS
for i in range(iterations):
    run_simulation(sim_length, f"./data_output/run_{i}.csv")
    print(f"{i + 1}/{iterations} runs complete")

# GRAPH OUTPUTS (all runs on one figure, plus the mean)
common_t = np.linspace(0, sim_length, 10 * sim_length)
N_sum = np.zeros_like(common_t)

for i in range(iterations):
    data = np.loadtxt(f"./data_output/run_{i}.csv", delimiter=",", ndmin=2)
    t = np.concatenate(([0.0], data[:, T_COL]))   # prepend the initial state
    N = np.concatenate(([N0], data[:, N_COL]))
    plt.plot(t, N / N0, color="red", alpha=0.2)
    N_sum += np.interp(common_t, t, N)            # holds last value if a run ended early (e.g. extinction)

plt.plot(common_t, N_sum / iterations / N0, color="black", label="mean")
plt.axhline(1.0, color="magenta", linestyle="-.", linewidth=1)  # starting population reference, like the paper
plt.title(f"Proportion of N0 alive ({iterations} stochastic runs)")
plt.xlabel("Time (days)")
plt.ylabel("Proportion of N0 alive")
plt.legend()
plt.show()