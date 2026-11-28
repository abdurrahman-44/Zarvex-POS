
from flask import (
    render_template, request, redirect,
    url_for, flash, Response
)

from database import get_db_connection
from contextlib import closing
from datetime import datetime, timedelta
from decimal import Decimal

import csv
import io


# ==========================================
# DATE RANGE MANAGEMENT
# ==========================================

def get_report_dates():

    today = datetime.now().date()
    period = request.args.get("period", "week")

    if period == "today":
        date_from = today
        date_to = today

    elif period == "month":
        date_from = today.replace(day=1)
        date_to = today

    elif period == "custom":

        try:
            date_from = datetime.strptime(
                request.args.get("date_from", ""),
                "%Y-%m-%d"
            ).date()

            date_to = datetime.strptime(
                request.args.get("date_to", ""),
                "%Y-%m-%d"
            ).date()

        except ValueError:
            raise ValueError(
                "Please select valid dates."
            )

    else:
        period = "week"
        date_from = today - timedelta(days=6)
        date_to = today

    if date_from > date_to:
        raise ValueError(
            "Start date cannot be after end date."
        )

    if date_to > today:
        raise ValueError(
            "End date cannot be in the future."
        )

    if (date_to - date_from).days > 365:
        raise ValueError(
            "Select a maximum of 366 days."
        )

    return (
        period,
        date_from.isoformat(),
        date_to.isoformat()
    )


# ==========================================
# COLLECT REPORT DATA
# ==========================================

def get_report_data(conn, date_from, date_to):

    parameters = (date_from, date_to)

    # Financial summary

    summary = conn.execute("""
        SELECT
            COUNT(*) AS transactions,
            COALESCE(SUM(subtotal), 0) AS subtotal,
            COALESCE(SUM(discount), 0) AS discounts,
            COALESCE(SUM(total_amount), 0) AS revenue

        FROM sales

        WHERE DATE(sale_date, 'localtime')
        BETWEEN ? AND ?
    """, parameters).fetchone()

    # Historical product costs

    cost_summary = conn.execute("""
        SELECT
            COALESCE(
                SUM(sale_items.purchase_price *
                    sale_items.quantity), 0
            ) AS cost_of_goods,

            COALESCE(
                SUM(sale_items.quantity), 0
            ) AS items_sold

        FROM sale_items

        JOIN sales
            ON sale_items.sale_id = sales.sale_id

        WHERE DATE(sales.sale_date, 'localtime')
        BETWEEN ? AND ?
    """, parameters).fetchone()

    revenue = summary["revenue"]
    transactions = summary["transactions"]
    cost_of_goods = cost_summary["cost_of_goods"]

    gross_profit = revenue - cost_of_goods

    profit_margin = (
        gross_profit / revenue * 100
        if revenue > 0 else None
    )

    average_sale = (
        Decimal(revenue) / transactions
        if transactions > 0 else 0
    )

    # ======================================
    # DAILY SALES
    # ======================================

    daily_rows = conn.execute("""
        WITH sale_costs AS (

            SELECT
                sale_id,
                SUM(purchase_price * quantity) AS cost,
                SUM(quantity) AS units

            FROM sale_items

            GROUP BY sale_id
        )

        SELECT
            DATE(sales.sale_date, 'localtime')
                AS report_date,

            COUNT(*) AS transactions,

            SUM(sales.total_amount) AS revenue,

            SUM(sales.discount) AS discounts,

            SUM(COALESCE(sale_costs.cost, 0))
                AS cost,

            SUM(COALESCE(sale_costs.units, 0))
                AS units

        FROM sales

        LEFT JOIN sale_costs
            ON sales.sale_id = sale_costs.sale_id

        WHERE DATE(sales.sale_date, 'localtime')
        BETWEEN ? AND ?

        GROUP BY report_date

        ORDER BY report_date

    """, parameters).fetchall()

    daily_lookup = {
        row["report_date"]: dict(row)
        for row in daily_rows
    }

    daily_sales = []

    current = datetime.strptime(
        date_from, "%Y-%m-%d"
    ).date()

    end = datetime.strptime(
        date_to, "%Y-%m-%d"
    ).date()

    while current <= end:

        day = current.isoformat()

        row = daily_lookup.get(day, {
            "report_date": day,
            "transactions": 0,
            "revenue": 0,
            "discounts": 0,
            "cost": 0,
            "units": 0
        })

        row["profit"] = (
            row["revenue"] - row["cost"]
        )

        row["label"] = current.strftime("%d %b")

        daily_sales.append(row)

        current += timedelta(days=1)

    chart_max = max(
        (
            max(
                abs(row["revenue"]),
                abs(row["profit"])
            )
            for row in daily_sales
        ),
        default=0
    )

    for row in daily_sales:

        row["revenue_height"] = (
            row["revenue"] / chart_max * 100
            if chart_max else 0
        )

        row["profit_height"] = (
            abs(row["profit"]) / chart_max * 100
            if chart_max else 0
        )

    # ======================================
    # BEST-SELLING PRODUCTS
    # ======================================

    top_products = conn.execute("""
        SELECT
            products.product_id,
            products.product_name,
            products.barcode,

            SUM(sale_items.quantity)
                AS quantity_sold,

            SUM(sale_items.total_price)
                AS gross_sales,

            SUM(sale_items.purchase_price *
                sale_items.quantity)
                AS product_cost

        FROM sale_items

        JOIN sales
            ON sale_items.sale_id = sales.sale_id

        JOIN products
            ON sale_items.product_id =
               products.product_id

        WHERE DATE(sales.sale_date, 'localtime')
        BETWEEN ? AND ?

        GROUP BY products.product_id

        ORDER BY quantity_sold DESC,
                 products.product_name

        LIMIT 10

    """, parameters).fetchall()

    top_products = [
        dict(row) for row in top_products
    ]

    max_quantity = max(
        (row["quantity_sold"] for row in top_products),
        default=0
    )

    for row in top_products:

        row["percentage"] = (
            row["quantity_sold"] / max_quantity * 100
            if max_quantity else 0
        )

    # ======================================
    # CATEGORY PERFORMANCE
    # ======================================

    categories = conn.execute("""
        SELECT
            COALESCE(
                categories.category_name,
                'Uncategorized'
            ) AS category_name,

            SUM(sale_items.quantity)
                AS quantity_sold,

            SUM(sale_items.total_price)
                AS gross_sales,

            SUM(sale_items.purchase_price *
                sale_items.quantity)
                AS product_cost

        FROM sale_items

        JOIN sales
            ON sale_items.sale_id = sales.sale_id

        JOIN products
            ON sale_items.product_id =
               products.product_id

        LEFT JOIN categories
            ON products.category_id =
               categories.category_id

        WHERE DATE(sales.sale_date, 'localtime')
        BETWEEN ? AND ?

        GROUP BY categories.category_id,
                 categories.category_name

        ORDER BY gross_sales DESC

    """, parameters).fetchall()

    # ======================================
    # PAYMENT METHODS
    # ======================================

    payments = conn.execute("""
        SELECT
            payment_method,
            COUNT(*) AS transactions,
            SUM(total_amount) AS revenue

        FROM sales

        WHERE DATE(sale_date, 'localtime')
        BETWEEN ? AND ?

        GROUP BY payment_method

        ORDER BY revenue DESC

    """, parameters).fetchall()

    payments = [
        dict(row) for row in payments
    ]

    for payment in payments:

        payment["percentage"] = (
            payment["revenue"] / revenue * 100
            if revenue > 0 else 0
        )

    # ======================================
    # CASHIER PERFORMANCE
    # ======================================

    cashiers = conn.execute("""
        SELECT
            users.user_id,
            users.full_name,
            users.role,

            COUNT(sales.sale_id)
                AS transactions,

            SUM(sales.total_amount)
                AS revenue,

            SUM(sales.discount)
                AS discounts

        FROM sales

        JOIN users
            ON sales.user_id = users.user_id

        WHERE DATE(sales.sale_date, 'localtime')
        BETWEEN ? AND ?

        GROUP BY users.user_id

        ORDER BY revenue DESC

    """, parameters).fetchall()

    # ======================================
    # CUSTOMER ANALYTICS
    # ======================================

    customer_stats = conn.execute("""
        SELECT

            COUNT(
                CASE
                    WHEN customer_id IS NOT NULL
                    THEN 1
                END
            ) AS registered_sales,

            COUNT(
                CASE
                    WHEN customer_id IS NULL
                    THEN 1
                END
            ) AS walkin_sales

        FROM sales

        WHERE DATE(sale_date, 'localtime')
        BETWEEN ? AND ?

    """, parameters).fetchone()

    return {
        "revenue": revenue,
        "subtotal": summary["subtotal"],
        "discounts": summary["discounts"],
        "transactions": transactions,
        "cost_of_goods": cost_of_goods,
        "gross_profit": gross_profit,
        "profit_margin": profit_margin,
        "average_sale": average_sale,
        "items_sold": cost_summary["items_sold"],
        "daily_sales": daily_sales,
        "top_products": top_products,
        "categories": categories,
        "payments": payments,
        "cashiers": cashiers,
        "customer_stats": customer_stats
    }


# ==========================================
# CSV HELPERS
# ==========================================

def csv_money(value):

    return f"{Decimal(value) / 100:.2f}"


def safe_csv_text(value):

    text = str(value or "")

    if text.lstrip().startswith(
        ("=", "+", "-", "@")
    ) or text.startswith(("\t", "\r", "\n")):

        return "'" + text

    return text


# ==========================================
# REGISTER REPORT ROUTES
# ==========================================

def register_report_routes(app, admin_required):

    # Reports dashboard

    @app.route("/reports")
    @admin_required
    def reports():

        try:

            period, date_from, date_to = (
                get_report_dates()
            )

        except ValueError as error:

            flash(str(error), "error")

            return redirect(
                url_for("reports", period="week")
            )

        with closing(get_db_connection()) as conn:

            conn.execute("BEGIN")

            with conn:

                data = get_report_data(
                    conn, date_from, date_to
                )

        return render_template(
            "reports.html",
            report=data,
            period=period,
            date_from=date_from,
            date_to=date_to,
            today=datetime.now().date().isoformat(),
            generated_at=datetime.now().strftime(
                "%d %B %Y, %I:%M %p"
            )
        )

    # ======================================
    # CSV EXPORT
    # ======================================

    @app.route("/reports/export")
    @admin_required
    def export_reports():

        try:

            period, date_from, date_to = (
                get_report_dates()
            )

        except ValueError as error:

            flash(str(error), "error")

            return redirect(url_for("reports"))

        with closing(get_db_connection()) as conn:

            conn.execute("BEGIN")

            with conn:

                data = get_report_data(
                    conn, date_from, date_to
                )

        output = io.StringIO(newline="")
        writer = csv.writer(output)

        writer.writerow([
            "ZARVEX POS - SALES REPORT"
        ])

        writer.writerow(["From", date_from])
        writer.writerow(["To", date_to])
        writer.writerow([])

        # Financial summary

        writer.writerow(["FINANCIAL SUMMARY"])
        writer.writerow(["Metric", "Value"])

        writer.writerow([
            "Revenue (LKR)",
            csv_money(data["revenue"])
        ])

        writer.writerow([
            "Discounts (LKR)",
            csv_money(data["discounts"])
        ])

        writer.writerow([
            "Cost of goods sold (LKR)",
            csv_money(data["cost_of_goods"])
        ])

        writer.writerow([
            "Gross profit (LKR)",
            csv_money(data["gross_profit"])
        ])

        writer.writerow([
            "Gross profit margin (%)",
            (
                f"{data['profit_margin']:.2f}"
                if data["profit_margin"] is not None
                else "N/A"
            )
        ])

        writer.writerow([
            "Transactions",
            data["transactions"]
        ])

        writer.writerow([
            "Items sold",
            data["items_sold"]
        ])

        writer.writerow([
            "Average transaction (LKR)",
            csv_money(data["average_sale"])
        ])

        writer.writerow([])

        # Daily sales

        writer.writerow(["DAILY SALES"])

        writer.writerow([
            "Date",
            "Transactions",
            "Items Sold",
            "Revenue (LKR)",
            "Discounts (LKR)",
            "Cost (LKR)",
            "Gross Profit (LKR)"
        ])

        for row in data["daily_sales"]:

            writer.writerow([
                row["report_date"],
                row["transactions"],
                row["units"],
                csv_money(row["revenue"]),
                csv_money(row["discounts"]),
                csv_money(row["cost"]),
                csv_money(row["profit"])
            ])

        writer.writerow([])

        # Best-selling products

        writer.writerow([
            "TOP 10 PRODUCTS - BEFORE DISCOUNTS"
        ])

        writer.writerow([
            "Product",
            "Barcode",
            "Quantity Sold",
            "Gross Sales (LKR)",
            "Cost (LKR)"
        ])

        for row in data["top_products"]:

            writer.writerow([
                safe_csv_text(row["product_name"]),
                safe_csv_text(row["barcode"]),
                row["quantity_sold"],
                csv_money(row["gross_sales"]),
                csv_money(row["product_cost"])
            ])

        writer.writerow([])

        # Categories

        writer.writerow([
            "CATEGORY PERFORMANCE - BEFORE DISCOUNTS"
        ])

        writer.writerow([
            "Category",
            "Quantity Sold",
            "Gross Sales (LKR)",
            "Cost (LKR)"
        ])

        for row in data["categories"]:

            writer.writerow([
                safe_csv_text(row["category_name"]),
                row["quantity_sold"],
                csv_money(row["gross_sales"]),
                csv_money(row["product_cost"])
            ])

        writer.writerow([])

        # Payment methods

        writer.writerow(["PAYMENT METHODS"])

        writer.writerow([
            "Method",
            "Transactions",
            "Revenue (LKR)",
            "Revenue Share (%)"
        ])

        for row in data["payments"]:

            writer.writerow([
                safe_csv_text(row["payment_method"]),
                row["transactions"],
                csv_money(row["revenue"]),
                f"{row['percentage']:.2f}"
            ])

        writer.writerow([])

        # Cashier performance

        writer.writerow(["CASHIER PERFORMANCE"])

        writer.writerow([
            "Employee",
            "Role",
            "Transactions",
            "Revenue (LKR)",
            "Discounts (LKR)"
        ])

        for row in data["cashiers"]:

            writer.writerow([
                safe_csv_text(row["full_name"]),
                safe_csv_text(row["role"]),
                row["transactions"],
                csv_money(row["revenue"]),
                csv_money(row["discounts"])
            ])

        writer.writerow([])

        # Customer sales

        writer.writerow(["CUSTOMER SALES"])

        writer.writerow([
            "Registered Customer Sales",
            data["customer_stats"]["registered_sales"]
        ])

        writer.writerow([
            "Walk-in Customer Sales",
            data["customer_stats"]["walkin_sales"]
        ])

        filename = (
            f"Zarvex_Report_"
            f"{date_from}_to_{date_to}.csv"
        )

        return Response(
            "\ufeff" + output.getvalue(),
            mimetype="text/csv",
            headers={
                "Content-Disposition":
                    f'attachment; filename="{filename}"'
            }
        )
