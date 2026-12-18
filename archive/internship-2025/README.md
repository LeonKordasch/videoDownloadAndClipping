# Video dataset acquisition and complexity analysis

During my 2025 internship at ATHENA, I designed a workflow to collect video candidates, split footage into short clips and compare their spatial and temporal complexity with [Inter4K](https://alexandrosstergiou.github.io/datasets/Inter4K/index.html). I used ChatGPT and Gemini to help implement the scripts.

The [LMM-10K project](https://cd-athena.github.io/LMM-10K/) credits this acquisition work in its acknowledgments. My collection run reached roughly 12,000 videos before a server shutdown for maintenance. That figure describes the run, while LMM-10K reports 10,000 selected sequences. The final selection and multimodal annotations are outside this archive.

## Explore the results

Open the saved plot in [complexityChart.ipynb](fullInternship/complexityChart.ipynb) without executing the notebook. Each point represents a video's mean VCA spatial energy (E) and temporal feature (h). The collected sample extends further along the spatial axis. The plot alone cannot establish a higher proportion of complex clips or better training performance.

For the analysis behind the plot, compare the [Pexels](fullInternship/datasetAnalysisPexels.py) and [Inter4K](fullInternship/datasetAnalysisInter4K.py) scripts. Both stream decoded frames from FFmpeg to [VCA](https://github.com/cd-athena/VCA) and aggregate per-frame measurements.

## Working with this archive

This snapshot preserves alternative implementations from different stages of the internship. The [script guide](fullInternship/README.md) maps the experiments, dependencies and missing inputs. The original media, server configuration and measurement tables are absent.

**Review paths and side effects before running or importing scripts.** Some start downloads or encoding at import time. Others delete source files or directories. Work on disposable copies and check permissions for your intended data use. See the [Pexels API terms](https://help.pexels.com/hc/en-us/articles/900005880463-What-are-the-Terms-and-Conditions/).
