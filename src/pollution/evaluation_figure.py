"""Publication figure for the two paired model evaluations."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.lines import Line2D
from matplotlib.ticker import FormatStrFormatter, MultipleLocator


BASELINE = "#526579"
WEATHER = "#00796E"
INK = "#263747"


def model_evaluation_figure(directory, scores):
    """Show absolute held-out scores for the same dates under both models."""
    years = sorted(scores["test_year"].unique())
    status = scores.groupby("test_year")["reanalysis_type"].first()
    labels = [f"{year}  {status.loc[year].split('_')[0]}" for year in years]
    y = np.arange(len(years))
    figure, axes = plt.subplots(1, 2, figsize=(7.5, 2.85), sharey=True)
    figure.subplots_adjust(left=0.16, right=0.97, bottom=0.21, top=0.73, wspace=0.25)
    figure.suptitle("Held-out PM2.5 classification", x=0.16, y=0.97,
                    ha="left", fontsize=13, fontweight="bold", color=INK)

    brier_limit, brier_step = (1.0, 0.25) if scores["brier_score"].max() > 0.14 else (0.16, 0.04)
    panels = [
        ("average_precision", "Average precision", "Higher is better", 1.0, 0.25, "%.2f"),
        ("brier_score", "Brier score", "Lower is better", brier_limit, brier_step, "%.2f"),
    ]
    for axis, (metric, title, direction, xmax, step, tick_format) in zip(axes, panels):
        values = scores.pivot(index="test_year", columns="model", values=metric).reindex(years).astype(float)
        for row, (_, estimate) in enumerate(values.iterrows()):
            baseline, weather = estimate["baseline"], estimate["extended"]
            if not np.isfinite([baseline, weather]).all():
                axis.text(xmax / 2, row, "Unavailable", ha="center", va="center", color=BASELINE, fontsize=8)
                continue
            axis.plot([baseline, weather], [row, row], color="#AAB8C6", lw=1.6, zorder=2)
            axis.scatter(baseline, row, s=48, facecolor="white", edgecolor=BASELINE, linewidth=1.5, zorder=3)
            axis.scatter(weather, row, s=48, facecolor=WEATHER, edgecolor=WEATHER, zorder=3)
            for score, color in [(baseline, BASELINE), (weather, WEATHER)]:
                axis.annotate(f"{score:.3f}", (score, row), xytext=(0, 9), textcoords="offset points",
                              color=color, ha="center", fontsize=8.5)
        axis.set_title(title, loc="left", fontsize=10, color=INK, fontweight="bold", pad=5)
        axis.set(xlim=(0, xmax), ylim=(len(years) - 0.50, -0.51), xlabel=direction, yticks=y)
        axis.xaxis.set_major_locator(MultipleLocator(step))
        axis.xaxis.set_major_formatter(FormatStrFormatter(tick_format))
        axis.xaxis.grid(True, color="#E5EAF0", lw=0.7)
        axis.spines[["top", "right", "left"]].set_visible(False)
        axis.spines["bottom"].set_color("#C2CCD6")
        axis.tick_params(axis="both", colors=INK, length=0, labelsize=8.5)
        axis.xaxis.label.set_size(8)
        axis.xaxis.label.set_color(INK)
    axes[0].set_yticks(y, labels)
    axes[1].tick_params(labelleft=False)
    legend = [
        Line2D([], [], marker="o", linestyle="", markerfacecolor="white", markeredgecolor=BASELINE,
               markeredgewidth=1.4, label="Baseline"),
        Line2D([], [], marker="o", linestyle="", color=WEATHER, label="Weather model"),
    ]
    figure.legend(handles=legend, loc="upper left", bbox_to_anchor=(0.15, 0.89),
                  ncol=2, frameon=False, fontsize=8.5)

    directory.mkdir(parents=True, exist_ok=True)
    figure.savefig(directory / "model_evaluation.png", dpi=300, facecolor="white")
    with matplotlib.rc_context({"pdf.fonttype": 42}):
        figure.savefig(directory / "model_evaluation.pdf", facecolor="white",
                       metadata={"CreationDate": None, "ModDate": None})
    plt.close(figure)
