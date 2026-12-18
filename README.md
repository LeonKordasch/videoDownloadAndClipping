# Video dataset pipeline

[2025 internship archive](archive/internship-2025/README.md) · [Script guide](archive/internship-2025/fullInternship/README.md) · [Architecture](docs/architecture.md) · [Benchmark plan](benchmarks/README.md)

The original acquisition scripts contributed to [LMM-10K](https://cd-athena.github.io/LMM-10K/). This branch preserves those experiments and starts extracting independently testable steps. The first step computes per-video averages from existing VCA frame tables. Downloading, decoding and encoding remain in the archive.

## Run locally

Python 3.10+ and the standard library are sufficient. In PowerShell from the repository root run

```powershell
$env:PYTHONPATH = "src"
py -m video_pipeline experiments/example_frame_data.csv
py -m unittest discover -s tests -v
```

On Linux use `export PYTHONPATH=src` and replace `py` with `python3`. Alternatively install with `python -m pip install -e .` and use the `video-pipeline` command.

Pass one or more comma-separated UTF-8 CSV files containing E, h and L. The filename without extension and optional trailing `_frame_data` identifies the video. The synthetic example prints

```text
video;avg_E;avg_h;avg_L
example;12,500000;1,500000;101,000000
```

The output uses the internship notebook's separators. Invalid measurements, empty tables and duplicate IDs abort the batch before output. Keep local media in `data/` and generated tables in `results/`.
