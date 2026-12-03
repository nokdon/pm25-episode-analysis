"""Build the four-slide, 16:9 presentation from the verified output tables."""

from pathlib import Path

import matplotlib

matplotlib.use("Agg")

from matplotlib import rc_context
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.figure import Figure
from matplotlib.patches import Rectangle
import pandas as pd


ROOT = Path(__file__).resolve().parents[1]
TABLES = ROOT / "data" / "processed"
METRICS = ROOT / "outputs" / "metrics"
DESTINATION = ROOT / "submission" / "presentation.pdf"
CITIES = ("Sarajevo", "Skopje", "Ljubljana")
PERIODS = ("2020-2022", "2023-2025")

PAPER = "#F8F7F2"
INK = "#16323C"
MUTED = "#425C63"
GRID = "#D5DDD8"
TEAL = "#09685E"
RUST = "#A44932"
NAVY = "#15323D"
NAVY_LIGHT = "#214653"
WHITE = "#FFFFFF"
PALE = "#D1E6E0"


def slide(background=PAPER):
    fig = Figure(figsize=(13.333333, 7.5), facecolor=background)
    board = fig.add_axes((0, 0, 1, 1), frameon=False, xlim=(0, 1), ylim=(0, 1))
    board.set_axis_off()
    return fig, board


def label(board, x, y, value, *, size=15, color=INK, bold=False, serif=False, align="left"):
    board.text(
        x, y, value, ha=align, va="center", fontsize=size, color=color,
        fontfamily="DejaVu Serif" if serif else "DejaVu Sans",
        fontweight="bold" if bold else "normal", linespacing=1.38,
    )


def rectangle(board, x, y, width, height, color):
    board.add_patch(Rectangle((x, y), width, height, facecolor=color, edgecolor="none"))


def rule(board, x0, x1, y, color=GRID):
    board.hlines(y, x0, x1, linewidth=1, color=color)


def heading(board, title, detail):
    label(board, 0.055, 0.907, title, size=32, bold=True, serif=True)
    label(board, 0.057, 0.823, detail, size=15, color=MUTED)
    rule(board, 0.057, 0.946, 0.776)


def footer(board, value):
    rule(board, 0.057, 0.946, 0.084)
    label(board, 0.057, 0.049, value, size=10, color=MUTED)


def introduction(quality):
    fig, board = slide(NAVY)
    label(board, 0.061, 0.888, "2020–2025  /  Daily urban air quality", size=15, color=PALE, bold=True)
    label(board, 0.057, 0.67, "PM₂.₅ exceedances\nin three cities", size=46, color=WHITE, serif=True, bold=True)
    label(board, 0.061, 0.426, "Sarajevo, Skopje and Ljubljana", size=20, color=PALE)
    label(board, 0.061, 0.365, "Comparing 2020–2022 with 2023–2025", size=17, color=PALE)
    rectangle(board, 0.696, 0.36, 0.246, 0.452, NAVY_LIGHT)
    label(board, 0.720, 0.711, f"{quality:,}", size=39, color=WHITE, bold=True)
    label(board, 0.721, 0.630, "complete matched city-days", size=13, color=PALE)
    rule(board, 0.721, 0.918, 0.568, "#52737B")
    label(board, 0.721, 0.515, "CAMS PM₂.₅ + ERA5 weather", size=12, color=WHITE)
    label(board, 0.721, 0.428, "UTC daily mean >25 µg/m³", size=12, color=WHITE)
    label(board, 0.061, 0.240, "How did frequency, intensity and persistence change?", size=21, color=WHITE)
    rule(board, 0.06, 0.942, 0.119, "#52737B")
    label(board, 0.061, 0.072, "CAMS uses validated data through 2024 and interim data in 2025.", size=12, color=PALE)
    return fig


def periods_slide(period, episodes, sensitivity):
    fig, board = slide()
    heading(board, "Exceedance days fell in two cities", "UTC daily mean >25 µg/m³ · 2020–2022 and 2023–2025")
    label(board, 0.057, 0.723, "Mean exceedance days per year", size=17, bold=True)
    label(board, 0.620, 0.723, "Next-day persistence", size=15, bold=True)
    label(board, 0.828, 0.723, "Median duration", size=14, bold=True)
    board.scatter([0.205], [0.663], s=54, facecolors=PAPER, edgecolors=RUST, linewidths=1.6)
    label(board, 0.221, 0.663, "2020–2022", size=11, color=RUST, bold=True)
    board.scatter([0.360], [0.663], s=39, color=TEAL)
    label(board, 0.374, 0.663, "2023–2025", size=11, color=TEAL, bold=True)
    board.vlines(0.596, 0.348, 0.739, linewidth=1, color=GRID)
    start, stop = 0.21, 0.547
    ticks = (50, 70, 90, 110)
    positions = {tick: start + (tick - 50) * (stop - start) / 60 for tick in ticks}
    for tick, x in positions.items():
        board.vlines(x, 0.355, 0.624, linewidth=0.8, color=GRID)
        label(board, x, 0.327, str(tick), size=11, color=MUTED, align="center")

    for city, y in zip(CITIES, (0.591, 0.492, 0.393), strict=True):
        earlier, later = (period.at[(city, window), "mean_annual_exceedance_days"] for window in PERIODS)
        p_old, p_new = (episodes.at[(city, window), "persistence_probability"] for window in PERIODS)
        d_old, d_new = (episodes.at[(city, window), "median_duration_days"] for window in PERIODS)
        x_old = start + (earlier - 50) * (stop - start) / 60
        x_new = start + (later - 50) * (stop - start) / 60
        label(board, 0.057, y, city, size=15, bold=True)
        board.plot([x_new, x_old], [y, y], color="#A9B6AE", linewidth=2.2)
        board.scatter([x_old], [y], s=97, facecolors=PAPER, edgecolors=RUST, linewidths=1.75, zorder=3)
        board.scatter([x_new], [y], s=36 if earlier == later else 62, color=TEAL, zorder=4)
        if earlier == later:
            label(board, x_old + 0.019, y, f"{earlier:.1f} in both", size=13)
        else:
            label(board, x_new - 0.012, y, f"{later:.1f}", size=13, color=TEAL, align="right", bold=True)
            label(board, x_old + 0.012, y, f"{earlier:.1f}", size=13, color=RUST, bold=True)
        label(board, 0.627, y, f"{p_old:.1%} → {p_new:.1%}", size=15, bold=True)
        label(board, 0.843, y, f"{d_old:g} → {d_new:g} days", size=13, bold=True)

    rates = sensitivity.set_index(["city", "period"]).loc["Ljubljana", "mean_annual_exceedance_rate"]
    rectangle(board, 0.056, 0.118, 0.892, 0.157, "#E6F0EB")
    label(board, 0.075, 0.223, "Exceedance-day mean concentrations rose in all three cities.", size=15, bold=True)
    label(
        board, 0.075, 0.167,
        f"With validated data only, Ljubljana’s rate rose from {rates.iloc[0]:.1%} to {rates.iloc[1]:.1%} (2020–2022 vs 2023–2024).",
        size=13,
    )
    footer(board, "Persistence is the share of exceedance days with an observed next day that also exceeded the cutoff. 2025 uses interim CAMS.")
    return fig


def weather_slide(weather):
    fig, board = slide()
    heading(board, "Cold, calm winter days had higher rates", "December–February in 2020–2023 · share of days with mean PM₂.₅ above 25 µg/m³")
    x0, width = 0.215, 0.397
    for offset, color, name in [(0.214, RUST, "Cold and calm"), (0.408, TEAL, "Neither")]:
        rectangle(board, offset, 0.711, 0.013, 0.014, color)
        label(board, offset + 0.021, 0.717, name, size=13, bold=True)
    for rate in (0, 0.25, 0.5, 0.75, 1):
        x = x0 + rate * width
        board.vlines(x, 0.236, 0.666, linewidth=0.9, color=GRID)
        label(board, x, 0.208, f"{rate:.0%}", size=11, color=MUTED, align="center")
    for city, y in zip(CITIES, (0.608, 0.466, 0.324), strict=True):
        label(board, 0.057, y, city, size=16, bold=True)
        for cold, color, offset in [(True, RUST, 0.031), (False, TEAL, -0.024)]:
            record = weather.loc[(city, cold, cold)]
            rate, count = record["exceedance_rate"], int(record["days"])
            rectangle(board, x0, y + offset - 0.014, rate * width, 0.029, color)
            label(board, 0.629, y + offset, f"{rate:.1%}  (n={count})", size=14, color=color, bold=True)

    rectangle(board, 0.800, 0.251, 0.146, 0.405, "#E6F0EB")
    label(board, 0.817, 0.602, "Definitions", size=15, bold=True)
    label(board, 0.816, 0.485, "Cold and calm use\neach city’s 25th\npercentiles of\ntemperature and\nwind speed.", size=12)
    label(board, 0.816, 0.324, "Cutoffs fixed using\n2020–2023 data.", size=12, color=MUTED)
    label(board, 0.057, 0.142, "Seasonality can confound associations between weather and PM₂.₅.", size=16, bold=True)
    footer(board, "The figure pools training winters. Sparse groups in other seasons give less precise rates.")
    return fig


def performance_slide(metrics, bootstrap):
    fig, board = slide()
    heading(board, "Weather improved held-out classification", "Same-day ERA5 temperature, wind and precipitation added to a city-and-month baseline.")
    panels = (
        (0.056, "Average precision", "Higher is better", "average_precision", "Gain"),
        (0.509, "Brier score", "Lower is better", "brier_score", "Reduction"),
    )
    for left, title, direction, metric, improvement in panels:
        rectangle(board, left, 0.253, 0.437, 0.491, WHITE)
        label(board, left + 0.022, 0.682, title, size=21, bold=True, serif=True)
        label(board, left + 0.022, 0.633, direction, size=12, color=MUTED)
        label(board, left + 0.409, 0.631, "Baseline → weather", size=11, color=MUTED, align="right")
        rule(board, left + 0.022, left + 0.411, 0.600)
        for year, note, y in [(2024, "validated", 0.535), (2025, "interim", 0.375)]:
            base = metrics.at[(year, "baseline"), metric]
            extended = metrics.at[(year, "extended"), metric]
            estimate = bootstrap.loc[(year, metric)]
            delta, lower, upper = estimate[["improvement", "ci_95_lower", "ci_95_upper"]]
            label(board, left + 0.022, y, f"{year} {note}", size=14, bold=True)
            label(board, left + 0.411, y, f"{base:.4f} → {extended:.4f}", size=20, align="right", bold=True)
            label(
                board, left + 0.411, y - 0.059,
                f"{improvement} {delta:.4f}  [{lower:.4f}, {upper:.4f}]",
                size=13, color=TEAL, align="right", bold=True,
            )
            rule(board, left + 0.022, left + 0.411, y - 0.092)

    label(board, 0.057, 0.207, "Both metrics improved in each city in both holdouts.", size=16, bold=True)
    label(board, 0.057, 0.145, "95% intervals quantify holdout sampling uncertainty conditional on the fitted models.", size=14)
    footer(board, "Retrospective classification · 2020–2023 training · paired 14-day circular blocks for each holdout")
    return fig


def main():
    periods = pd.read_csv(TABLES / "period_summary.csv").set_index(["city", "period"])
    episodes = pd.read_csv(TABLES / "episode_summary.csv").set_index(["city", "period"])
    robust = pd.read_csv(TABLES / "robustness_summary.csv")
    validated = robust.loc[robust["window"].eq("validated_only") & robust["threshold_ug_m3"].eq(25)]
    weather = pd.read_csv(TABLES / "weather_rates.csv")
    training_winter = weather.loc[weather["window"].eq("training") & weather["season"].eq("DJF")]
    training_winter = training_winter.set_index(["city", "cold", "calm"])
    metrics = pd.read_csv(METRICS / "model_evaluation.csv").set_index(["test_year", "model"])
    bootstrap = pd.read_csv(METRICS / "model_bootstrap.csv")
    intervals = bootstrap.loc[bootstrap["block_days"].eq(14)].set_index(["test_year", "metric"])

    quality = int(periods["valid_days"].sum())
    with rc_context({"pdf.fonttype": 42}), PdfPages(
        DESTINATION,
        metadata={"Title": "PM2.5 exceedances in three cities", "CreationDate": None, "ModDate": None},
    ) as deck:
        deck.savefig(introduction(quality))
        deck.savefig(periods_slide(periods, episodes, validated))
        deck.savefig(weather_slide(training_winter))
        deck.savefig(performance_slide(metrics, intervals))


if __name__ == "__main__":
    main()
