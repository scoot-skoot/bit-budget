# Experiment log — <short title>

Copy this file to `docs/experiments/YYYY-MM-DD_<short-title>.md` for every run you might report.

| Field | Value |
|---|---|
| Date / time (CT) | |
| Who ran it | |
| Git commit | `git rev-parse --short HEAD` → (note `-dirty` if uncommitted changes) |
| Machine | hostname, CPU model (`lscpu`), RAM, OS/kernel |
| Power / governor / turbo | plugged in? governor? turbo on/off? |
| Build config | e.g. `cmake -DCMAKE_BUILD_TYPE=Release -DBB_NATIVE=ON` |
| Command(s) | exact command line(s) |
| Output file(s) | `results/raw/...csv` (+ `.machine.txt`) |

## Question / hypothesis
What is this run meant to show? What did you expect (write it BEFORE running)?

## Settings
Shapes (M×N), precision(s), threads, pinned core, warmup, reps, anything non-default.

## Results
Key numbers (copied from the CSV, with the file name). Plot path if generated (by script).

## Observations / surprises

## Problems & fixes

## Next step
