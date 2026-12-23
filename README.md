# E-Commerce Management System — Streamlit + MySQL

## What this project includes
- MySQL connection test
- Dashboard with customer, product, order and category counts
- Revenue and chart summaries
- Generic CRUD (Create, Read, Update, Delete) screens for all 10 tables:
  customers, categories, suppliers, products, coupons, orders, order_items,
  payments, shipments and reviews
- Foreign-key dropdowns populated from the referenced MySQL tables
- Parameterized SQL statements

## 1. Requirements
- Python 3.10 or newer
- MySQL Server running
- Database `ecommerce_db` created
- All 10 tables created and sample records inserted using the provided SQL script

## 2. Open the project folder
Open this folder in VS Code:
`ecommerce_streamlit_app`

## 3. Create and activate a virtual environment

Windows PowerShell:
```powershell
python -m venv venv
.\venv\Scripts\Activate.ps1
```

If PowerShell blocks activation, use Command Prompt:
```cmd
venv\Scripts\activate.bat
```

## 4. Install packages
```bash
pip install -r requirements.txt
```

## 5. Configure MySQL credentials
1. Copy `.env.example` and rename the copy to `.env`.
2. Open `.env`.
3. Enter the MySQL username and password used on your computer.
4. Keep `DB_NAME=ecommerce_db`.

Example:
```env
DB_HOST=localhost
DB_PORT=3306
DB_USER=root
DB_PASSWORD=your_actual_mysql_password
DB_NAME=ecommerce_db
```

Do not share your real `.env` file or upload it to GitHub.

## 6. Create the database
Run the supplied `ecommerce_db_10_tables_25_rows.sql` script in MySQL Workbench.
If the SQL file is in another folder, open it in Workbench and click the lightning-bolt Execute button.
Check:
```sql
USE ecommerce_db;
SHOW TABLES;
SELECT COUNT(*) FROM customers;
```
Repeat `SELECT COUNT(*)` for the other nine tables. Each should return 25.

## 7. Run Streamlit
From the project folder:
```bash
streamlit run app.py
```
Streamlit will show a local URL, normally:
`http://localhost:8501`

Open that URL in your browser.

## 8. Suggested test sequence
1. Open Dashboard and verify the MySQL connection message.
2. Open Customers and view the 25 records.
3. Open Products and add one test product.
4. Update the test product.
5. Delete the test product.
6. Open Orders and check the customer and coupon dropdowns.
7. Open Order Items and check order and product dropdowns.

## Troubleshooting
- **Access denied:** Check `DB_USER` and `DB_PASSWORD` in `.env`.
- **Unknown database:** Run the SQL script and confirm `ecommerce_db` exists.
- **Can't connect / connection refused:** Start the MySQL80 service in Windows Services or start MySQL Server from MySQL Workbench/Installer.
- **No values in a foreign-key dropdown:** Insert records into the parent table first.
- **Cannot delete a record:** A child table may reference it through a foreign key. Delete the related child record first.
- **Module not found:** Activate the virtual environment and run `pip install -r requirements.txt` again.

## Notes
- This is a student learning project. It uses a generic CRUD interface to manage all ten tables.
- Create parent records before child records: customers, categories, suppliers and coupons before dependent records.
- The app does not automatically create the database or tables. Create them with the SQL script first.
- Use a test database while learning. Do not test delete operations on important production data.
