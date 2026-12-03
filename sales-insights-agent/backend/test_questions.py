"""Accuracy test: compare the agent's answer against hand-written 'golden' SQL."""
from agent import ask
from sql_guard import run_readonly

CASES = [
    ("Which product had the highest sales?",
     "SELECT p.name, SUM(s.total_amount) v FROM sales_orders s JOIN products p USING(product_id) WHERE s.status!='Cancelled' GROUP BY p.name ORDER BY v DESC LIMIT 1"),
    ("Total purchase cost by supplier",
     "SELECT sp.name, SUM(po.total_cost) FROM purchase_orders po JOIN suppliers sp USING(supplier_id) WHERE po.status!='Cancelled' GROUP BY sp.name"),
    ("Sales by region",
     "SELECT c.region, SUM(s.total_amount) FROM sales_orders s JOIN customers c USING(customer_id) WHERE s.status!='Cancelled' GROUP BY c.region"),
    ("How many pending purchase orders are there?",
     "SELECT COUNT(*) FROM purchase_orders WHERE status='Pending'"),
]

def norm(rows):  # compare numbers only, rounded, order-insensitive
    return sorted(round(float(x), 2) for r in rows for x in r if isinstance(x, (int, float)))

passed = 0
for q, golden in CASES:
    out = ask(q)
    expected = norm(run_readonly(golden)[1])
    got = norm(out["rows"])
    ok = got == expected
    passed += ok
    print(("PASS" if ok else "FAIL"), "-", q)
print(f"\n{passed}/{len(CASES)} correct")
