"""The agent (Gemini version, free tier):
question -> loop (write SQL, run it, fix errors) -> summary + chart spec."""
import os, time
from google import genai
from google.genai import types
from sql_guard import run_readonly, UnsafeSQL

MODEL = os.getenv("MODEL", "gemini-3.5-flash")   # change via MODEL env var if this name is unavailable
MAX_STEPS = 6
client = genai.Client()  # reads GEMINI_API_KEY from the environment

SCHEMA = """
products(product_id, name, category, unit_price)
customers(customer_id, name, region)
suppliers(supplier_id, name, country)
sales_orders(so_id, customer_id, product_id, quantity, order_date 'YYYY-MM-DD', total_amount, status)  -- status: Delivered/Shipped/Cancelled
purchase_orders(po_id, supplier_id, product_id, quantity, order_date 'YYYY-MM-DD', total_cost, status) -- status: Received/Pending/Cancelled
"""

SYSTEM = f"""You are a sales analytics assistant. The database is SQLite with this schema:
{SCHEMA}
Rules:
- Answer by calling run_query with a single SELECT statement. If it returns an error, read the error and fix the SQL.
- Exclude Cancelled orders unless the user asks about them.
- Name result columns clearly (e.g. product, total_sales). For charts, return exactly two columns: a label and a number.
- When you have the data, call finish with a 1-3 sentence summary based ONLY on the query result.
- If the question cannot be answered from this schema, call finish with no chart columns and say so."""

RUN_QUERY = {
    "name": "run_query",
    "description": "Run one read-only SELECT query on the sales database.",
    "parameters": {"type": "object",
                   "properties": {"sql": {"type": "string", "description": "A single SELECT statement"}},
                   "required": ["sql"]},
}
FINISH = {
    "name": "finish",
    "description": "Give the final answer. Chart columns must come from the LAST successful query.",
    "parameters": {"type": "object",
                   "properties": {
                       "summary": {"type": "string"},
                       "chart_title": {"type": "string"},
                       "label_column": {"type": "string", "description": "Column for bar labels (omit if no chart)"},
                       "value_column": {"type": "string", "description": "Numeric column for bar heights (omit if no chart)"}},
                   "required": ["summary"]},
}

CONFIG = types.GenerateContentConfig(
    system_instruction=SYSTEM,
    tools=[types.Tool(function_declarations=[RUN_QUERY, FINISH])],
    automatic_function_calling=types.AutomaticFunctionCallingConfig(disable=True),  # we run the loop ourselves
)

def call_model(contents):
    """Calls Gemini; retries on free-tier rate limits (per-minute caps)."""
    for attempt in range(3):
        try:
            return client.models.generate_content(model=MODEL, contents=contents, config=CONFIG)
        except Exception as e:
            if ("429" in str(e) or "RESOURCE_EXHAUSTED" in str(e)) and attempt < 2:
                time.sleep(20)
                continue
            raise

def ask(question: str) -> dict:
    contents = [types.Content(role="user", parts=[types.Part(text=question)])]
    last = None        # (columns, rows) of the last successful query
    sql_used = None
    for _ in range(MAX_STEPS):
        resp = call_model(contents)
        model_content = resp.candidates[0].content
        contents.append(model_content)                      # keep the model's turn in the history
        calls = [p.function_call for p in (model_content.parts or []) if p.function_call]

        if not calls:   # model answered in plain text, no tool call
            text = "".join(p.text or "" for p in (model_content.parts or []))
            return {"summary": text or "No answer returned.", "chart": None,
                    "sql": sql_used, "columns": [], "rows": []}

        responses = []
        for fc in calls:
            args = dict(fc.args or {})
            if fc.name == "finish":
                chart = None
                lc, vc = args.get("label_column"), args.get("value_column")
                if lc and vc and last and lc in last[0] and vc in last[0]:
                    li, vi = last[0].index(lc), last[0].index(vc)
                    chart = {"title": args.get("chart_title", ""),
                             "labels": [str(r[li]) for r in last[1]],
                             "values": [r[vi] for r in last[1]]}
                return {"summary": args.get("summary", ""), "chart": chart, "sql": sql_used,
                        "columns": last[0] if last else [], "rows": last[1][:50] if last else []}

            # run_query
            try:
                cols, rows = run_readonly(args.get("sql", ""))
                last, sql_used = (cols, rows), args.get("sql", "")
                result = {"columns": cols, "rows": rows[:50], "row_count": len(rows)}
            except UnsafeSQL as e:
                result = {"error": f"REJECTED by safety check: {e}"}
            except Exception as e:
                result = {"error": f"SQL ERROR: {e}"}        # the model reads this and fixes its query
            responses.append(types.Part.from_function_response(name=fc.name, response=result))

        contents.append(types.Content(role="user", parts=responses))

    return {"summary": "I couldn't get a reliable answer. Try rephrasing the question.",
            "chart": None, "sql": sql_used, "columns": [], "rows": []}
