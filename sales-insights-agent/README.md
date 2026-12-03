# Sales Insights Agent

Uses Google Gemini (free tier). `backend/agent_anthropic.py` is the same agent written for the Claude API, kept for comparison.

Ask plain-English questions about sales orders and purchase orders. The agent writes read-only SQL,
runs it, fixes its own errors, and returns a short summary plus a bar chart.

## Run it
**Backend**
```
cd backend
pip install -r requirements.txt
export GEMINI_API_KEY=your_key         # Windows PowerShell: $env:GEMINI_API_KEY="your_key"
python seed_db.py                      # creates sales.db with fake data
python server.py                       # http://localhost:5000
```
**Frontend** (new terminal)
```
cd frontend
npm install
npm run dev                            # http://localhost:5173
```
**Accuracy test**: `cd backend && python test_questions.py`

## How it is safe
1. `sql_guard.validate`: single statement, must start with SELECT/WITH, forbidden keywords blocked
2. Row limit: every query is wrapped in `LIMIT 200`
3. DB connection opened read-only (`mode=ro`), so even a bypass cannot write
4. SQL errors go back to the model so it can correct itself (max 6 steps)
![Demo](docs/screenshot.png)