
"use strict";

const products = JSON.parse(
    document.getElementById("demoProducts").textContent
);

const cart = new Map();

const money = cents =>
    "Rs. " + (cents / 100).toLocaleString("en-US", {
        minimumFractionDigits: 2,
        maximumFractionDigits: 2
    });

function calculateTotals() {
    let subtotal = 0;

    cart.forEach((quantity, index) => {
        subtotal += Math.round(products[index].price * 100) * quantity;
    });

    const discountInput = document.getElementById("discount");

    const discount = Math.min(
        100,
        Math.max(0, Number(discountInput.value) || 0)
    );

    const discountAmount = Math.round(subtotal * discount / 100);

    return {
        subtotal,
        discountAmount,
        total: subtotal - discountAmount
    };
}

function addProduct(index) {
    if (!products[index]) return;

    const quantity = cart.get(index) || 0;

    if (quantity >= products[index].stock) {
        alert("Maximum demo stock reached.");
        return;
    }

    cart.set(index, quantity + 1);

    document.getElementById("receipt").hidden = true;

    renderCart();
}

function removeProduct(index) {
    const quantity = cart.get(index) || 0;

    if (quantity <= 1) {
        cart.delete(index);
    } else {
        cart.set(index, quantity - 1);
    }

    renderCart();
}

function renderCart() {
    const container = document.getElementById("cartItems");

    container.replaceChildren();

    if (cart.size === 0) {
        const empty = document.createElement("p");
        empty.className = "empty-cart";
        empty.textContent = "Your cart is empty.";
        container.appendChild(empty);
    }

    cart.forEach((quantity, index) => {
        const product = products[index];

        const item = document.createElement("div");
        item.className = "cart-item";

        const details = document.createElement("div");

        const name = document.createElement("strong");
        name.textContent = product.name;

        const price = document.createElement("small");
        price.textContent = money(
            Math.round(product.price * 100) * quantity
        );

        details.append(name, price);

        const controls = document.createElement("div");
        controls.className = "quantity-controls";

        const minus = document.createElement("button");
        minus.type = "button";
        minus.textContent = "−";
        minus.setAttribute("aria-label", "Remove " + product.name);
        minus.addEventListener("click", () => removeProduct(index));

        const count = document.createElement("span");
        count.textContent = quantity;

        const plus = document.createElement("button");
        plus.type = "button";
        plus.textContent = "+";
        plus.setAttribute("aria-label", "Add " + product.name);
        plus.addEventListener("click", () => addProduct(index));

        controls.append(minus, count, plus);
        item.append(details, controls);
        container.appendChild(item);
    });

    updateTotals();
}

function updateTotals() {
    const totals = calculateTotals();

    document.getElementById("subtotal").textContent =
        money(totals.subtotal);

    document.getElementById("discountAmount").textContent =
        money(totals.discountAmount);

    document.getElementById("grandTotal").textContent =
        money(totals.total);

    document.getElementById("checkoutButton").disabled =
        cart.size === 0;
}

function clearCart() {
    cart.clear();

    document.getElementById("discount").value = 0;
    document.getElementById("receipt").hidden = true;

    renderCart();
}

function checkout() {
    if (cart.size === 0) return;

    const totals = calculateTotals();

    const paymentMethod =
        document.getElementById("paymentMethod").value;

    const quantity = [...cart.values()].reduce(
        (sum, value) => sum + value, 0
    );

    const invoice = "DEMO-" + Date.now();

    document.getElementById("receiptDetails").textContent =
        "Invoice: " + invoice +
        " | Items: " + quantity +
        " | Total: " + money(totals.total) +
        " | Payment: " + paymentMethod;

    cart.clear();

    document.getElementById("discount").value = 0;

    renderCart();

    const receipt = document.getElementById("receipt");

    receipt.hidden = false;

    receipt.scrollIntoView({
        behavior: "smooth",
        block: "center"
    });
}

document.querySelectorAll(".add-button").forEach(button => {
    button.addEventListener("click", () => {
        addProduct(Number(button.dataset.index));
    });
});

document.getElementById("discount")
    .addEventListener("input", updateTotals);

document.getElementById("discount")
    .addEventListener("change", event => {
        event.target.value = Math.min(
            100,
            Math.max(0, Number(event.target.value) || 0)
        );

        updateTotals();
    });

document.getElementById("clearButton")
    .addEventListener("click", clearCart);

document.getElementById("checkoutButton")
    .addEventListener("click", checkout);

document.getElementById("productSearch")
    .addEventListener("input", event => {
        const search = event.target.value.toLowerCase();

        document.querySelectorAll(
            "#inventoryTable tbody tr"
        ).forEach(row => {
            row.hidden = !row.textContent
                .toLowerCase()
                .includes(search);
        });
    });

renderCart();
