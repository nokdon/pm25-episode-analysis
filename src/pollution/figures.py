"""Reproducible plots for the descriptive and weather analyses."""

import matplotlib

matplotlib.use("Agg")

import matplotlib.pyplot as plt
import numpy as np
from matplotlib.ticker import PercentFormatter


CITY_COLORS = ("#21677f", "#9d3e31", "#3b7451")
PERIOD_COLORS = ("#256784", "#9e4031")


def _save(figure, directory, name):
    directory.mkdir(parents=True, exist_ok=True)
    figure.savefig(directory / f"{name}.png", dpi=180, bbox_inches="tight", facecolor="white")
    plt.close(figure)


def _interim_note(figure):
    figure.supxlabel("2025 uses interim CAMS reanalysis.", x=0.01, ha="left", fontsize=9, color="#475569")


def _bars(directory, config, period, metric, ylabel, name):
    cities = list(config["cities"])
    positions = np.arange(len(cities))
    figure, axis = plt.subplots(figsize=(7.1, 4), layout="constrained")
    for offset, (label, color) in enumerate(zip(config["periods"], PERIOD_COLORS)):
        values = period.loc[period["period"].eq(label)].set_index("city")[metric].reindex(cities)
        axis.bar(positions + (offset - 0.5) * 0.34, values, width=0.32, label=label, color=color)
        for x, value in zip(positions + (offset - 0.5) * 0.34, values):
            if np.isnan(value):
                axis.annotate("n/a", (x, 0), xytext=(0, 3), textcoords="offset points", ha="center", color=color)
    axis.set_xticks(positions, cities)
    axis.set_ylabel(ylabel)
    axis.legend(frameon=False)
    _interim_note(figure)
    _save(figure, directory, name)


def core_figures(directory, config, annual, period, monthly):
    figure, axis = plt.subplots(figsize=(7.5, 4), layout="constrained")
    interim_year = config["cams"]["validated_through"] + 1
    axis.axvspan(interim_year - 0.35, annual["year"].max() + 0.35, color="#efebe4")
    for city, color in zip(config["cities"], CITY_COLORS):
        data = annual.loc[annual["city"].eq(city)].sort_values("year")
        observed_counts = data["exceedance_days"].where(data["valid_days"].gt(0))
        axis.plot(data["year"], observed_counts, marker="o", color=color, label=city)
    axis.set(xticks=sorted(annual["year"].unique()), ylabel="Days above 25 µg/m³")
    axis.set_ylim(bottom=0)
    axis.legend(frameon=False)
    _interim_note(figure)
    _save(figure, directory, "annual_exceedance_days")

    _bars(directory, config, period, "mean_annual_exceedance_days",
          "Mean annual days above 25 µg/m³", "period_exceedance_days")
    _bars(directory, config, period, "mean_annual_exceedance_pm25_ug_m3",
          "Mean of annual exceedance-day PM2.5 (µg/m³)", "period_exceedance_concentration")

    figure, axes = plt.subplots(2, 1, figsize=(8.5, 4.8), layout="constrained", sharex=True)
    image = None
    colors = matplotlib.colormaps["YlOrRd"].with_extremes(bad="#dce1e4")
    for axis, label in zip(axes, config["periods"]):
        panel = monthly.loc[monthly["period"].eq(label)].pivot(index="city", columns="month", values="exceedance_rate")
        panel = panel.reindex(index=list(config["cities"]), columns=range(1, 13))
        image = axis.imshow(panel, vmin=0, vmax=1, cmap=colors, aspect="auto")
        axis.set(yticks=range(len(panel)), yticklabels=panel.index)
        axis.set_title(label, loc="left")
        for (row, column), rate in np.ndenumerate(panel.to_numpy()):
            if np.isfinite(rate):
                axis.text(column, row, f"{rate:.0%}", ha="center", va="center",
                          fontsize=8, color="white" if rate >= 0.65 else "#17232a")
    axes[-1].set_xticks(range(12), ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"])
    figure.colorbar(image, ax=axes, format=PercentFormatter(xmax=1), label="Valid days above 25 µg/m³")
    figure.supxlabel("Grey indicates unavailable rates. 2025 uses interim CAMS reanalysis.", x=0.01, ha="left", fontsize=9)
    _save(figure, directory, "monthly_exceedance_heatmap")


def extra_figures(directory, config, episodes, rates):
    cities = list(config["cities"])
    figure, axes = plt.subplots(1, len(config["periods"]), figsize=(8.4, 3.8), sharex=True, sharey=True, layout="constrained")
    for label, axis in zip(config["periods"], axes):
        axis.plot([0, 1], [0, 1], color="#89939b", linestyle=":", linewidth=1)
        for city, color in zip(cities, CITY_COLORS):
            row = episodes.loc[episodes["city"].eq(city) & episodes["period"].eq(label)]
            axis.scatter(row["marginal_exceedance_rate"], row["persistence_probability"], color=color, label=city)
        axis.set(title=label, xlim=(-0.03, 1.03), ylim=(-0.03, 1.03))
        axis.xaxis.set_major_formatter(PercentFormatter(xmax=1))
        axis.yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[0].set_ylabel("Next-day exceedance after an exceedance")
    axes[-1].legend(frameon=False, loc="lower right")
    figure.supxlabel("Marginal daily exceedance rate · 2025 uses interim CAMS reanalysis")
    _save(figure, directory, "episode_persistence")

    training = rates.loc[rates["window"].eq("training")]
    seasons = ["DJF", "MAM", "JJA", "SON"]
    figure, axes = plt.subplots(1, len(cities), figsize=(10, 3.8), sharey=True, layout="constrained")
    for city, axis in zip(cities, axes):
        for mask, label, color, offset in [
            (training["cold"] & training["calm"], "Cold and calm", PERIOD_COLORS[1], -0.10),
            (~training["cold"] & ~training["calm"], "Neither", PERIOD_COLORS[0], 0.10),
        ]:
            data = training.loc[mask & training["city"].eq(city)].set_index("season").reindex(seasons)
            axis.scatter(np.arange(4) + offset, data["exceedance_rate"], label=label, color=color, s=24)
        axis.set(title=city, ylim=(-0.03, 1.03))
        axis.set_xticks(range(4), seasons)
    axes[0].set_ylabel("Exceedance rate among matched days")
    axes[0].yaxis.set_major_formatter(PercentFormatter(xmax=1))
    axes[-1].legend(frameon=False)
    figure.supxlabel("2020–2023 · Group sizes and 2024–2025 comparisons are in weather_rates.csv")
    _save(figure, directory, "cold_calm_by_season")
