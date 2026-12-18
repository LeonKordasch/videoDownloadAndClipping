# Pipeline boundaries

The new package lives in src/video_pipeline. Each module has one initial responsibility.

- acquisition.py reads local frame tables and checks the header.
- quality.py converts measurements to finite numbers.
- analysis.py computes means in one pass per file.
- processing.py checks unique video IDs and writes the comparison table.

The archive preserves the original directory layout. Its scripts can have side effects on import. Keep them out of test discovery and production imports.

The branch starts from raw-code-of-everything-I-made at f6a0d41bfdad0f0af8a26fb5694f7f7aaab18a24, verified against the original ZIP. The archive includes two additional or expanded README files.

Future video ingestion should persist completion per source ID after validation so a shutdown can be recovered without starting over. Keep hardware selection separate from measurement logic and compare outputs against a CPU reference.
