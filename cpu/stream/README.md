# STREAM (memory-bandwidth ceiling)

`./run_stream.sh` downloads `stream.c` from the official site (not vendored: it has
its own license and run rules), builds it with `-O3 -fopenmp`, runs it at 1 thread and
at all threads, and appends Copy/Scale/Add/Triad GB/s to `results/stream.csv`.

- Use **Triad** as the memory roof in `analysis/plot_roofline.py`.
- 1-thread Triad = the roof for single-thread GEMV runs; all-thread Triad = the roof for multi-thread runs.
- Close other apps, plug the laptop in, and record the run in `docs/experiments/`.
