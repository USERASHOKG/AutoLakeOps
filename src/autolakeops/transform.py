from datetime import datetime


def transform_rows(rows: list[dict[str, str]]) -> list[dict[str, str]]:
    """Pure transformation logic shared by local processing and Glue adapters."""
    output = []
    for row in rows:
        amount = float(row["amount"])
        output.append({
            "order_id": row["order_id"].strip(),
            "customer_id": row["customer_id"].strip(),
            "order_date": row["order_date"].strip(),
            "amount": f"{amount:.2f}",
            "currency": row["currency"].strip().upper(),
            "order_month": datetime.strptime(row["order_date"].strip(), "%Y-%m-%d").strftime("%Y-%m"),
        })
    return output
