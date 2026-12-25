"""Preview row counts, columns, and sample rows for Day 1 and Day 2 raw files."""

from pathlib import Path
import pandas as pd


def load_file(path: Path) -> pd.DataFrame:
    if path.suffix == ".csv":
        return pd.read_csv(path)
    if path.suffix == ".xlsx":
        return pd.read_excel(path)
    if path.suffix == ".parquet":
        return pd.read_parquet(path)
    raise ValueError(f"Unsupported file type: {path.suffix}")


def main() -> None:
    for day in ["day1", "day2"]:
        folder = Path("data/raw") / day
        print(f"\n========== {day.upper()} ==========")
        for filename in ["customers.csv", "products.xlsx", "orders.parquet", "payments.csv"]:
            file_path = folder / filename
            df = load_file(file_path)
            print(f"\n--- {filename} | shape={df.shape} | nulls={int(df.isna().sum().sum())} ---")
            print(df.head(3).to_string(index=False))

    # Print exact bug rows from Day 2 so you can eyeball them
    c1 = pd.read_csv("data/raw/day1/customers.csv")
    c2 = pd.read_csv("data/raw/day2/customers.csv")
    o2 = pd.read_parquet("data/raw/day2/orders.parquet")
    valid_ids = set(c1["customer_id"]).union(set(c2["customer_id"]))

    print("\n========== DAY 2 BUG ROWS ==========")
    print("\n[1] Duplicate customer_ids:")
    print(c2[c2.duplicated(subset=["customer_id"], keep=False)][["customer_id", "full_name", "email"]].to_string(index=False))

    print("\n[2] Null email:")
    print(c2[c2["email"].isna()][["customer_id", "full_name", "email"]].to_string(index=False))

    print("\n[3] Negative order_amounts:")
    print(o2[o2["order_amount"] < 0][["order_id", "customer_id", "order_amount"]].to_string(index=False))

    print("\n[4] Orphan orders:")
    print(o2[~o2["customer_id"].isin(valid_ids)][["order_id", "customer_id", "order_amount"]].to_string(index=False))


if __name__ == "__main__":
    main()

    