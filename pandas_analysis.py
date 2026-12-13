import json
import time
import unicodedata
from pathlib import Path

import pandas as pd


STUDENT_ID = "2026201156"
ORDERS_FILE = Path(f"orders_{STUDENT_ID}.csv")
CUSTOMERS_FILE = Path(f"customers_{STUDENT_ID}.jsonl")


def log_step(log, step, before, after, reason):
    log.append({
        "addım": step,
        "əvvəl_sətir": before,
        "sonra_sətir": after,
        "təsir_edən_sətir": before - after,
        "səbəb": reason,
    })


city_map = {
    "baku": "Bakı",
    "bakı": "Bakı",
    "gence": "Gəncə",
    "gəncə": "Gəncə",
    "ganja": "Gəncə",
    "sumqayıt": "Sumqayıt",
    "sumgait": "Sumqayıt",
    "lənkəran": "Lənkəran",
    "lankaran": "Lənkəran",
}


with CUSTOMERS_FILE.open("r", encoding="utf-8") as f:
    customers_raw = pd.DataFrame([json.loads(line) for line in f if line.strip()])

orders_raw = pd.read_csv(ORDERS_FILE)

print("=== INITIAL ORDERS ===")
print("shape:", orders_raw.shape)
print(orders_raw.info())
print("isna().sum():")
print(orders_raw.isna().sum())
print("status value_counts():")
print(orders_raw["status"].value_counts(dropna=False))

print("\n=== INITIAL CUSTOMERS ===")
print("shape:", customers_raw.shape)
print(customers_raw.info())
print("isna().sum():")
print(customers_raw.isna().sum())
print("city value_counts():")
print(customers_raw["city"].value_counts(dropna=False).head(20))
print("\nRandom order sample:")
print(orders_raw.sample(15, random_state=1).to_string(index=False))

cleaning_log = []

# Customer duplication and normalization
before = len(customers_raw)
customers = customers_raw.drop_duplicates().copy()
log_step(cleaning_log, "Müştəri cədvəlində tam dublikatları sil", before, len(customers),
         "Eyni customer_id, city, email və phone sətri təkrar idi")

customers["city"] = (
    customers["city"]
    .fillna("")
    .map(lambda value: unicodedata.normalize("NFC", str(value).strip()))
)
customers["city"] = (
    customers["city"]
    .str.lower()
    .replace({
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
    })
)

# Order duplicate and field normalization
before = len(orders_raw)
orders = orders_raw.drop_duplicates().copy()
log_step(cleaning_log, "Sifariş cədvəlində tam dublikatları sil", before, len(orders),
         "Tam eyni sifariş sətri təkrar daxil idi")

orders["status"] = orders["status"].str.strip().str.lower()

orders["order_date"] = pd.to_datetime(
    orders["order_date"], format="%d.%m.%Y", errors="coerce"
)
before = len(orders)
orders = orders.loc[
    orders["order_date"].notna()
    & (orders["order_date"] < pd.Timestamp("2027-01-01"))
].copy()
log_step(cleaning_log, "Tarixi pozuntuları sil", before, len(orders),
         "Formatı oxuna bilməyən və 2027-ci ilə aid gələcək tarixlər silindi")

orders["amount"] = pd.to_numeric(orders["amount"], errors="coerce")
before = len(orders)
orders = orders.loc[orders["amount"].notna()].copy()
log_step(cleaning_log, "Sayısal olmayan məbləğləri sil", before, len(orders),
         "N/A dəyərləri real sənəd vasitəsilə istifadə edilə bilməz")

before = len(orders)
orders = orders.loc[orders["amount"] >= 0].copy()
log_step(cleaning_log, "Mənfi məbləğləri sil", before, len(orders),
         "Mənfi satış məbləği biznes baxımından qeyri-mümkündür")

amount_median = orders["amount"].median()
extreme_limit = amount_median * 20
before = len(orders)
orders = orders.loc[orders["amount"] <= extreme_limit].copy()
log_step(cleaning_log, "Həddindən artıq böyük məbləğləri sil",
         before, len(orders),
         f"Mediandan 20 dəfədən çox olan məbləğlər silindi (limit={extreme_limit:.2f})")

# Missing customer IDs are checked and removed from customer analysis as unresolved
before = len(orders)
merged = orders.merge(
    customers,
    how="left",
    on="customer_id",
    validate="many_to_one",
    indicator=True,
)
matched = merged.loc[merged["_merge"] == "both"].drop(columns="_merge").copy()
unmatched_count = int((merged["_merge"] == "left_only").sum())
log_step(cleaning_log, "Müştərisi tapılmayan sifarişləri at",
         before, len(matched),
         f"{unmatched_count} sətir müştəri tablında yoxdur; city analizi üçün atıldı")

matched["month"] = matched["order_date"].dt.to_period("M").astype(str)

# City x month pivot for completed orders
completed = matched.loc[matched["status"] == "completed"].copy()
pivot = pd.pivot_table(
    completed,
    index="city",
    columns="month",
    values="amount",
    aggfunc="sum",
    fill_value=0,
)

# Median gap in days between first and second order
orders_by_customer = (
    matched.sort_values(["customer_id", "order_date", "order_id"])
    .groupby("customer_id", sort=False)
)
first_two = orders_by_customer.head(2)
first_second = (
    first_two.groupby("customer_id")["order_date"]
    .apply(list)
)
gaps = []
for dates in first_second:
    if len(dates) == 2:
        gaps.append((dates[1] - dates[0]).days)
median_gap = float(pd.Series(gaps).median()) if gaps else None

# Month and city with maximum total revenue
city_month_revenue = (
    completed.groupby(["city", "month"])["amount"].sum().sort_values(ascending=False)
)
top_city_month = city_month_revenue.index[0]
top_revenue = float(city_month_revenue.iloc[0])

# Quality metrics
missing_email = int(customers_raw["email"].isna().sum())
missing_amount = int(pd.to_numeric(orders_raw["amount"], errors="coerce").isna().sum())
negative_amount = int(pd.to_numeric(orders_raw["amount"], errors="coerce").lt(0).sum())
future_dates = int(
    pd.to_datetime(orders_raw["order_date"], format="%d.%m.%Y", errors="coerce")
    .ge(pd.Timestamp("2027-01-01")).sum()
)
customer_duplicate_rows = int(len(customers_raw) - len(customers_raw.drop_duplicates()))
order_duplicate_rows = int(len(orders_raw) - len(orders_raw.drop_duplicates()))
status_variants = int(orders_raw["status"].nunique(dropna=False) - 1)
city_variants = int(customers_raw["city"].nunique(dropna=False) - 1)
unmatched_ids = int(
    (~orders_raw["customer_id"].isin(customers_raw["customer_id"].unique())).sum()
)

quality_metrics = [
    ("Tamlıq", "customers.email boşdur", missing_email,
     "Müştəri cədvəlində NaN/boş email sayı"),
    ("Tamlıq", "orders.amount N/A/boşdur", missing_amount,
     "Sifariş cədvəlində sayısal olmayan və ya boş amount sayı"),
    ("Unikallıq", "Tam təkrarlanan müştəri sətri", customer_duplicate_rows,
     "Tam eyni müştəri sətrinin təkrar sayı"),
    ("Unikallıq", "Tam təkrarlanan sifariş sətri", order_duplicate_rows,
     "Tam eyni sifariş sətrinin təkrar sayı"),
    ("Düzgünlük", "Mənfi sifariş məbləği", negative_amount,
     "0-dan kiçik məbləğ sayı"),
    ("Düzgünlük", "Müştərisi tapılmayan sifariş", unmatched_ids,
     "Müştəri cədvəlində customer_id olmayan sifariş sayı"),
    ("Ardıcıllıq", "Şəhər variantları", city_variants,
     "NFC və whitespace təmizlənmədən əvvəl city unikallıq sayıdan alternativ say"),
    ("Ardıcıllıq", "Status variantları", status_variants,
     "completed/Completed kimi case fərqi olan status variantlarının sayı"),
    ("Vaxtında olma", "Gələcək tarixli sifariş", future_dates,
     "2027-01-01 və ya sonrakı tarixli sifariş sayı"),
    ("Dəqiqlik", "Medianin 20 dəfəsindən böyük məbləğ",
     int((pd.to_numeric(orders_raw["amount"], errors="coerce") > extreme_limit).sum()),
     f"Original amount məbləğində limit={extreme_limit:.2f}"),
]
quality_df = pd.DataFrame(
    quality_metrics,
    columns=["ölçü", "problem", "say", "yoxlama"],
)

pd.DataFrame(cleaning_log).to_csv("cleaning_log.csv", index=False, encoding="utf-8-sig")
quality_df.to_csv("quality_metrics.csv", index=False, encoding="utf-8-sig")
pivot.to_csv("city_month_revenue_pivot.csv", encoding="utf-8-sig")

print("\n=== CLEANING LOG ===")
print(pd.DataFrame(cleaning_log).to_string(index=False))
print("\n=== QUALITY METRICS ===")
print(quality_df.to_string(index=False))
print("\n=== CITY × MONTH PIVOT ===")
print(pivot.to_string())
print("\nFirst two order median gap (days):", median_gap)
print("Top city-month:", top_city_month, "revenue:", top_revenue)
print("Unmatched orders:", unmatched_count)

summary = {
    "student_id": STUDENT_ID,
    "initial_orders": int(len(orders_raw)),
    "initial_customers": int(len(customers_raw)),
    "final_matched_orders": int(len(matched)),
    "unmatched_orders": unmatched_count,
    "first_second_median_days": median_gap,
    "top_city_month": list(top_city_month),
    "top_revenue": top_revenue,
    "extreme_limit": float(extreme_limit),
}
Path("analysis_summary.json").write_text(
    json.dumps(summary, ensure_ascii=False, indent=2),
    encoding="utf-8",
)


def pandas_benchmark_run():
    customers_b = pd.read_json(CUSTOMERS_FILE, lines=True).drop_duplicates().copy()
    customers_b["city"] = (
        customers_b["city"].fillna("").map(
            lambda value: unicodedata.normalize("NFC", str(value).strip())
        ).str.lower().replace({
            "baku": "Bakı", "bakı": "Bakı", "baki": "Bakı",
            "gence": "Gəncə", "gəncə": "Gəncə", "ganja": "Gəncə",
            "sumqayıt": "Sumqayıt", "sumgait": "Sumqayıt",
            "lənkəran": "Lənkəran", "lankaran": "Lənkəran",
        })
    )
    orders_b = pd.read_csv(ORDERS_FILE).drop_duplicates().copy()
    orders_b["status"] = orders_b["status"].str.strip().str.lower()
    orders_b["order_date"] = pd.to_datetime(
        orders_b["order_date"], format="%d.%m.%Y", errors="coerce"
    )
    orders_b["amount"] = pd.to_numeric(orders_b["amount"], errors="coerce")
    orders_b = orders_b.loc[
        orders_b["order_date"].notna()
        & (orders_b["order_date"] < pd.Timestamp("2027-01-01"))
        & orders_b["amount"].notna()
        & (orders_b["amount"] >= 0)
    ].copy()
    median = orders_b["amount"].median()
    orders_b = orders_b.loc[orders_b["amount"] <= median * 20].copy()
    merged_b = orders_b.merge(
        customers_b, how="inner", on="customer_id", validate="many_to_one"
    )
    merged_b["month"] = merged_b["order_date"].dt.to_period("M").astype(str)
    return pd.pivot_table(
        merged_b.loc[merged_b["status"] == "completed"],
        index="city",
        columns="month",
        values="amount",
        aggfunc="sum",
        fill_value=0,
    )


pandas_times = []
for _ in range(3):
    start = time.perf_counter()
    pandas_benchmark_pivot = pandas_benchmark_run()
    pandas_times.append(time.perf_counter() - start)

pandas_avg = sum(pandas_times) / 3
polars_benchmark_pivot = pd.read_csv("polars_city_month_revenue.csv").set_index("city")
pandas_compare = pandas_benchmark_pivot.sort_index()
polars_compare = polars_benchmark_pivot.reindex(columns=pandas_compare.columns).sort_index()

benchmark = {
    "student_id": STUDENT_ID,
    "pandas_avg_seconds": pandas_avg,
    "pandas_runs_seconds": pandas_times,
    "pivot_equal_with_polars": bool(
        pandas_compare.round(6).equals(polars_compare.round(6))
    ),
}
Path("pandas_benchmark.json").write_text(
    json.dumps(benchmark, ensure_ascii=False, indent=2),
    encoding="utf-8",
)
print("\nPandas benchmark times:", pandas_times)
print("Pandas average:", pandas_avg)
print("Pivot equal with Polars:", benchmark["pivot_equal_with_polars"])
