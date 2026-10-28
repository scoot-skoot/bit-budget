# Experiment log — <short title>

# Experiment log — STREAM bandwidth baseline (WSL2)

| Field | Value |
|---|---|
| Date / time (CT) | 2026-10-08, 3:06 PM CT |
| Who ran it | David Ajao |
| Git commit | <output of git rev-parse --short HEAD> |
| Machine | LAPTOP-N86H2CHB, Intel Core i5-10300H @ 2.50 GHz, WSL2 |
| Power / governor / turbo | unknown / not exposed in WSL2 / not exposed in WSL2 |
| Build config | gcc -O3 -march=native -fopenmp -DSTREAM_ARRAY_SIZE=40000000 -DNTIMES=20 |
| Command(s) | cpu/stream/run_stream.sh (OMP_NUM_THREADS=1 and 8) |
| Output file(s) | results/raw/stream.csv |

## Question / hypothesis
I want to measure the peak DRAM bandwidth (STREAM Triad) so we can have a bandwidth ceiling that we can use as the Roofline y-intercept (baseline)

I expect 1-thread and 8-thread Triad to have similar bandwidth

## Settings
march=native -fopenmp -DSTREAM_ARRAY_SIZE=40000000 -DNTIMES=20
Ran with 1 Thread and 8 Threads

## Results
timestamp,host,cpu_model,threads,array_elems,copy_gbps,scale_gbps,add_gbps,triad_gbps
2026-10-08T15:04:31-05:00,LAPTOP-N86H2CHB,Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz,1,40000000,28.663,16.147,18.527,18.391
2026-10-08T15:04:35-05:00,LAPTOP-N86H2CHB,Intel(R) Core(TM) i5-10300H CPU @ 2.50GHz,8,40000000,25.656,17.000,17.026,16.157

*Triad*
18.4 GB/s @ 1 thread
16.2 GB/s @ 8 threads

## Observations / surprises
The triad test displays a lower memory bandwidth when more threads are involved, which is suprising as one would expect the numerous threads to make far more memory requests keeping the pipeline more full.
This may indicate that the default configuration of the STREAM test is not optimal.
It is possible the OpenMP threads keep bouncing which could create cache thrashing and be the cause of the lower the bandwidth

## Problems & fixes
It might make sense to force the threads to stick to specific hardware cores by setting the OpenMP affinity environment variables
export OMP_PLACES=cores
export OMP_PROC_BIND=spread

## Next step
It might make sense to rerun the thread and get the baseline running, so our future kernel tests are not influenced by these issues

We just need to set the cores and spread, and rerun the tests for 1 and 8 thread.
We will use whatever Triad is higher as our Roofline bandwidth.

I will also start working on the `perf` smoketests.
