"""The agent: question -> (loop: write SQL, run it, fix errors) -> summary + chart spec."""
import json, os
import anthropic
from sql_guard import run_readonly, UnsafeSQL

MODEL = os.getenv("MODEL", "claude-sonnet-5-5")
MAX_STEPS = 6
client = anthropic.Anthropic()  # reads ANTHROPIC_API_KEY from environment

SCHEMA = """
products(product_id, name, category, unit_price)
customers(customer_id, name, region)
suppliers(supplier_id, name, country)
sales_orders(so_id, customer_id, product_id, quantity, order_date 'YYYY-MM-DD', total_amount, status)  -- status: Delivered/Shipped/Cancelled
purchase_orders(po_id, supplier_id, product_id, quantity, order_date 'YYYY-MM-DD', total_cost, status) -- status: Received/Pending/Cancelled
"""

SYSTEM = f"""You are a sales analytics assistant. Database is SQLite with this schema:
{SCHEMA}
Rules:
- Answer by calling run_query with a single SELECT statement. If it errors, read the error and fix the SQL.
- Exclude Cancelled orders unless the user asks about them.
- Name result columns clearly (e.g. product, total_sales). For charts return exactly two columns: a label and a number.
- When you have the data, call finish with a 1-3 sentence summary based ONLY on the query result.
- If the question cannot be answered from this schema, call finish with chart=null and say so."""

TOOLS = [
    {"name": "run_query", "description": "Run one read-only SELECT query on the sales database.",
     "input_schema": {"type": "object", "properties": {"sql": {"type": "string"}}, "required": ["sql"]}},
    {"name": "finish", "description": "Give the final answer to the user.",
     "input_schema": {"type": "object", "properties": {
         "summary": {"type": "string"},
         "chart": {"type": ["object", "null"], "description": "Bar chart of the LAST successful query, or null.",
                   "properties": {"title": {"type": "string"}, "label_column": {"type": "string"},
                                  "value_column": {"type": "string"}}}},
      "required": ["summary"]}},
]

def ask(question: str) -> dict:
    messages = [{"role": "user", "content": question}]
    last = None          # (columns, rows) of last successful query
    sql_used = None
    for _ in range(MAX_STEPS):
        resp = client.messages.create(model=MODEL, max_tokens=1000, system=SYSTEM,
                                      tools=TOOLS, messages=messages)
        messages.append({"role": "assistant", "content": resp.content})
        results = []
        for block in resp.content:
            if block.type != "tool_use":
                continue
            if block.name == "finish":
                chart = None
                spec = block.input.get("chart")
                if spec and last and {spec.get("label_column"), spec.get("value_column")} <= set(last[0]):
                    li, vi = last[0].index(spec["label_column"]), last[0].index(spec["value_column"])
                    chart = {"title": spec.get("title", ""),
                             "labels": [str(r[li]) for r in last[1]],
                             "values": [r[vi] for r in last[1]]}
                return {"summary": block.input["summary"], "chart": chart, "sql": sql_used,
                        "columns": last[0] if last else [], "rows": last[1][:50] if last else []}
            # run_query
            sql = block.input.get("sql", "")
            try:
                cols, rows = run_readonly(sql)
                last, sql_used = (cols, rows), sql
                payload = json.dumps({"columns": cols, "rows": rows[:50], "row_count": len(rows)})
            except UnsafeSQL as e:
                payload = f"REJECTED by safety check: {e}"
            except Exception as e:
                payload = f"SQL ERROR: {e}"      # model reads this and fixes its query
            results.append({"type": "tool_result", "tool_use_id": block.id, "content": payload})
        if not results:   # model replied with plain text and no tool call
            text = "".join(b.text for b in resp.content if b.type == "text")
            return {"summary": text, "chart": None, "sql": sql_used, "columns": [], "rows": []}
        messages.append({"role": "user", "content": results})
    return {"summary": "I couldn't get a reliable answer. Try rephrasing the question.",
            "chart": None, "sql": sql_used, "columns": [], "rows": []}
