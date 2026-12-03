"""Creates sales.db with fake sales-order and purchase-order data."""
import random, sqlite3
from datetime import date, timedelta

random.seed(42)
conn = sqlite3.connect("sales.db")
c = conn.cursor()
c.executescript("""
DROP TABLE IF EXISTS purchase_orders; DROP TABLE IF EXISTS sales_orders;
DROP TABLE IF EXISTS suppliers; DROP TABLE IF EXISTS customers; DROP TABLE IF EXISTS products;
CREATE TABLE products (product_id INTEGER PRIMARY KEY, name TEXT, category TEXT, unit_price REAL);
CREATE TABLE customers (customer_id INTEGER PRIMARY KEY, name TEXT, region TEXT);
CREATE TABLE suppliers (supplier_id INTEGER PRIMARY KEY, name TEXT, country TEXT);
CREATE TABLE sales_orders (so_id INTEGER PRIMARY KEY, customer_id INT, product_id INT,
  quantity INT, order_date TEXT, total_amount REAL, status TEXT);
CREATE TABLE purchase_orders (po_id INTEGER PRIMARY KEY, supplier_id INT, product_id INT,
  quantity INT, order_date TEXT, total_cost REAL, status TEXT);
""")

products = [("Laptop","Electronics",800),("Phone","Electronics",500),("Headphones","Electronics",90),
            ("Office Chair","Furniture",150),("Desk","Furniture",250),("Notebook","Stationery",3),
            ("Pen Pack","Stationery",5),("Monitor","Electronics",220)]
c.executemany("INSERT INTO products(name,category,unit_price) VALUES (?,?,?)", products)
regions = ["North","South","East","West"]
c.executemany("INSERT INTO customers(name,region) VALUES (?,?)",
              [(f"Customer {i}", random.choice(regions)) for i in range(1, 31)])
c.executemany("INSERT INTO suppliers(name,country) VALUES (?,?)",
              [("Acme Supply","India"),("GlobalParts","China"),("EuroTrade","Germany"),("PrimeSource","USA")])

def rand_date():
    return (date(2025, 1, 1) + timedelta(days=random.randint(0, 700))).isoformat()

for _ in range(600):
    pid = random.randint(1, len(products)); qty = random.randint(1, 20)
    c.execute("INSERT INTO sales_orders(customer_id,product_id,quantity,order_date,total_amount,status) VALUES (?,?,?,?,?,?)",
              (random.randint(1,30), pid, qty, rand_date(), qty*products[pid-1][2],
               random.choice(["Delivered","Delivered","Shipped","Cancelled"])))
for _ in range(250):
    pid = random.randint(1, len(products)); qty = random.randint(10, 100)
    c.execute("INSERT INTO purchase_orders(supplier_id,product_id,quantity,order_date,total_cost,status) VALUES (?,?,?,?,?,?)",
              (random.randint(1,4), pid, qty, rand_date(), qty*products[pid-1][2]*0.6,
               random.choice(["Received","Received","Pending","Cancelled"])))
conn.commit(); conn.close()
print("sales.db created")
