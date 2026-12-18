# Internship script guide

These are independent experiments. File names and version numbers do not establish which revision ran on the server.

## Acquisition and preparation

| Files | Purpose and caveats |
| --- | --- |
| [json_entries.py](json_entries.py) | Counts distinct IDs in downloaded_videos.json, including entries marked invalid. This count can differ from the number of usable files on disk. |
| [pexels_fullScript.py](pexels_fullScript.py) | Searches and downloads videos, then probes frame rate and pixel format. Reads a missing `search_queries.json` object with `queries` and `users` arrays. The bundled `input_queries.json` has a different schema. Writes the metadata log only at the end. |
| [pexel_sceneAndClip.py](pexel_sceneAndClip.py) | Processes incoming videos and can delete originals. Review SMTP settings and deletion conditions first. |
| [data_fix.py](data_fix.py) | Moves MP4 clips into a flat directory and recursively deletes the old folders, including any remaining files. |
| [video_preprocessing.py](video_preprocessing.py) | Exports high- and low-resolution PNG sequences. All examples go to the training split. Check FFmpeg exit codes before trusting completion messages. |
| [urlScript.py](urlScript.py), [test.py](test.py), [root scripts](../), [earlier experiments](uselessAndOrOld/) | Alternative search, download and clipping experiments. The file named test.py is a media search script. The two copies of downloadScript.py in the root and legacy folder are byte-identical in this snapshot. |

## Scene detection and clipping

- [scene_detection_comparison.py](scene_detection_comparison.py) compares OpenCV, FFmpeg and PySceneDetect. [scene_detection_with_clipping.py](scene_detection_with_clipping.py) compares detections and exports segments.
- [clippingScript.py](clippingScript.py), [video_splitter.py](video_splitter.py) and [video_splitterV2.py](video_splitterV2.py) explore different clipping strategies. V2 encodes a proxy before analyzing frame differences.

## Reconstructing the complexity comparison

1. Review the paths in [datasetAnalysisPexels.py](datasetAnalysisPexels.py) and [datasetAnalysisInter4K.py](datasetAnalysisInter4K.py). Each expects a matching external `scene_cut_results.csv` with `video` and `scene_cut` columns. A value of zero selects candidates. Keep the two input tables separate.
2. Check ID matching and sample selection. Both scripts match filename prefixes and take up to 10,000 matches in filesystem traversal order. Verify resolution, frame rate and duration from the media before comparing distributions.
3. The scripts write `video_averages_Pexels_parallel.csv` and `video_averages_inter4k_parallel.csv` with semicolon separators and decimal commas. [complexityChart.ipynb](complexityChart.ipynb) reads differently named tables. Verify their provenance before substituting new exports. The exact original plot cannot be regenerated from this snapshot alone.

## Encoding and quality experiments

- [encodingVideos.py](encodingVideos.py) selects four examples for NVENC. [qcAssesment.py](qcAssesment.py) explores software codecs at multiple bitrates.
- [trimEncodeAndQC.py](trimEncodeAndQC.py) reverses the [FFmpeg libvmaf input order](https://ffmpeg.org/ffmpeg-filters.html#libvmaf). Recompute affected scores with the encoded video first and the reference second. In [vmafQC.py](vmafQC.py), execution of the VMAF command is commented out and existing JSON results are read.
- [getBitrate.py](getBitrate.py), [bitrate_histogram.ipynb](bitrate_histogram.ipynb), [vmafGraph.ipynb](vmafGraph.ipynb) and [vmafGraphs.ipynb](vmafGraphs.ipynb) cover bitrate and quality analysis.

## Environment

The scripts assume Linux paths and various FFmpeg builds. Check for FFprobe, VCA, libvmaf or the standalone VMAF CLI as needed. CUDA filters and NVENC require compatible hardware and drivers. Python imports across the experiments include requests, yt-dlp, OpenCV, NumPy, pandas, matplotlib, PySceneDetect, ffmpeg-python and tqdm. Original package versions were not recorded here.
