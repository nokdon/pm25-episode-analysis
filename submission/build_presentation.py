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
AUTHOR = "nokdon"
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
    label(board, 0.061, 0.886, "TOOLS OF DATA SCIENCE   /   2020–2025", size=15, color=PALE, bold=True)
    label(board, 0.057, 0.676, "Cold, Calm\nand Polluted", size=56, color=WHITE, serif=True, bold=True)
    label(board, 0.061, 0.435, "PM₂.₅ in Sarajevo, Skopje and Ljubljana", size=20, color=PALE)
    label(board, 0.061, 0.362, AUTHOR, size=17, color=WHITE, bold=True)
    rectangle(board, 0.688, 0.352, 0.255, 0.455, NAVY_LIGHT)
    label(board, 0.714, 0.679, f"{quality:,}", size=54, color=WHITE, bold=True)
    label(board, 0.715, 0.531, "complete matched\ncity-days", size=19, color=PALE)
    rule(board, 0.715, 0.916, 0.439, "#52737B")
    label(board, 0.715, 0.395, "CAMS PM₂.₅ + ERA5", size=13, color=WHITE)
    rule(board, 0.06, 0.943, 0.294, "#52737B")
    label(board, 0.061, 0.208, "How did exceedances change in frequency, intensity and persistence?",
          size=21, color=WHITE)
    label(board, 0.061, 0.100, "2020–2022 and 2023–2025  ·  Exceedance means a UTC daily mean >25 µg/m³",
          size=14, color=PALE)
    return fig


def periods_slide(period, episodes, sensitivity):
    fig, board = slide()
    heading(board, "Fewer days, higher concentrations", "Annual exceedance days fell in two cities. Intensity and persistence rose in all three.")
    for x, window, color, face in ((0.598, "2020–2022", RUST, PAPER), (0.775, "2023–2025", TEAL, TEAL)):
        board.scatter(x, 0.729, s=50, facecolor=face, edgecolor=color, linewidths=1.6)
        label(board, x + 0.015, 0.729, window, size=13, color=color, bold=True)
    rows = (0.532, 0.415, 0.298)
    for city, y in zip(CITIES, rows, strict=True):
        label(board, 0.057, y, city, size=15, bold=True)

    panels = (
        (0.180, 0.391, "Exceedance days / year", (50, 70, 90, 110), (47, 114),
         period, "mean_annual_exceedance_days", ".1f"),
        (0.449, 0.657, "Exceedance-day PM₂.₅", (30, 35, 40, 45), (29, 46),
         period, "mean_annual_exceedance_pm25_ug_m3", ".1f"),
        (0.720, 0.929, "Next-day persistence", (65, 75, 85), (64, 86),
         episodes, "persistence_probability", ".1%"),
    )
    for start, stop, title, ticks, (lo, hi), data, key, value_format in panels:
        def position(value):
            return start + (value - lo) * (stop - start) / (hi - lo)

        is_rate = value_format.endswith("%")
        label(board, start, 0.658, title, size=15, bold=True)
        for tick in ticks:
            x = position(tick)
            board.vlines(x, 0.252, 0.609, linewidth=0.85, color=GRID)
            tick_label = f"{tick}%" if is_rate else str(tick)
            label(board, x, 0.225, tick_label, size=12, color=MUTED, align="center")
        for city, y in zip(CITIES, rows, strict=True):
            old, new = (data.at[(city, window), key] for window in PERIODS)
            factor = 100 if is_rate else 1
            x_old, x_new = position(factor * old), position(factor * new)
            board.plot([x_old, x_new], [y, y], color="#A9B6AE", linewidth=2.2, zorder=2)
            board.scatter(x_old, y, s=91, facecolor=PAPER, edgecolor=RUST, linewidths=1.7, zorder=3)
            board.scatter(x_new, y, s=34 if old == new else 62, color=TEAL, zorder=4)
            if old == new:
                label(board, x_new + 0.015, y, f"{new:{value_format}} both", size=13, bold=True)
            else:
                label(board, x_old, y + 0.032, f"{old:{value_format}}", size=13, color=RUST, align="center")
                label(board, x_new, y - 0.033, f"{new:{value_format}}", size=13, color=TEAL, align="center", bold=True)

    rates = sensitivity.set_index(["city", "period"]).loc["Ljubljana", "mean_annual_exceedance_rate"]
    rectangle(board, 0.056, 0.099, 0.892, 0.092, "#E6F0EB")
    label(
        board, 0.073, 0.144,
        f"Ljubljana’s median episode stayed at 3 days. Excluding interim 2025, its exceedance rate rose {rates.iloc[0]:.1%} → {rates.iloc[1]:.1%}.",
        size=13, bold=True,
    )
    footer(board, "Intensity (µg/m³) averages annual exceedance-day means. Persistence is the chance of repeat exceedance on a valid next day.")
    return fig


def weather_slide(weather):
    fig, board = slide()
    heading(board, "Cold, calm winter days had higher rates",
            "December–February, 2020–2023  ·  Share of UTC days above 25 µg/m³")
    x0, width = 0.221, 0.523
    for offset, color, name in [(x0, RUST, "Cold and calm"), (0.447, TEAL, "Neither")]:
        rectangle(board, offset, 0.707, 0.015, 0.016, color)
        label(board, offset + 0.024, 0.715, name, size=15, bold=True)
    for rate in (0, 0.25, 0.5, 0.75, 1):
        x = x0 + rate * width
        board.vlines(x, 0.245, 0.657, linewidth=0.85, color=GRID, zorder=0)
        label(board, x, 0.212, f"{rate:.0%}", size=12, color=MUTED, align="center")
    for city, y in zip(CITIES, (0.595, 0.455, 0.315), strict=True):
        label(board, 0.057, y, city, size=17, bold=True)
        for cold, color, offset in [(True, RUST, 0.030), (False, TEAL, -0.030)]:
            record = weather.loc[(city, cold, cold)]
            rate, count = record["exceedance_rate"], int(record["days"])
            rectangle(board, x0, y + offset - 0.018, rate * width, 0.036, color)
            label(board, 0.763, y + offset, f"{rate:.1%}  (n={count})", size=16, color=color, bold=True)

    label(board, 0.057, 0.142, "Seasonality can confound this association. The comparison is observational.", size=17, bold=True)
    footer(board, "Cold and calm use city-specific lower quartiles of temperature and wind, fixed on 2020–2023 data.")
    return fig


def performance_slide(metrics, bootstrap):
    fig, board = slide()
    heading(board, "Weather improved both holdout scores",
            "Retrospective classification  ·  Same-day temperature, wind and precipitation added to city and month")
    panels = (
        (0.056, "Average precision", "Higher is better", "average_precision", "Gain"),
        (0.509, "Brier score", "Lower is better", "brier_score", "Reduction"),
    )
    for left, title, direction, metric, improvement in panels:
        rectangle(board, left, 0.258, 0.437, 0.486, WHITE)
        label(board, left + 0.022, 0.682, title, size=24, bold=True, serif=True)
        label(board, left + 0.022, 0.633, direction, size=12, color=MUTED)
        label(board, left + 0.409, 0.631, "Baseline → weather", size=12, color=MUTED, align="right")
        rule(board, left + 0.022, left + 0.411, 0.600)
        for year, note, y in [(2024, "validated", 0.535), (2025, "interim", 0.375)]:
            base = metrics.at[(year, "baseline"), metric]
            extended = metrics.at[(year, "extended"), metric]
            estimate = bootstrap.loc[(year, metric)]
            delta, lower, upper = estimate[["improvement", "ci_95_lower", "ci_95_upper"]]
            label(board, left + 0.022, y, f"{year} {note}", size=14, bold=True)
            label(board, left + 0.411, y, f"{base:.4f} → {extended:.4f}", size=21, align="right", bold=True)
            label(
                board, left + 0.411, y - 0.059,
                f"{improvement} {delta:.4f}  [{lower:.4f}, {upper:.4f}]",
                size=14, color=TEAL, align="right", bold=True,
            )
            rule(board, left + 0.022, left + 0.411, y - 0.092)

    rectangle(board, 0.056, 0.108, 0.890, 0.104, NAVY)
    label(
        board, 0.075, 0.159,
        "Fewer exceedance days can coexist with higher intensity and persistence.",
        size=17, color=WHITE, bold=True,
    )
    footer(board, "Paired circular bootstrap, 14-day blocks. 95% intervals quantify holdout sampling uncertainty conditional on the fitted models.")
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
        metadata={"Title": "Cold, Calm and Polluted", "Author": AUTHOR, "CreationDate": None, "ModDate": None},
    ) as deck:
        deck.savefig(introduction(quality))
        deck.savefig(periods_slide(periods, episodes, validated))
        deck.savefig(weather_slide(training_winter))
        deck.savefig(performance_slide(metrics, intervals))


if __name__ == "__main__":
    main()
