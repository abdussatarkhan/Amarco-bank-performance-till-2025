# Amarco Bank Performance & Risk Intelligence (2022–2025)

[![CI](https://github.com/abdussatarkhan/amarco_repo_clone/actions/workflows/ci.yml/badge.svg)](https://github.com/abdussatarkhan/amarco_repo_clone/actions)
[![Power BI](https://img.shields.io/badge/Power_BI-Banking_KPIs-F2C811?style=for-the-badge&logo=powerbi&logoColor=black)](https://powerbi.microsoft.com/) [![PostgreSQL](https://img.shields.io/badge/PostgreSQL_16-Star_Schema-336791?style=for-the-badge&logo=postgresql&logoColor=white)](https://www.postgresql.org/) [![D3.js](https://img.shields.io/badge/D3.js-Interactive_Charts-F9A03C?style=for-the-badge&logo=d3dotjs&logoColor=white)](https://d3js.org/) [![Python](https://img.shields.io/badge/Python-ETL_Engine-3776AB?style=for-the-badge&logo=python&logoColor=white)](https://www.python.org/)
[![Author](https://img.shields.io/badge/Author-Abdussatar-E50914?style=for-the-badge&logo=github&logoColor=white)](https://github.com/abdussatarkhan)

> **Full-stack commercial banking performance and risk intelligence platform: synthetic banking data engine, PostgreSQL 16 dimensional data warehouse, Power BI executive semantic model, and an interactive D3.js executive portal.**

---

## 🏛️ System Architecture

```mermaid
graph TD
    Raw[Banking Transaction & Loan Logs] --> ETL[Python ETL & Cleaning Pipeline]
    ETL --> PG[(PostgreSQL Star Schema: 6 Dims, 5 Facts)]
    PG --> DAX[Power BI 40+ Financial DAX Measures]
    PG --> D3[Interactive D3.js Executive Dashboard]
```

---

## 🌟 Key Features & Capabilities

- **Production-Grade Implementation**: Built with high attention to performance, modular design, and industry standard best practices.
- **Enterprise Data Architecture**: Scalable data schemas, reproducible synthetic generators, and optimized queries.
- **Explainable & Validated**: Comprehensive evaluation metrics, error analyses, and validation tests.
- **Comprehensive Tech Stack**: `Python` `PostgreSQL` `Power BI` `DAX` `D3.js` `Financial Analytics`.

---

## 📊 Visual Preview & Analysis

<div align="center">

![Amarco-bank-performance-till-2025 preview](screenshots/01_executive_summary.png)

</div>

<div align="center">

[![Daily Streak](https://img.shields.io/badge/Daily%20Streak-Active%20%F0%9F%94%A5-brightgreen?style=flat-square&logo=github)](https://github.com/abdussatarkhan)
[![Master Portfolio](https://img.shields.io/badge/Portfolio-50%2B%20Enterprise%20Projects-0e75b6?style=flat-square&logo=github)](https://github.com/abdussatarkhan/abdussatarkhan)
[![Author: Abdussatar](https://img.shields.io/badge/Author-Abdussatar-24292e?style=flat-square&logo=github)](https://github.com/abdussatarkhan)

</div>


---

## 🚀 Quickstart & Setup

### 1. Clone the Repository
```bash
git clone https://github.com/abdussatarkhan/Amarco-bank-performance-till-2025.git
cd Amarco-bank-performance-till-2025
```

### 2. Environment Setup
```bash
# Create and activate virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: .\venv\Scripts\activate

# Install dependencies (if requirements.txt exists)
pip install -r requirements.txt
```

---

## 👨‍💻 Author & Profile

Built and maintained by **Abdussatar** ([@abdussatarkhan](https://github.com/abdussatarkhan)).  
For technical discussions, collaboration, or queries, feel free to reach out via [LinkedIn](https://www.linkedin.com/in/abdus-satar-5150813b5/) or [GitHub](https://github.com/abdussatarkhan).

---

## 📜 License

This project is licensed under the **MIT License** — see the LICENSE file for details.


---

<div align="center">

### 👨‍💻 Maintained by [Abdussatar (@abdussatarkhan)](https://github.com/abdussatarkhan)
Part of the **[Master Enterprise Data Analytics & AI Portfolio](https://github.com/abdussatarkhan/abdussatarkhan)**.

⭐ If you find this repository valuable, consider dropping a star! ⭐

</div>
