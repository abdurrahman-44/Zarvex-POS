
<!-- ===================================================== -->
<!--                 ZARVEX POS README                     -->
<!-- ===================================================== -->

<div align="center">

  <img src="static/images/branding/banner.svg" width="100%" alt="Zarvex POS Banner">

  <br><br>

  <img src="https://img.shields.io/badge/VERSION-1.0.0-16a34a?style=for-the-badge">
  <img src="https://img.shields.io/badge/STATUS-ACTIVE-22c55e?style=for-the-badge">
  <img src="https://img.shields.io/badge/PLATFORM-WEB-0f172a?style=for-the-badge">

  <br>

  <img src="https://img.shields.io/badge/Python-3776AB?style=for-the-badge&logo=python&logoColor=white">
  <img src="https://img.shields.io/badge/Flask-000000?style=for-the-badge&logo=flask&logoColor=white">
  <img src="https://img.shields.io/badge/SQLite-07405E?style=for-the-badge&logo=sqlite&logoColor=white">
  <img src="https://img.shields.io/badge/HTML5-E34F26?style=for-the-badge&logo=html5&logoColor=white">
  <img src="https://img.shields.io/badge/CSS3-1572B6?style=for-the-badge&logo=css3&logoColor=white">

  <br><br>

  <h2>Simplify Retail. Empower Business.</h2>

  <p>
    A modern, integrated Point of Sale and supermarket
    management system designed to simplify everyday retail
    operations through technology.
  </p>

  <p>
    <a href="#-overview">Overview</a> •
    <a href="#-core-features">Features</a> •
    <a href="#-system-architecture">Architecture</a> •
    <a href="#-getting-started">Installation</a> •
    <a href="#-screenshots">Screenshots</a> •
    <a href="#-developer">Developer</a>
  </p>

  <img src="https://img.shields.io/github/stars/abdurrahman-44/Zarvex-POS?style=social">
  <img src="https://img.shields.io/github/forks/abdurrahman-44/Zarvex-POS?style=social">

</div>

---

## 🌐 Overview

**Zarvex POS** is a web-based retail and supermarket
management system developed using Python, Flask,
SQLite, HTML and CSS.

It brings essential business operations into a single
platform, including billing, inventory management,
sales analytics, customer records, supplier management,
employee administration and database recovery.

The project demonstrates how fundamental programming
concepts can be transformed into a practical,
structured software solution.

> One powerful platform. Complete retail management.

---

## ⚡ Project Highlights

<div align="center">

| Development | Testing | Version |
|:---:|:---:|:---:|
| **10 Phases** | **12/12 Flask Tests** | **1.0.0** |
| Structured development | Passed during development | Initial version |

</div>

---

## 🚀 Core Features

<table>
  <tr>
    <td width="50%" valign="top">
      <h3>🛒 Point of Sale</h3>
      <ul>
        <li>Product search and barcode entry</li>
        <li>Shopping cart management</li>
        <li>Quantity and discount calculations</li>
        <li>Cash and manually recorded card payments</li>
        <li>Automatic invoice generation</li>
        <li>Printable sales receipts</li>
      </ul>
    </td>
    <td width="50%" valign="top">
      <h3>📦 Inventory Management</h3>
      <ul>
        <li>Product and category management</li>
        <li>Stock-in and stock-out operations</li>
        <li>Automatic stock deduction</li>
        <li>Low-stock monitoring</li>
        <li>Product expiry tracking</li>
        <li>Stock movement history</li>
      </ul>
    </td>
  </tr>

  <tr>
    <td valign="top">
      <h3>📊 Business Analytics</h3>
      <ul>
        <li>Sales performance dashboard</li>
        <li>Revenue monitoring</li>
        <li>Gross profit analysis</li>
        <li>Sales history</li>
        <li>Product performance reports</li>
        <li>Report exporting</li>
      </ul>
    </td>
    <td valign="top">
      <h3>👥 Customer Management</h3>
      <ul>
        <li>Customer registration</li>
        <li>Contact information</li>
        <li>Customer profiles</li>
        <li>Purchase history</li>
        <li>Walk-in customer support</li>
      </ul>
    </td>
  </tr>

  <tr>
    <td valign="top">
      <h3>🚚 Supplier Management</h3>
      <ul>
        <li>Supplier registration</li>
        <li>Supplier contact records</li>
        <li>Product supplier assignments</li>
        <li>Supplier profiles</li>
      </ul>
    </td>
    <td valign="top">
      <h3>🛡️ Employee Management</h3>
      <ul>
        <li>Administrator and cashier roles</li>
        <li>Employee account creation</li>
        <li>Role-based access control</li>
        <li>Password management</li>
        <li>Protected application routes</li>
      </ul>
    </td>
  </tr>

  <tr>
    <td valign="top">
      <h3>💾 Backup & Recovery</h3>
      <ul>
        <li>SQLite database backups</li>
        <li>Timestamped backup files</li>
        <li>Database integrity verification</li>
        <li>Database restoration</li>
        <li>Emergency recovery backups</li>
      </ul>
    </td>
    <td valign="top">
      <h3>⚙️ System Configuration</h3>
      <ul>
        <li>Custom supermarket information</li>
        <li>Configurable receipt footer</li>
        <li>Dynamic store settings</li>
        <li>Professional error pages</li>
        <li>Custom Zarvex brand identity</li>
      </ul>
    </td>
  </tr>
</table>

---

## 🧰 Technology Stack

<div align="center">

<img src="https://skillicons.dev/icons?i=python,flask,sqlite,html,css,git,github,vscode&perline=8">

</div>

<br>

| Technology | Purpose |
|---|---|
| Python | Core application logic |
| Flask | Web application framework |
| SQLite | Relational database |
| HTML5 | Application structure |
| CSS3 | User interface and styling |
| Jinja2 | Dynamic HTML templates |
| Werkzeug | Password hashing |
| Git | Version control |
| GitHub | Source code management |
| VS Code | Development environment |

---

## 🏗 System Architecture

```mermaid
flowchart TD

    U["👤 Administrator / Cashier"]
    UI["🖥️ HTML + CSS Interface"]
    F["⚙️ Flask Application"]
    AUTH["🔐 Authentication & Authorization"]

    U --> UI
    UI --> F
    F --> AUTH

    AUTH --> POS["🛒 POS Billing"]
    AUTH --> INV["📦 Inventory"]
    AUTH --> CRM["👥 Customers"]
    AUTH --> SUP["🚚 Suppliers"]
    AUTH --> REP["📊 Reports"]
    AUTH --> EMP["👤 Employees"]
    AUTH --> SET["⚙️ Settings"]

    POS --> DB[("SQLite Database")]
    INV --> DB
    CRM --> DB
    SUP --> DB
    REP --> DB
    EMP --> DB
    SET --> DB

    DB --> BACKUP["💾 Backup & Recovery"]

    style F fill:#16a34a,color:#ffffff,stroke:#15803d
    style DB fill:#0f172a,color:#ffffff,stroke:#22c55e
    style AUTH fill:#15803d,color:#ffffff
    style BACKUP fill:#16a34a,color:#ffffff
```

The application follows a modular architecture,
separating the user interface, business logic,
authentication and database operations.

---

## 🗃️ Database Structure

The system uses a relational SQLite database with
the following core tables:

| Table | Responsibility |
|---|---|
| `users` | Employee accounts and roles |
| `categories` | Product categories |
| `products` | Product and inventory information |
| `customers` | Customer records |
| `suppliers` | Supplier records |
| `sales` | Sales transactions |
| `sale_items` | Individual transaction items |
| `stock_movements` | Inventory movement history |
| `settings` | Store configuration |
| `checkout_tokens` | Duplicate checkout protection |

### Database Design

```mermaid
erDiagram

    USERS ||--o{ SALES : processes
    CUSTOMERS o|--o{ SALES : purchases
    CATEGORIES o|--o{ PRODUCTS : groups
    SUPPLIERS o|--o{ PRODUCTS : supplies
    SALES ||--o{ SALE_ITEMS : contains
    PRODUCTS ||--o{ SALE_ITEMS : includes
    PRODUCTS ||--o{ STOCK_MOVEMENTS : tracks
```

---

## 📂 Project Structure

```text
Zarvex-POS/
│
├── app.py
├── database.py
├── billing.py
├── customers.py
├── suppliers.py
├── reports.py
├── employees.py
├── settings.py
│
├── backup_database.py
├── restore_database.py
├── test_system.py
│
├── templates/
│   ├── base.html
│   ├── login.html
│   ├── dashboard.html
│   ├── pos.html
│   ├── products.html
│   ├── inventory.html
│   ├── customers.html
│   ├── suppliers.html
│   ├── reports.html
│   ├── employees.html
│   ├── settings.html
│   ├── receipt.html
│   └── error.html
│
├── static/
│   ├── css/
│   └── images/
│       └── branding/
│           ├── banner.svg
│           ├── favicon.svg
│           ├── logo.svg
│           └── logo-mark.svg
│
├── requirements.txt
├── .gitignore
└── README.md
```

The local database, secret key, virtual environment
and private backups are excluded from version control.

---

## 🔐 Security Features

Zarvex POS includes several application-level
security mechanisms:

- Password hashing using Werkzeug
- Session-based authentication
- Administrator and cashier permissions
- Protected application routes
- CSRF protection for POST requests
- Session expiration
- Password-change session invalidation
- Server-side input validation
- Parameterized SQL queries
- Database foreign key enforcement
- Transaction-based checkout operations
- Duplicate checkout protection
- Custom HTTP error pages

These controls provide a foundation for application
security. Additional security hardening is required
before production deployment.

---

## 👥 User Roles

| Permission | Administrator | Cashier |
|---|:---:|:---:|
| Dashboard | ✅ | ❌ |
| POS billing | ✅ | ✅ |
| Sales history | All sales | Own sales |
| Print receipts | All sales | Own sales |
| Product management | ✅ | ❌ |
| Inventory management | ✅ | ❌ |
| Customer management | ✅ | ❌ |
| Supplier management | ✅ | ❌ |
| Business reports | ✅ | ❌ |
| Employee management | ✅ | ❌ |
| System settings | ✅ | ❌ |

---

## 🚀 Getting Started

### Prerequisites

- Python 3
- Git
- A modern web browser
- VS Code or another code editor

### 1. Clone the repository

```bash
git clone https://github.com/abdurrahman-44/Zarvex-POS.git
cd Zarvex-POS
```

### 2. Create a virtual environment

```bash
python -m venv venv
```

### 3. Activate the environment

**Windows PowerShell**

```powershell
.\venv\Scripts\Activate.ps1
```

**Linux / macOS**

```bash
source venv/bin/activate
```

### 4. Install dependencies

```bash
python -m pip install -r requirements.txt
```

### 5. Initialize the application

```bash
python app.py
```

The application initializes the database and generates
a local application secret key when required.

### 6. Open the application

```text
http://127.0.0.1:5000
```

> **Account setup:** A secure first-administrator
> setup utility is planned for public distribution.
> Existing development credentials and private
> databases are intentionally not included in this
> repository. Fresh installations currently require
> an administrator account to be provisioned before
> login is possible.

---

## 🖼 Screenshots

Application screenshots will be added using
demonstration data.

Planned showcase:

| Module | Description |
|---|---|
| Login | Secure employee portal |
| Dashboard | Business performance overview |
| POS | Product billing and checkout |
| Inventory | Product and stock management |
| Reports | Sales and profit analytics |
| Customers | Customer profiles |
| Suppliers | Supplier information |
| Receipts | Printable transaction receipts |
| Settings | Store configuration |

<!--
Add screenshots after capturing them.

Example:

<div align="center">
  <img src="screenshots/dashboard.png" width="100%">
  <p>Business Dashboard</p>
</div>
-->

---

## 🧪 System Testing

Zarvex POS includes automated tests covering
application behavior and database integrity.

Run the test suite:

```bash
python test_system.py
```

### Verified During Development

| Test Category | Result |
|---|:---:|
| Flask application tests | 12/12 Passed |
| Overall system test suite | 8/8 Passed |
| Database integrity | Passed |
| Foreign key validation | Passed |
| Stock validation | Passed |
| Administrator access | Passed |
| Cashier restrictions | Passed |
| Protected routes | Passed |
| Error handling | Passed |

The overall suite includes the Flask application
test suite. These results reflect development testing,
not a production security certification.

---

## 💾 Database Backup & Recovery

### Create a backup

```bash
python backup_database.py
```

Backups are stored locally inside:

```text
backups/
```

Example backup filename:

```text
zarvex_backup_YYYYMMDD_HHMMSS.db
```

### Restore a backup

Stop the running Flask application before restoring.

```bash
python restore_database.py
```

Select a verified backup and follow the confirmation
instructions displayed in the terminal.

---

## 🛠 Development Journey

Zarvex POS was developed through a structured,
step-by-step development process.

```mermaid
flowchart LR

    A["01<br>Foundation"] -->
    B["02<br>Database"] -->
    C["03<br>Authentication"] -->
    D["04<br>Management"] -->
    E["05<br>Inventory"]

    E --> F["06<br>POS Billing"]
    F --> G["07<br>Contacts"]
    G --> H["08<br>Analytics"]
    H --> I["09<br>Administration"]
    I --> J["10<br>Testing & Branding"]

    style A fill:#16a34a,color:#ffffff
    style J fill:#16a34a,color:#ffffff
```

---

## 🔮 Future Roadmap

Potential enhancements for future versions:

- [ ] Secure first-administrator setup
- [ ] Advanced analytics dashboard
- [ ] Barcode label generation
- [ ] Multi-branch management
- [ ] Employee activity audit logs
- [ ] Customer loyalty program
- [ ] Purchase order management
- [ ] Dark mode
- [ ] Cloud database integration
- [ ] Online payment gateway integration
- [ ] AI-powered sales forecasting
- [ ] Intelligent stock recommendations
- [ ] Production deployment configuration

---

## ⚠️ Current Limitations

Zarvex POS is a learning-oriented software project
and a foundation for further retail system development.

- Designed primarily for local development.
- Card payments are recorded manually.
- No integrated payment processing gateway.
- Gross profit does not include all operating expenses.
- Additional security, scalability and deployment
  testing are required for commercial production use.

---

## 🤝 Contributing

Suggestions, bug reports and constructive feedback
are welcome through GitHub Issues.

If you discover a security vulnerability, avoid
publishing sensitive details in a public issue.

---

## 👨‍💻 Developer

<div align="center">

  <img src="https://github.com/abdurrahman-44.png" width="120" alt="Developer Profile">

  <h2>Abdurrahman Zarook</h2>

  <p>
    Software Engineering & Artificial Intelligence Student
  </p>

  <p>
    Passionate about software development,
    artificial intelligence and building practical
    technology solutions.
  </p>

  <a href="https://github.com/abdurrahman-44">
    <img src="https://img.shields.io/badge/GitHub-abdurrahman--44-181717?style=for-the-badge&logo=github&logoColor=white">
  </a>

  <br><br>

  <img src="https://skillicons.dev/icons?i=python,js,ts,react,flask,fastapi,nodejs,git,github">

</div>

---

<div align="center">

  <img src="static/images/branding/logo-mark.svg" width="65" alt="Zarvex Logo">

  <h2>ZARVEX POS</h2>

  <p><strong>Built for Smarter Business.</strong></p>

  <img src="https://img.shields.io/github/last-commit/abdurrahman-44/Zarvex-POS?style=flat-square&color=16a34a">

  <img src="https://img.shields.io/github/repo-size/abdurrahman-44/Zarvex-POS?style=flat-square&color=16a34a">

  <br><br>

  <p>
    ⭐ If you find this project interesting,
    consider giving it a star!
  </p>

  <sub>
    Designed & Developed by Abdurrahman Zarook • 2026
  </sub>

  <br><br>

  <img src="https://capsule-render.vercel.app/api?type=waving&color=0:0f172a,100:16a34a&height=100&section=footer" width="100%">

</div>
