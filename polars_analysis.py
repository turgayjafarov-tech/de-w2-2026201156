import json
import time
from pathlib import Path

import polars as pl


STUDENT_ID = "2026201156"
ORDERS_FILE = f"orders_{STUDENT_ID}.csv"
CUSTOMERS_FILE = f"customers_{STUDENT_ID}.jsonl"


city_aliases = {
    "baku": "Bakı",
    "bakı": "Bakı",
    "baki": "Bakı",
    "gence": "Gəncə",
    "gəncə": "Gəncə",
    "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt",
    "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran",
    "lankaran": "Lənkəran",
}


def build_lazy_pipeline():
    customers_lf = (
        pl.scan_ndjson(CUSTOMERS_FILE)
        .unique()
        .with_columns(
            pl.col("city")
            .str.strip_chars()
            .str.to_lowercase()
            .replace(city_aliases)
            .alias("city")
        )
    )

    orders_lf = (
        pl.scan_csv(
            ORDERS_FILE,
            schema_overrides={"amount": pl.Float64},
            null_values=["N/A"],
        )
        .unique()
        .with_columns(
            pl.col("status").str.strip_chars().str.to_lowercase(),
            pl.col("order_date").str.to_date(format="%d.%m.%Y", strict=False),
            pl.col("amount").cast(pl.Float64, strict=False),
        )
        .filter(
            pl.col("order_date").is_not_null(),
            pl.col("order_date") < pl.lit("2027-01-01").str.to_date(),
            pl.col("amount").is_not_null(),
            pl.col("amount") >= 0,
        )
    )

    # Median is calculated on the already valid positive amount data.
    median_lf = orders_lf.select(pl.col("amount").median().alias("median_amount"))
    median_value = median_lf.collect().item()
    extreme_limit = median_value * 20

    matched_lf = (
        orders_lf.filter(pl.col("amount") <= extreme_limit)
        .join(customers_lf, on="customer_id", how="left", validate="m:1")
        .filter(pl.col("city").is_not_null())
        .with_columns(
            pl.col("order_date").dt.strftime("%Y-%m").alias("month")
        )
        .filter(pl.col("status") == "completed")
    )

    pivot_lf = (
        matched_lf.group_by(["city", "month"])
        .agg(pl.col("amount").sum().alias("revenue"))
        .pivot(
            on="month",
            on_columns=[f"2026-{month:02d}" for month in range(1, 13)],
            index="city",
            values="revenue",
            aggregate_function="sum",
        )
        .fill_null(0)
        .sort("city")
    )
    return pivot_lf, extreme_limit


pivot_lf, polars_limit = build_lazy_pipeline()
plan = pivot_lf.explain(optimized=True)

polars_times = []
for _ in range(3):
    start = time.perf_counter()
    polars_result = pivot_lf.collect()
    polars_times.append(time.perf_counter() - start)

polars_avg = sum(polars_times) / 3
polars_result.write_csv("polars_city_month_revenue.csv")
Path("polars_explain.txt").write_text(plan, encoding="utf-8")

print("Polars median extreme limit:", polars_limit)
print("Polars pivot:")
print(polars_result)
print("Polars times:", polars_times)
print("Polars average:", polars_avg)
print("\nOptimized explain():")
print(plan)

summary = {
    "student_id": STUDENT_ID,
    "polars_avg_seconds": polars_avg,
    "polars_runs_seconds": polars_times,
    "polars_limit": polars_limit,
}
Path("polars_benchmark.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
