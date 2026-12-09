"""Exploratory Data Analysis (EDA) script for the AirQuant Ghaziabad dataset.

Reads the raw merged hourly dataset in read-only mode, computes summary
diagnostics, checks for missing/duplicate/unusual values, and saves EDA charts
to ``results/eda/``.
"""

from pathlib import Path
import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
import pandas as pd
import seaborn as sns


PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_PATH = PROJECT_ROOT / "dataset" / "airquant_ghaziabad_hourly_2024_2026_merged.csv"
EDA_DIR = PROJECT_ROOT / "results" / "eda"
POLLUTANTS = ["PM2.5", "PM10", "NO2", "SO2", "CO", "O3"]


def inspect_dataset(df: pd.DataFrame) -> tuple[pd.DataFrame, dict]:
    """Inspect structure, types, missingness, duplicates, dates, and anomalies."""
    print("=== 1. SHAPE ===")
    print(f"Rows: {df.shape[0]}, Columns: {df.shape[1]}")

    print("\n=== 2. FIRST 5 ROWS ===")
    print(df.head().to_string())

    print("\n=== 3. COLUMNS & RAW DTYPES ===")
    print(df.dtypes.to_string())

    df = df.copy()
    df["hour_ending"] = pd.to_datetime(df["hour_ending"], errors="coerce")

    print("\n=== 4. DTYPES AFTER DATETIME CONVERSION ===")
    print(df.dtypes.to_string())

    invalid_dates = int(df["hour_ending"].isna().sum())
    print(f"\nInvalid / unparseable hour_ending values: {invalid_dates}")

    print("\n=== 5. DATE RANGE & TIME CADENCE ===")
    min_date = df["hour_ending"].min()
    max_date = df["hour_ending"].max()
    print(f"Start date: {min_date}")
    print(f"End date:   {max_date}")
    expected_hours = int((max_date - min_date).total_seconds() // 3600) + 1
    dup_timestamps = int(df["hour_ending"].duplicated().sum())
    print(f"Expected continuous hours in range: {expected_hours}")
    print(f"Actual rows: {len(df)}")
    print(f"Duplicate hour_ending timestamps: {dup_timestamps}")
    print(f"Missing hour slots in timeline: {expected_hours - (df['hour_ending'].nunique())}")

    print("\n=== 6. MISSING VALUES ===")
    missing_counts = df.isna().sum()
    missing_pct = (missing_counts / len(df)) * 100
    missing_df = pd.DataFrame({"missing_count": missing_counts, "missing_pct": missing_pct.round(2)})
    print(missing_df.to_string())

    print("\n=== 7. EXACT DUPLICATE ROWS ===")
    dup_rows = int(df.duplicated().sum())
    print(f"Exact duplicate rows: {dup_rows}")

    print("\n=== 8. DESCRIPTIVE STATISTICS ===")
    stats = df[POLLUTANTS].describe(percentiles=[0.25, 0.5, 0.75]).T
    stats["median"] = df[POLLUTANTS].median()
    stats["iqr"] = stats["75%"] - stats["25%"]
    print(stats[["count", "mean", "std", "min", "25%", "median", "75%", "max", "iqr"]].round(3).to_string())

    print("\n=== 9. UNUSUAL / NEGATIVE / OUTLIER CHECKS ===")
    for col in POLLUTANTS:
        series = df[col].dropna()
        neg_cnt = int((series < 0).sum())
        zero_cnt = int((series == 0).sum())
        q1 = series.quantile(0.25)
        q3 = series.quantile(0.75)
        iqr = q3 - q1
        upper_fence = q3 + 1.5 * iqr
        extreme_fence = q3 + 3.0 * iqr
        outlier_cnt = int((series > upper_fence).sum())
        extreme_cnt = int((series > extreme_fence).sum())
        print(
            f"{col:5s} | <0: {neg_cnt:4d} | ==0: {zero_cnt:4d} | "
            f">1.5*IQR ({upper_fence:.2f}): {outlier_cnt:4d} | "
            f">3.0*IQR ({extreme_fence:.2f}): {extreme_cnt:4d} | max: {series.max():.3f}"
        )

    pm_ratio_anomaly = int(((df["PM2.5"].notna()) & (df["PM10"].notna()) & (df["PM2.5"] > df["PM10"])).sum())
    print(f"Rows where PM2.5 > PM10: {pm_ratio_anomaly}")

    print("\n=== 10. CORRELATION MATRIX (PEARSON) ===")
    corr = df[POLLUTANTS].corr()
    print(corr.round(3).to_string())

    summary = {
        "missing_df": missing_df,
        "stats": stats,
        "corr": corr,
        "min_date": min_date,
        "max_date": max_date,
        "dup_rows": dup_rows,
        "dup_timestamps": dup_timestamps,
        "pm_ratio_anomaly": pm_ratio_anomaly,
    }
    return df, summary


def save_missing_values_chart(missing_df: pd.DataFrame, out_dir: Path) -> None:
    """Save bar chart of missing value counts and percentages per column."""
    fig, ax = plt.subplots(figsize=(9, 5))
    cols = missing_df.index.tolist()
    pcts = missing_df["missing_pct"].values
    counts = missing_df["missing_count"].values
    colors = ["#d95f02" if p > 0 else "#1b9e77" for p in pcts]

    bars = ax.bar(cols, pcts, color=colors, edgecolor="black", alpha=0.85)
    ax.set_title("Missing Values by Column (% of Total Rows)", fontsize=13, fontweight="bold", pad=12)
    ax.set_ylabel("Missing Percentage (%)")
    ax.set_xlabel("Dataset Column")
    ax.set_ylim(0, max(pcts.max() * 1.25, 5))
    ax.grid(axis="y", linestyle="--", alpha=0.4)

    for bar, cnt, pct in zip(bars, counts, pcts):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + max(pcts.max() * 0.02, 0.1),
            f"{cnt:,}\n({pct:.2f}%)",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    fig.tight_layout()
    fig.savefig(out_dir / "missing_values.png", dpi=150)
    plt.close(fig)


def save_distribution_histograms(df: pd.DataFrame, out_dir: Path) -> None:
    """Save distribution histograms for all six pollutants."""
    fig, axes = plt.subplots(2, 3, figsize=(15, 9))
    axes = axes.flatten()
    palette = ["#2b8cbe", "#756bb1", "#e6550d", "#31a354", "#636363", "#de2d26"]

    for ax, col, color in zip(axes, POLLUTANTS, palette):
        values = df[col].dropna()
        sns.histplot(values, bins=50, kde=True, ax=ax, color=color, alpha=0.7)
        mean_val = values.mean()
        median_val = values.median()
        ax.axvline(mean_val, color="black", linestyle="--", linewidth=1.2, label=f"Mean: {mean_val:.2f}")
        ax.axvline(median_val, color="darkred", linestyle="-", linewidth=1.2, label=f"Median: {median_val:.2f}")
        ax.set_title(f"{col} Distribution", fontsize=11, fontweight="bold")
        ax.set_xlabel(col)
        ax.set_ylabel("Hourly Count")
        ax.legend(fontsize=8)
        ax.grid(axis="y", linestyle="--", alpha=0.3)

    fig.suptitle("Pollutant Concentration Distributions (Ghaziabad 2024–2026)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_dir / "pollutant_distributions.png", dpi=150)
    plt.close(fig)


def save_hourly_trends(df: pd.DataFrame, out_dir: Path) -> None:
    """Save both long-term hourly/rolling trends and average diurnal (0-23h) trends."""
    df_sorted = df.sort_values("hour_ending")

    # 1) Full timeline hourly series + 7-day rolling mean
    fig, axes = plt.subplots(6, 1, figsize=(14, 15), sharex=True)
    for ax, col in zip(axes, POLLUTANTS):
        ax.plot(
            df_sorted["hour_ending"],
            df_sorted[col],
            color="#a6bddb",
            linewidth=0.4,
            alpha=0.65,
            label="Hourly",
        )
        rolling = df_sorted.set_index("hour_ending")[col].rolling("7D", min_periods=24).mean()
        ax.plot(rolling.index, rolling.values, color="#045a8d", linewidth=1.2, label="7-day rolling mean")
        ax.set_ylabel(col, fontsize=10, fontweight="bold")
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(loc="upper right", fontsize=8)

    axes[0].set_title("Hourly Pollutant Trends Over Time (2024–2026)", fontsize=14, fontweight="bold", pad=10)
    axes[-1].set_xlabel("Date (hour_ending)")
    axes[-1].xaxis.set_major_locator(mdates.MonthLocator(interval=3))
    axes[-1].xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    fig.tight_layout()
    fig.savefig(out_dir / "hourly_timeseries_trends.png", dpi=150)
    plt.close(fig)

    # 2) Average hour-of-day (diurnal) profile
    df_sorted["hour_of_day"] = df_sorted["hour_ending"].dt.hour
    hourly_stats = df_sorted.groupby("hour_of_day")[POLLUTANTS].agg(["mean", "median"])

    fig, axes = plt.subplots(2, 3, figsize=(15, 9), sharex=True)
    axes = axes.flatten()
    hours = hourly_stats.index.values

    for ax, col in zip(axes, POLLUTANTS):
        mean_vals = hourly_stats[(col, "mean")].values
        median_vals = hourly_stats[(col, "median")].values
        ax.plot(hours, mean_vals, marker="o", markersize=3.5, color="#1f78b4", linewidth=1.8, label="Mean")
        ax.plot(hours, median_vals, marker="s", markersize=3.0, color="#e31a1c", linewidth=1.5, linestyle="--", label="Median")
        ax.set_title(f"{col} by Hour of Day", fontsize=11, fontweight="bold")
        ax.set_xlabel("Hour Ending (0–23)")
        ax.set_ylabel(col)
        ax.set_xticks(range(0, 24, 3))
        ax.grid(True, linestyle="--", alpha=0.35)
        ax.legend(fontsize=8)

    fig.suptitle("Average Hourly (Diurnal) Pollutant Trends (0–23h)", fontsize=14, fontweight="bold")
    fig.tight_layout(rect=[0, 0, 1, 0.96])
    fig.savefig(out_dir / "hourly_diurnal_trends.png", dpi=150)
    plt.close(fig)


def save_correlation_heatmap(corr: pd.DataFrame, out_dir: Path) -> None:
    """Save Pearson correlation heatmap between pollutants."""
    fig, ax = plt.subplots(figsize=(8, 6))
    sns.heatmap(
        corr,
        annot=True,
        fmt=".2f",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        center=0,
        square=True,
        linewidths=0.6,
        cbar_kws={"shrink": 0.8},
        ax=ax,
    )
    ax.set_title("Correlation Heatmap Between Pollutants (Pearson r)", fontsize=13, fontweight="bold", pad=12)
    fig.tight_layout()
    fig.savefig(out_dir / "correlation_heatmap.png", dpi=150)
    plt.close(fig)


def main() -> None:
    EDA_DIR.mkdir(parents=True, exist_ok=True)
    raw_df = pd.read_csv(DATA_PATH)
    df, summary = inspect_dataset(raw_df)

    save_missing_values_chart(summary["missing_df"], EDA_DIR)
    save_distribution_histograms(df, EDA_DIR)
    save_hourly_trends(df, EDA_DIR)
    save_correlation_heatmap(summary["corr"], EDA_DIR)
    print(f"\nSaved all EDA charts to: {EDA_DIR}")


if __name__ == "__main__":
    main()
