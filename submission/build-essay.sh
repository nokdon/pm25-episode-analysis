#!/bin/sh
# Requires XeLaTeX with Latin Modern Roman and Sans, fontspec, geometry,
# amsmath, booktabs, graphicx, xcolor, fancyhdr, caption and hyperref.
set -eu
cd -- "$(dirname -- "$0")"
build_dir=$(mktemp -d)
trap 'rm -rf -- "$build_dir"' EXIT
trap 'exit 1' HUP INT TERM
export SOURCE_DATE_EPOCH="${SOURCE_DATE_EPOCH:-1796256000}"
pdf_id=$(sha256sum essay.tex ../outputs/figures/monthly_exceedance_heatmap.png ../outputs/figures/model_evaluation.pdf | sha256sum | cut -c1-32)
for pass in 1 2; do
    xelatex -interaction=nonstopmode -halt-on-error -output-directory="$build_dir" -jobname=essay \
        "\\def\\essaypdfid{$pdf_id}\\input{essay.tex}"
done
cp -- "$build_dir/essay.pdf" essay.pdf
