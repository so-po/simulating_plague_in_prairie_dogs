from cProfile import Profile
from pstats import SortKey, Stats

import matplotlib
import matplotlib.pylab as plt
import math
import numpy as np

from parameters import *
from eventstate import *

def next_boundary(t, disease_introduced):
   ## Returns the next time boundary for the simulation
    year_start = 365 * math.floor(t / 365)
    candidates = [year_start + 359, year_start + 365]
    if not disease_introduced:
        candidates.append(365 * disease_arrival_year)
    return min(c for c in candidates if c > t)


def run_simulation(max_days=100, output_filepath='', record_interval=None):

    # ARGUMENTS: 
    # - max_days : number of days the simulation will run for before it stops
    # - output_filepath : If null or empty, ignored. Otherwise, write all the data from the sim to this file path. WILL OVERWRITE FILES.
    #   Data is written in a csv format as:
    #   t,S,V,Ec,Ef,Ic,If,M,N,Fsq,Fsh,Feq,Feh,Fiq1,Fih1,Fiq2,Fih2
    #   with each row being a run of the simulation.

    # ==== SET UP COMPARTMENTS: ====

    # host compartments:
    S = 200
    Ef = 0
    Ec = 0
    V = 0
    If = 0
    Ic = 0
    M = 0

    N = S+Ef+Ec+V+If+Ic

    # vector compartments:
    Fsq = 2500 
    Fsh = 1000
    Feq = 0
    Feh = 0
    Fiq1 = 0
    Fih1 = 0
    Fiq2 = 0
    Fih2 = 0

    t = 0 # time in days

    #keep track of values for graphing:
    vector_compartments = []
    host_compartments = []
    times = []

    record_k = 0  # index of the next grid time

    def record(at_time):
        times.append(at_time)
        host_compartments.append([S, V, Ec, Ef, Ic, If, M, S + Ef + Ec + V + If + Ic])
        vector_compartments.append([Fsq, Fsh, Feq, Feh, Fiq1, Fih1, Fiq2, Fih2])

    new_pups_born = 0
    females_before_birth_phase = 0
    disease_introduced = False
    birth_phase_started = False

    while t <= max_days:
        if (t%365) >= 359: # the birth phase happens for 6 days at the end of every year (ignoring leap years)
            if not birth_phase_started:
                #initialize birth variables: 
                # (birth is capped at 3.08 newborn pups per female):
                females_before_birth_phase = (S+V) * (2/3) #+V accounts for vacc females too. ratio of males to females is 1:2
                new_pups_born = 0
                birth_phase_started = True

        elif birth_phase_started: # exit birth phase
            birth_phase_started = False

            # vaccination pulse
            num_vaccinated = np.random.binomial(S, VE)
            V += num_vaccinated
            S -= num_vaccinated

            if disease_introduced and eta > 0:
                S  -= np.random.binomial(S,  eta)
                V  -= np.random.binomial(V,  eta)
                Ec -= np.random.binomial(Ec, eta)
                Ef -= np.random.binomial(Ef, eta)
                Ic -= np.random.binomial(Ic, eta)
                If -= np.random.binomial(If, eta)

        if not disease_introduced and t >= 365*disease_arrival_year: 
            Ic += 1
            disease_introduced = True

        N = S + Ef + Ec + V + If + Ic

        if (N == 0):
            print("ENDING SIMULATION RUN: Prairie dogs have gone extinct.")
            break


        # ==== CHOOSE EVENT : ====

        F_0 = Fsh + Feh #total number of fleas that can reproduce
        find_host_rate = (1-(math.e**(-1*a*(N/B))))
         
        d_now = d if (disease_introduced or not reactive_dusting) else 0 # insecticidal dustings
        mu_fd = mu_f + d_now

        event_rates = [ # array of tuples, containing: (event rate, name of event)
            # HOST EVENTS
            (mu*S, 'Susceptible Death'),
            (mu*Ec, 'Infectious (Contact) Death'),
            (mu*Ef, 'Infectious (Flea) Death'),
            (mu*V, 'Vaccinated Death'),
            (zeta*M, 'Reservoir Decay'),
            (beta_c*((Ic+If)/N)*S, 'Susceptible Inf. (Contact)'),
            (beta_r*(M/B)*S, 'Susceptible Inf. (Reservoir)'),
            ((beta_f1*Fiq1+ beta_f2*Fiq2)*find_host_rate*S, 'Susceptible Inf. (Flea)'),
            (lmbda*V, 'Loss of Immunity'),
            (sigma*Ec, 'End of latency (Contact)'),
            (sigma*Ef, 'End of latency (Flea)'),
            (alpha*Ic,'Plague Death (Contact)'),
            (alpha*If, 'Plague Death (Flea)'),

            # VECTOR EVENTS
            
            # BIRTH
            (r_f*(N/(1+N+F_0))*F_0, 'Flea Birth'),

            # DEATH (NATURAL & PLAGUE):
            (mu_fd*Fsq, 'Susceptible (Q) Death'),
            (mu_fd*Fsh, 'Susceptible (H) Death'),
            (mu_fd*Feq, 'Infectious (Q) Death'),
            (mu_fd*Feh, 'Infectious (H) Death'),

            (mu_fd*Fiq1, 'Early Stage (Q) Death'),
            (mu_fd*Fih1, 'Early Stage (H) Death'),
            (s*Fiq1, 'Early Stage (Q) P.D.'),
            (s*Fih1, 'Early Stage (H) P.D.'),

            (mu_fd*Fiq2, 'Late Stage (Q) Death'),
            (mu_fd*Fih2, 'Late Stage (H) Death'),
            (s*Fiq2, 'Late Stage (Q) P.D.'),
            (s*Fih2, 'Late Stage (H) P.D.'),
            (delta*Fsh,'Susceptible Leaves Host'),
            (find_host_rate*Fsq, 'Susceptible Finds Host'),
            (gamma*Fsh*((Ic+If)/N), 'Susceptible Infected'),

            (delta*Feh, 'Infectious Leaves Host'),
            (find_host_rate*Feq, 'Infectious Finds Host'),

            (tau*Feh, 'End of Latency (H)'),
            (tau*Feq, 'End of Latency (Q)'),

            (delta*Fih1,'Early Stage Leaves Host'),
            (find_host_rate*Fiq1,'Early Stage, Finds Host'),

            (epsilon*Fih1, 'Grad. to Late Stage (H)'),
            (epsilon*Fiq1, 'Grad. to Late Stage (Q)'),

            (delta*Fih2, 'Late Stage Leaves Host'),
            (find_host_rate*Fiq2, 'Late Stage, Finds Host')
        ]


        if birth_phase_started: # births only happen during the birth phase
            if females_before_birth_phase == 0 or (new_pups_born/females_before_birth_phase < max_new_pups_per_female):
                event_rates.append((r_tilde*max(0, 1-(N/K))*(S+V), 'Host Birth')) # max to prevent it from going below negative

            
        event_rates = np.array(event_rates, dtype=np.dtype([('rate',np.float64),('event_name','U30')]))

        a0 = np.sum(event_rates['rate'])

        if a0 == 0:
            print("ENDING SIMULATION RUN: Rates of all events have reached zero.")
            break

        event_probabilities = event_rates['rate']/a0

        chosen_event = ""
        try:
            chosen_event = np.random.choice(event_rates['event_name'], 1, p=event_probabilities)[0]
        except:
            print("ERROR: negative/incorrect probabilties")
            print(event_rates)
            print("Vector: ", Fsq, " ", Fsh, " ", Feq, " ", Feh, " ", Fiq1, " ", Fih1, " ", Fiq2, " ", Fih2)
            print("Host: ", S, " ", V, " ", Ec, " ", Ef, " ", Ic, " ", If, " ", M)

            break
        
        # ==== UPDATE TIME BASED ON a0: ====
        
        dt = np.random.exponential(1 / a0)
        t_boundary = next_boundary(t, disease_introduced)
        t_next = min(t + dt, t_boundary)

        if record_interval is not None:
            # the state is constant on [t, t_next), so log every grid time in that window
            while record_k * record_interval < t_next and record_k * record_interval <= max_days:
                record(record_k * record_interval)
                record_k += 1

        if t + dt >= t_boundary:
            t = t_boundary
            continue
        t += dt
        
        # ==== UPDATE POPULATION BASED ON EVENT : ====

        if chosen_event in host_event_outcomes.keys():

            host_compartment_updates = host_event_outcomes[chosen_event] # S   V  Ec  Ef  Ic  If   M

            ss, vv, ec, ef, ic, i_f, m = host_compartment_updates
            S += ss
            V += vv
            Ec += ec
            Ef += ef
            Ic += ic
            If += i_f
            M += m

            if chosen_event == "Host Birth": 
                new_pups_born += 1
            
        elif chosen_event in vector_event_outcomes.keys():

            vector_compartment_updates = vector_event_outcomes[chosen_event] #F_SQ F_SH F_EQ F_EH F_IQ1 F_IH1 F_IQ2 F_IH2

            fsq, fsh, feq, feh, fiq1, fih1, fiq2, fih2 = vector_compartment_updates
            Fsq += fsq
            Fsh += fsh
            Feq += feq
            Feh += feh
            Fiq1 += fiq1
            Fih1 += fih1
            Fiq2 += fiq2
            Fih2 += fih2
        
        else:
            raise Exception(f"ERROR: Event name DNE in vector or host list: {chosen_event}.")

        if record_interval is None:
            record(t)

    if record_interval is not None:
        # run ended early: hold final state for the rest of grid
        while record_k * record_interval <= max_days:
            record(record_k * record_interval)
            record_k += 1
        
    # export data to csv:
    if output_filepath != None and output_filepath != '':
        with open(output_filepath, "w", encoding="utf-8") as f:
            for i in range(0,len(times)):
                t = times[i]
                S, V, Ec, Ef, Ic, If, M, N = host_compartments[i]
                Fsq, Fsh, Feq, Feh, Fiq1, Fih1, Fiq2, Fih2 = vector_compartments[i]
                f.write(f"{t},{S},{V},{Ec},{Ef},{Ic},{If},{M},{N},{Fsq},{Fsh},{Feq},{Feh},{Fiq1},{Fih1},{Fiq2},{Fih2}\n")


    return times, host_compartments, vector_compartments

# === PLOT ===

# # RUN SIMULATIONS:
# sim_length = 365*11
# iterations = 50
# Ns = []
# timess = []
# for i in range(0, iterations):
#     times, host_compartments, vector_compartments = run_simulation(sim_length)
#     host_compartments = np.array(host_compartments)
#     Ns.append(host_compartments[:, 7])
#     timess.append(times)
#     print(f" {i} / {iterations} complete")


# # CREATE AN AVERAGED LINE OF ALL THE SIMULATIONS:
# # based on: https://www.mathworks.com/matlabcentral/answers/1463604-plotting-an-average-of-multiple-time-series-of-different-length

# # create a normalized time x axis:
# resolution = 10 # for the averaged plot, how many data points should be captured per day
# common_time_length = resolution*sim_length
# common_time = np.linspace(0, sim_length, common_time_length)

# # map all the simulation data onto the normalized time and find the mean of these:
# interpolated_Ns_sum = np.zeros(common_time_length)
# for i in range(0, iterations):
#     result = np.interp(common_time, timess[i], Ns[i])
#     interpolated_Ns_sum += result

# mean_Ns = interpolated_Ns_sum / iterations


# # PLOT RESULTS:
# for i in range(0, len(Ns)):
#     plt.plot(timess[i], Ns[i]/200, color='red', alpha=0.2)
# plt.title(f'Mean Proportion of Original Host Population Alive (with {iterations} iterations of simulation)')
# plt.plot(common_time, mean_Ns/200, color='black', label='average')
# plt.legend()
# plt.xlabel('Time (days)')
# plt.ylabel('Proportion of original population alive')
# plt.show()



## Other potentially useful graphing code: 

# pr = Profile()
# pr.enable()

# times, host_compartments, vector_compartments = run_simulation(365*11)

# # pr.disable()
# # pr.print_stats(sort='time')

# host_compartments = np.array(host_compartments)

# # PLOT OF HOST POPULATION:
# plt.title('host population')
# plt.plot(times, host_compartments[:, 7])
# plt.xlabel('time (days)')
# plt.ylabel('# of prairie dogs alive')
# plt.show()


# # PLOT OF COMPARTMENTS: 
# plt.title('host population per compartment')
# plt.plot(times, host_compartments[:, 0], label='S')
# plt.plot(times, host_compartments[:, 4], label='Ic')
# plt.plot(times, host_compartments[:, 5], label='If')
# plt.plot(times, host_compartments[:, 6], label='M')
# # plt.plot(times, host_compartments[:, 1], label='V')
# plt.xlabel('time (days)')
# plt.ylabel('# of prairie dogs (per compartment)')
# plt.legend()
# plt.show()