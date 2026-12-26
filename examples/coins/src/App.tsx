import { useEffect, useState, type FormEvent } from "react";
import * as api from "./client/apiClient";
import { onPage, pages } from "./shell";

type Expense = { id: number; label: string; cents: number };

const money = new Intl.NumberFormat(undefined, { style: "currency", currency: "EUR" });

export default function App() {
  const [page, setPage] = useState("home");
  const [total, setTotal] = useState(0);
  const [expenses, setExpenses] = useState<Expense[]>([]);
  const [label, setLabel] = useState("");
  const [amount, setAmount] = useState("");
  const [message, setMessage] = useState("");

  async function refresh() {
    const month = await api.month();
    setTotal(month.total);
    setExpenses(month.expenses);
  }

  useEffect(() => onPage(setPage), []);
  useEffect(() => void refresh(), []);

  async function add(e: FormEvent) {
    e.preventDefault();
    const cents = Math.round(Number(amount.replace(",", ".")) * 100);
    try {
      await api.spend({ label: label.trim(), cents });
    } catch {
      return setMessage("Write what you bought, and an amount.");
    }
    setLabel("");
    setAmount("");
    setMessage("");
    refresh();
  }

  async function remove(id: number) {
    await api.forget({ id });
    refresh();
  }

  return (
    <div className="app">
      <nav>
        {pages.map((p) => (
          <a key={p.id} href={`#/${p.id}`} aria-current={page === p.id ? "page" : undefined}>
            <i className={`icon ${p.id}`} />
            {p.title}
          </a>
        ))}
      </nav>

      {page === "home" && (
        <main>
          <h1>{money.format(total / 100)}</h1>
          {expenses.length === 0 && <p className="empty">Nothing spent this month.</p>}
          <ul className="list">
            {expenses.map((expense) => (
              <li key={expense.id}>
                <span>{expense.label}</span>
                <span className="quiet">{money.format(expense.cents / 100)}</span>
                <button className="remove" aria-label={`Remove ${expense.label}`} onClick={() => remove(expense.id)} />
              </li>
            ))}
          </ul>
          <p role="status">{message}</p>
          <form className="composer" onSubmit={add}>
            <input value={label} onChange={(e) => setLabel(e.target.value)} placeholder="Coffee" aria-label="What" />
            <input value={amount} onChange={(e) => setAmount(e.target.value)} placeholder="2.50" aria-label="Amount" inputMode="decimal" />
            <button>Add</button>
          </form>
        </main>
      )}

      {page === "settings" && (
        <main>
          <h1>Export</h1>
          <button onClick={async () => setMessage(`Saved: ${await api.saveFile()}`)}>Make a file for Excel</button>
          <p role="status">{message}</p>
        </main>
      )}
    </div>
  );
}
