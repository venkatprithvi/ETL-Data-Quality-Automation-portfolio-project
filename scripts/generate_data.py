"""
Generate reproducible mock e-commerce datasets for ETL & DQ testing.

Day 1 (Initial Load) -> data/raw/day1/
  - customers.csv   (50 clean rows)
  - products.xlsx   (20 clean rows)
  - orders.parquet  (80 clean rows)
  - payments.csv    (80 clean rows)

Day 2 (Incremental Load + Intentional Bugs) -> data/raw/day2/
  - customers.csv   (12 rows: 10 new + 2 duplicate customer_ids, 1 null email)
  - products.xlsx   (5 clean new rows)
  - orders.parquet  (20 rows: includes 3 negative order_amounts, 2 orphan orders)
  - payments.csv    (20 matching rows)
"""

from datetime import date
from pathlib import Path
import random

from faker import Faker
import pandas as pd

SEED = 42
BASE_DIR = Path("data/raw")
DAY1_DIR = BASE_DIR / "day1"
DAY2_DIR = BASE_DIR / "day2"


def generate_customers(fake: Faker, start_id: int, count: int, start_date: date, end_date: date) -> list[dict]:
    rows = []
    for idx in range(start_id, start_id + count):
        rows.append(
            {
                "customer_id": f"CUST-{idx:04d}",
                "full_name": fake.name(),
                "email": fake.email(),
                "phone": fake.phone_number(),
                "city": fake.city(),
                "country": "India",
                "signup_date": fake.date_between(start_date=start_date, end_date=end_date),
                "is_active": random.choice([True, True, True, False]),
            }
        )
    return rows


def generate_products(fake: Faker, start_id: int, count: int) -> list[dict]:
    categories = ["Electronics", "Clothing", "Home & Kitchen", "Books", "Sports"]
    rows = []
    for idx in range(start_id, start_id + count):
        category = random.choice(categories)
        rows.append(
            {
                "product_id": f"PROD-{idx:04d}",
                "product_name": f"{fake.word().title()} {category.split()[0]} Item",
                "category": category,
                "unit_price": round(random.uniform(150.0, 15000.0), 2),
                "stock_qty": random.randint(10, 500),
            }
        )
    return rows


def generate_orders(
    fake: Faker,
    start_id: int,
    count: int,
    customer_ids: list[str],
    products: list[dict],
    start_date: date,
    end_date: date,
) -> list[dict]:
    statuses = ["PLACED", "SHIPPED", "DELIVERED", "DELIVERED"]
    rows = []
    for idx in range(start_id, start_id + count):
        product = random.choice(products)
        qty = random.randint(1, 5)
        unit_price = product["unit_price"]
        rows.append(
            {
                "order_id": f"ORD-{idx:04d}",
                "customer_id": random.choice(customer_ids),
                "product_id": product["product_id"],
                "quantity": qty,
                "unit_price": unit_price,
                "order_amount": round(qty * unit_price, 2),
                "order_status": random.choice(statuses),
                "order_date": fake.date_between(start_date=start_date, end_date=end_date),
            }
        )
    return rows


def generate_payments(orders: list[dict], start_id: int) -> list[dict]:
    methods = ["UPI", "CREDIT_CARD", "DEBIT_CARD", "NET_BANKING"]
    statuses = ["SUCCESS", "SUCCESS", "SUCCESS", "PENDING"]
    rows = []
    for offset, order in enumerate(orders):
        # Matching order_amount directly keeps order-to-payment total reconciliation aligned
        rows.append(
            {
                "payment_id": f"PAY-{start_id + offset:04d}",
                "order_id": order["order_id"],
                "payment_method": random.choice(methods),
                "payment_amount": order["order_amount"],
                "payment_status": random.choice(statuses),
                "payment_date": order["order_date"],
            }
        )
    return rows


def save_batch(
    output_dir: Path,
    customers: list[dict],
    products: list[dict],
    orders: list[dict],
    payments: list[dict],
) -> tuple[pd.DataFrame, pd.DataFrame, pd.DataFrame, pd.DataFrame]:
    output_dir.mkdir(parents=True, exist_ok=True)

    df_customers = pd.DataFrame(customers)
    df_products = pd.DataFrame(products)
    df_orders = pd.DataFrame(orders)
    df_payments = pd.DataFrame(payments)

    df_customers.to_csv(output_dir / "customers.csv", index=False)
    df_products.to_excel(output_dir / "products.xlsx", index=False)
    df_orders.to_parquet(output_dir / "orders.parquet", index=False)
    df_payments.to_csv(output_dir / "payments.csv", index=False)

    return df_customers, df_products, df_orders, df_payments


def main() -> None:
    # Lock both Faker and Python's random module so every run produces identical data
    Faker.seed(SEED)
    random.seed(SEED)
    fake = Faker()

    # ---------------- DAY 1: INITIAL LOAD (CLEAN BASELINE) ----------------
    d1_customers = generate_customers(fake, start_id=1, count=50, start_date=date(2026, 1, 1), end_date=date(2026, 11, 30))
    d1_products = generate_products(fake, start_id=1, count=20)
    d1_customer_ids = [c["customer_id"] for c in d1_customers]

    d1_orders = generate_orders(
        fake,
        start_id=1,
        count=80,
        customer_ids=d1_customer_ids,
        products=d1_products,
        start_date=date(2026, 12, 1),
        end_date=date(2026, 12, 20),
    )
    d1_payments = generate_payments(d1_orders, start_id=1)

    save_batch(DAY1_DIR, d1_customers, d1_products, d1_orders, d1_payments)

    # ---------------- DAY 2: INCREMENTAL LOAD + INTENTIONAL BUGS ----------------
    d2_customers = generate_customers(fake, start_id=51, count=10, start_date=date(2026, 12, 21), end_date=date(2026, 12, 25))
    d2_products = generate_products(fake, start_id=21, count=5)

    valid_customer_ids = d1_customer_ids + [c["customer_id"] for c in d2_customers]
    all_products = d1_products + d2_products

    # Bug 1: 1 null email (on CUST-0055)
    d2_customers[4]["email"] = None

    # Bug 2: 2 duplicate customer_ids within Day 2 (CUST-0051 and CUST-0052)
    # Picking rows 0 and 1 avoids accidentally duplicating the null email row (index 4)
    d2_customers.append(d2_customers[0].copy())
    d2_customers.append(d2_customers[1].copy())

    d2_orders = generate_orders(
        fake,
        start_id=81,
        count=20,
        customer_ids=valid_customer_ids,
        products=all_products,
        start_date=date(2026, 12, 21),
        end_date=date(2026, 12, 25),
    )

    # Bug 3: 3 negative order_amounts (first 3 orders: ORD-0081, ORD-0082, ORD-0083)
    for i in range(3):
        d2_orders[i]["order_amount"] = -abs(d2_orders[i]["order_amount"])

    # Bug 4: 2 orphan orders referencing non-existent customer_ids (ORD-0099, ORD-0100)
    d2_orders[-2]["customer_id"] = "CUST-9991"
    d2_orders[-1]["customer_id"] = "CUST-9992"

    d2_payments = generate_payments(d2_orders, start_id=81)

    df_c2, df_p2, df_o2, df_pay2 = save_batch(DAY2_DIR, d2_customers, d2_products, d2_orders, d2_payments)

    # ---------------- PRINT VERIFICATION SUMMARY ----------------
    dup_customers = int(df_c2["customer_id"].duplicated().sum())
    null_emails = int(df_c2["email"].isna().sum())
    neg_orders = int((df_o2["order_amount"] < 0).sum())
    orphan_orders = int((~df_o2["customer_id"].isin(valid_customer_ids)).sum())

    print("Data generation complete!")
    print(f"\nDay 1 saved to: {DAY1_DIR.resolve()}")
    print(f"  customers.csv: {len(d1_customers)} | products.xlsx: {len(d1_products)} | orders.parquet: {len(d1_orders)} | payments.csv: {len(d1_payments)}")

    print(f"\nDay 2 saved to: {DAY2_DIR.resolve()}")
    print(f"  customers.csv: {len(df_c2)} | products.xlsx: {len(df_p2)} | orders.parquet: {len(df_o2)} | payments.csv: {len(df_pay2)}")

    print("\nIntentional Bugs Verification (Day 2):")
    print(f"  Duplicate customer_ids : {dup_customers} (expected: 2)")
    print(f"  Null emails            : {null_emails} (expected: 1)")
    print(f"  Negative order_amounts : {neg_orders} (expected: 3)")
    print(f"  Orphan orders          : {orphan_orders} (expected: 2)")


if __name__ == "__main__":
    main()