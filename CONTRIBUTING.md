# Contributing (Team Bit Budget)

1. **One branch per task.** Name it `<owner>/<short-task>`, e.g. `partner/plot-template`, `david/fp16-gemv`.
2. **Small commits, clear messages.** "Add FP16 GEMV variant" beats "stuff". Commit at least every work session — if it isn't in the repo, it doesn't exist yet.
3. **Open a pull request into `main`. David reviews and merges.** No direct pushes to `main` except trivial doc fixes by David.
4. **Results rules:** raw CSVs go in `results/raw/` and are committed. Plots are only ever produced by scripts in `analysis/` — never edit a chart by hand.
5. **Log every experiment** in `docs/experiments/` using `docs/experiment_log_template.md` (date, commit hash, machine, command, output file).
6. **AI tools are fine**, but you must be able to explain every line you submit.
7. Before opening a PR: code builds (`cmake --build`), scripts run with one command, and the PR description says how you tested it.
