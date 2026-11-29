
from flask import render_template


def register_demo_routes(app):

    @app.route("/demo", methods=["GET"])
    def demo():

        products = [
            {"name": "Fresh Milk 1L", "category": "Dairy",
             "price": 450, "stock": 50},
            {"name": "White Rice 1kg", "category": "Grocery",
             "price": 230, "stock": 100},
            {"name": "Sugar 1kg", "category": "Grocery",
             "price": 280, "stock": 80},
            {"name": "Chocolate Biscuits", "category": "Snacks",
             "price": 150, "stock": 60},
            {"name": "Orange Juice 1L", "category": "Beverages",
             "price": 380, "stock": 40},
            {"name": "Mineral Water 1L", "category": "Beverages",
             "price": 120, "stock": 120},
            {"name": "Instant Noodles", "category": "Grocery",
             "price": 120, "stock": 75},
            {"name": "Fresh Bread", "category": "Bakery",
             "price": 170, "stock": 30}
        ]

        return render_template(
            "demo.html",
            products=products,
            total_products=len(products),
            total_stock=sum(p["stock"] for p in products)
        )
