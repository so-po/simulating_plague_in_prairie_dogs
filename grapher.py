from main import *
import re


iterations = 2
sim_length = 500

# RUN SIMS:

for i in range(0, iterations):
    run_simulation(sim_length, f"./data_output/run_{i}.csv")


# GRAPH OUTPUTS:

for i in range(0, iterations):
    with open(f"./data_output/run_{i}.csv", "r", encoding="utf-8") as file:
        # in order: t, S, V, Ec, Ef, Ic,If,M,N,Fsq,Fsh,Feq,Feh,Fiq1,Fih1,Fiq2,Fih2
        data = []
        for line in file:
            array = re.split(',', line.rstrip())
            for j in range(0, len(array)):
                array[j] = float(array[j])
            data.append(array)
        data = np.array(data) 

        plt.plot(data[:, 0], data[:, 7]/200, color='red')
        plt.title(f'Run {i}: Proportion of Original Host Population Alive')
        plt.xlabel('Time (days)')
        plt.ylabel('Proportion of original population alive')
        plt.show()



