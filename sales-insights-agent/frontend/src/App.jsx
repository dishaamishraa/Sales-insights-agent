import { useState } from "react";
import { Bar } from "react-chartjs-2";
import {
  Chart as ChartJS, CategoryScale, LinearScale, BarElement, Tooltip, Title,
} from "chart.js";

ChartJS.register(CategoryScale, LinearScale, BarElement, Tooltip, Title);

const EXAMPLES = [
  "Which product had the highest sales?",
  "Total sales by region",
  "Purchase cost by supplier",
  "Monthly sales in 2025",
];

export default function App() {
  const [question, setQuestion] = useState("");
  const [loading, setLoading] = useState(false);
  const [result, setResult] = useState(null);
  const [error, setError] = useState("");

  async function ask(q) {
    const text = (q ?? question).trim();
    if (!text) return;
    setQuestion(text);
    setLoading(true);
    setError("");
    setResult(null);
    try {
      const res = await fetch("http://localhost:5000/api/ask", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ question: text }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.error || "Request failed");
      setResult(data);
    } catch (e) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  const chart = result?.chart;

  return (
    <main className="page">
      <h1>Sales Insights</h1>
      <p className="sub">Ask a question about sales orders and purchase orders.</p>

      <div className="ask">
        <input
          value={question}
          onChange={(e) => setQuestion(e.target.value)}
          onKeyDown={(e) => e.key === "Enter" && ask()}
          placeholder="e.g. Which region had the most sales?"
        />
        <button onClick={() => ask()} disabled={loading}>
          {loading ? "Thinking…" : "Ask"}
        </button>
      </div>

      <div className="examples">
        {EXAMPLES.map((ex) => (
          <button key={ex} className="chip" onClick={() => ask(ex)}>{ex}</button>
        ))}
      </div>

      {error && <p className="error">{error}</p>}

      {result && (
        <section className="answer">
          <p className="summary">{result.summary}</p>

          {chart && (
            <div className="chart">
              <Bar
                data={{
                  labels: chart.labels,
                  datasets: [{ data: chart.values, backgroundColor: "#2f6f6a", borderRadius: 3 }],
                }}
                options={{
                  responsive: true,
                  plugins: {
                    legend: { display: false },
                    title: { display: true, text: chart.title },
                  },
                }}
              />
            </div>
          )}

          {result.sql && (
            <details>
              <summary>SQL used</summary>
              <pre>{result.sql}</pre>
            </details>
          )}
        </section>
      )}
    </main>
  );
}
