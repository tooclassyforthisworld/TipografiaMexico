#!/usr/bin/env bash
# Rebuild everything from the UFO sources. Run from the repository root.
set -euo pipefail
python3 scripts/make_designspace.py sources
(cd sources && gftools builder config.yaml)
python3 scripts/postprocess_vf.py "fonts/variable/Mexico[wdth,wght].ttf" sources/Mexico.designspace
