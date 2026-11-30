import os
import sys
import numpy as np
import matplotlib.pyplot as plt
from multiprocessing import Pool

import main
import parameters as P

#settings 
QUICK = False  # True = fewer runs
N0 = 200
K = P.K
H = 1                                
DAYS = 365 * (H + 10)                

if QUICK:
    REPS, REPS_FIG6 = 3, 10
    FIG1A_GRID = np.linspace(200, 2000, 4)
else:
    REPS, REPS_FIG6 = 10, 50
    FIG1A_GRID = np.linspace(200, 2000, 10)

# host columns returned by run_simulation: S, V, Ec, Ef, Ic, If, M, N
S_COL, EF_COL, IF_COL, N_COL = 0, 3, 5, 7

# every run starts from these defaults
VARIED = ["lmbda", "VE", "d", "eta", "reactive_dusting", "disease_arrival_year",
          "beta_c", "beta_r", "beta_f1", "beta_f2"]
DEFAULTS = {name: getattr(P, name) for name in VARIED}
DEFAULTS["disease_arrival_year"] = H

os.makedirs("results", exist_ok=True)
os.makedirs("figures", exist_ok=True)


# Running
def simulate(job):
    overrides, days, seed = job
    for name, value in {**DEFAULTS, **overrides}.items():
        setattr(main, name, value)
    np.random.seed(seed)  #set seed
    _, host, _ = main.run_simulation(days, record_interval=1.0)
    return np.asarray(host, dtype=np.float32)         


def run_batch(name, configs, reps, days=DAYS):
    path = f"results/{name}{'_quick' if QUICK else ''}.npz"
    if os.path.exists(path):
        return np.load(path)["host"]
    jobs = [(cfg, days, 1000 * i + r) for i, cfg in enumerate(configs) for r in range(reps)]
    print(f"{name}: {len(jobs)} runs of {days} days")
    out = []
    with Pool() as pool:
        for k, res in enumerate(pool.imap(simulate, jobs)):
            out.append(res)
            print(f"  {k + 1}/{len(jobs)} done", end="\r")
    print()
    host = np.stack(out).reshape(len(configs), reps, days + 1, 8)
    np.savez_compressed(path, host=host)
    return host


# Helpers for plotting
def save(fig, name):
    fig.tight_layout()
    fig.savefig(f"figures/{name}{'_quick' if QUICK else ''}.png", dpi=150)
    print(f"saved figures/{name}.png")


def mean_and_runs(ax, x, runs, color, label, ls="-"):
    for run in runs:
        ax.plot(x, run, "-", color=color, alpha=0.35, lw=0.8)
    ax.plot(x, runs.mean(axis=0), "-", color=color, lw=2, label=label, zorder=3)


#Figures
def fig1():
    immunities = [("(b) 270-day immunity", 1 / 270),
                  ("(c) 540-day immunity", 1 / 540),
                  ("(d) lifelong immunity", 0.0)]
    ves = [0.9, 0.5, 0.1, 0.0]
    styles = ["-", "--", "-.", ":"]
    configs = [{"lmbda": lam, "VE": ve} for _, lam in immunities for ve in ves]
    host = run_batch("fig1", configs, REPS)
    N = host[..., N_COL].reshape(len(immunities), len(ves), REPS, -1) / N0
    t = np.arange(N.shape[-1])

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.5), sharey=True)
    for ax, (title, _), runs_by_ve in zip(axes, immunities, N):
        for j, (ve, ls, runs) in enumerate(zip(ves, styles, runs_by_ve)):
            mean_and_runs(ax, t, runs, f"C{j}", f"ν = {ve}", ls)
        ax.axhline(1, color="magenta", ls="-.", lw=1)
        ax.set(title=title, xlabel="Time (days)", ylim=(0, 1.25))
    axes[0].set_ylabel("Proportion of N0 alive")
    axes[0].legend()
    save(fig, "fig1bcd")


def fig1a():
    configs = [{"lmbda": 1 / L, "VE": 0.9} for L in FIG1A_GRID]
    host = run_batch("fig1a", configs, REPS)
    mins = host[..., N_COL].min(axis=-1) / K         

    fig, ax = plt.subplots(figsize=(6, 4.5))
    ax.fill_between(FIG1A_GRID, *np.percentile(mins, [10, 90], axis=1),
                    color="gray", alpha=0.3, label="10–90% of runs")