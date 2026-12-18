# Measuring video throughput

Use the same authorized clips and record checksums, dimensions, frame rate, pixel format, CPU, GPU, OS, FFmpeg and VCA build flags. Record one warm-up and at least three measured runs per configuration.

1. Measure FFmpeg decoding to a null sink, then raw YUV output to a null sink.
2. Run VCA on identical predecoded Y4M input and record storage throughput.
3. Measure FFmpeg piped into VCA and then the full workflow including CSV aggregation.
4. Sweep 1, 2 and 4 simultaneous clips with fixed per-process thread counts. Record elapsed time, frames/s, peak memory, CPU utilization and failed clips.
5. Check frame counts and per-frame E, h and L against the reference before comparing speed. Document any rounding tolerance.

Test AMD decoding separately if supported by the installed FFmpeg build. Include GPU-to-host transfers when VCA consumes CPU frames. Reserve CUDA/NVENC validation for NVIDIA hardware and high-concurrency claims for a representative server.

No hardware results have been collected on this branch.
