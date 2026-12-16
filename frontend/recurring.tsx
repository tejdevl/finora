import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import { ArrowRight, Bell, CalendarDays, Plus, Repeat } from "lucide-react";
import { call } from "./api";
import { money } from "./format";
import "./recurring.css";

type Receipt = {
  id: number;
  date: string;
  description: string;
  amount: string;
};
type Payment = { due: string; status: string; amount: string };
type Plan = {
  name: string;
  merchant: string;
  category: string;
  account: number | null;
  frequency: string;
  days: number | null;
  amount: string;
  low: string | null;
  high: string | null;
  due: string;
  reminder: boolean;
  notes: string;
};
type Candidate = Plan & {
  key: string;
  confidence: number;
  matches: Receipt[];
  reason: string;
  increase: boolean;
};
type Bill = Plan & {
  id: number;
  version: number;
  status: string;
  history: (Receipt & Payment)[];
  pending: Payment[];
  duplicate: boolean;
  increase: boolean;
};
type Data = {
  today: string;
  categories: string[];
  frequencies: string[];
  accounts: { id: number; alias: string }[];
  items: Bill[];
  candidates: Candidate[];
  monthly: string;
  annual: string;
  week: string;
  month: string;
  income: string;
  above_income: boolean;
  incomplete: boolean;
  budgets: { category: string; limit: string; amount: string; over: boolean }[];
};
type Edit = { bill?: Bill; candidate?: Candidate };
type Save = (body: object) => void;
const display = (d: string) =>
  new Date(d + "T12:00:00").toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });
const cadence = (p: Plan) =>
  p.days ? "Every " + p.days + " days" : p.frequency;
function Evidence({ rows }: { rows: Receipt[] }) {
  return (
    <details>
      <summary>Matched debits ({rows.length})</summary>
      {rows.map((r) => (
        <div className="bill-line" key={r.id}>
          <span>
            {display(r.date)} · #{r.id} · {r.description}
          </span>
          <b>{money(r.amount)}</b>
        </div>
      ))}
    </details>
  );
}

function Editor({
  edit,
  save,
  close,
  data,
  error,
  busy,
}: {
  edit: Edit;
  save: Save;
  close: () => void;
  data: Data;
  error: string;
  busy: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  const { bill, candidate } = edit;
  const plan = bill ?? candidate;
  const [frequency, setFrequency] = useState(plan?.frequency ?? "Monthly");
  const [variable, setVariable] = useState(!!plan?.low);
  useEffect(() => {
    const modal = ref.current!;
    modal.showModal();
    return () => modal.close();
  }, []);
  function submit(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    const f = Object.fromEntries(new FormData(e.currentTarget));
    save({
      ...f,
      action: bill ? "edit" : candidate ? "confirm" : "create",
      id: bill?.id,
      version: bill?.version,
      key: candidate?.key,
      account: candidate?.account ?? (f.account || null),
      merchant: candidate?.merchant || f.merchant || f.name,
      reminder: !!f.reminder,
      days: f.days || null,
      low: f.low || null,
      high: f.high || null,
    });
  }
  function price(name: "amount" | "low" | "high", label: string) {
    return (
      <label>
        {label} (₹)
        <input
          name={name}
          inputMode="decimal"
          required
          pattern="[0-9]{1,16}([.][0-9]{1,2})?"
          defaultValue={plan?.[name] ?? ""}
        />
      </label>
    );
  }
  return (
    <dialog
      className="panel bill-dialog"
      ref={ref}
      aria-labelledby="bill-title"
      onCancel={(e) => {
        e.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit}>
        <h3 id="bill-title">
          {bill
            ? "Edit plan"
            : candidate
              ? "Review suggestion"
              : "New recurring expense"}
        </h3>
        <div className="fields">
          <label>
            Name
            <input
              required
              name="name"
              maxLength={100}
              defaultValue={plan?.name}
            />
          </label>
          <label>
            Category
            <select
              name="category"
              defaultValue={plan?.category ?? "Subscription"}
            >
              {data.categories.map((c) => (
                <option key={c}>{c}</option>
              ))}
            </select>
          </label>
          <label>
            Merchant text
            <input
              name="merchant"
              maxLength={160}
              readOnly={!!candidate}
              placeholder="Defaults to name"
              defaultValue={plan?.merchant}
            />
          </label>
          <label>
            Account
            <select
              name="account"
              disabled={!!candidate}
              defaultValue={plan?.account ?? ""}
            >
              <option value="">All accounts</option>
              {data.accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {a.alias}
                </option>
              ))}
            </select>
          </label>
          <label>
            Frequency
            <select
              name="frequency"
              value={frequency}
              onChange={(e) => setFrequency(e.target.value)}
            >
              {data.frequencies.map((f) => (
                <option key={f}>{f}</option>
              ))}
            </select>
          </label>
          {frequency === "Custom" && (
            <label>
              Interval in days
              <input
                name="days"
                type="number"
                min={1}
                max={730}
                required
                defaultValue={plan?.days ?? ""}
              />
            </label>
          )}
          <label>
            Next due date
            <input
              required
              name="due"
              type="date"
              min="1900-01-01"
              max="9900-12-31"
              defaultValue={plan?.due ?? data.today}
            />
          </label>
          <label>
            Payment type
            <select
              value={variable ? "Variable" : "Fixed"}
              onChange={(e) => setVariable(e.target.value === "Variable")}
            >
              <option>Fixed</option>
              <option>Variable</option>
            </select>
          </label>
          {price("amount", variable ? "Estimate" : "Amount")}
          {variable && (
            <>
              {price("low", "Minimum")}
              {price("high", "Maximum")}
            </>
          )}
        </div>
        <label>
          Notes
          <input name="notes" maxLength={500} defaultValue={plan?.notes} />
        </label>
        <label className="bill-check">
          <input
            type="checkbox"
            name="reminder"
            defaultChecked={plan?.reminder}
          />
          Show dashboard reminders
        </label>
        <small>
          Use the statement merchant wording. Matching ignores payment codes and
          numbers. No payment will be sent.
        </small>
        {error && <div role="alert">{error}</div>}
        <div className="plan-actions">
          <button className="btn" disabled={busy}>
            {candidate ? "Confirm suggestion" : "Save plan"}
          </button>
          <button type="button" disabled={busy} onClick={close}>
            Close
          </button>
        </div>
      </form>
    </dialog>
  );
}

function Calendar({
  today,
  rows,
}: {
  today: string;
  rows: (Payment & { name: string })[];
}) {
  const [selected, choose] = useState("");
  const first = new Date(today + "T00:00:00Z");
  const days = Array.from({ length: 31 }, (_, i) =>
    new Date(first.getTime() + i * 86400000).toISOString().slice(0, 10),
  );
  return (
    <article className="panel">
      <div className="row">
        <h3>Payment calendar</h3>
        <CalendarDays />
      </div>
      <p>
        {display(today)} – {display(days[30])} · Select a highlighted date to
        view payments.
      </p>
      <div className="bill-calendar">
        {["Mo", "Tu", "We", "Th", "Fr", "Sa", "Su"].map((s) => (
          <b key={s}>{s}</b>
        ))}
        {days.map((day, i) => {
          const count = rows.filter((p) => p.due === day).length;
          return (
            <button
              key={day}
              disabled={!count}
              style={
                i ? {} : { gridColumnStart: ((first.getUTCDay() + 6) % 7) + 1 }
              }
              aria-pressed={day === selected}
              aria-label={display(day) + " · " + count + " payments"}
              onClick={() => choose(day === selected ? "" : day)}
            >
              {day.slice(-2)}
              {count > 0 && <span>{count}</span>}
            </button>
          );
        })}
      </div>
      {rows
        .filter((p) => p.due === selected)
        .map((p, i) => (
          <div className="bill-line" key={i}>
            {p.name} · {p.status}
            <b>{money(p.amount)}</b>
          </div>
        ))}
    </article>
  );
}

export function Recurring({ compact = false }: { compact?: boolean }) {
  const [data, set] = useState<Data>();
  const [error, warn] = useState("");
  const [editor, open] = useState<Edit>();
  const [busy, lock] = useState(false);
  const [search, query] = useState("");
  const [status, filter] = useState("All");
  const [state, select] = useState("All payments");
  const [revision, reload] = useState(0);
  useEffect(() => {
    let active = true;
    call("recurring")
      .then((r) => {
        if (active) set(r);
      })
      .catch((e) => {
        if (active) warn(e.message);
      })
      .finally(() => {
        if (active) lock(false);
      });
    return () => {
      active = false;
    };
  }, [revision]);
  function edit(value?: Edit) {
    warn("");
    open(value);
  }
  async function save(body: object) {
    if (busy) return;
    lock(true);
    warn("");
    try {
      await call("recurring", body);
      if (editor && !editor.bill) {
        query("");
        filter("All");
      }
      open(undefined);
      reload((v) => v + 1);
    } catch (e) {
      warn((e as Error).message);
      lock(false);
    }
  }
  if (!data)
    return <p role="status">{error || "Loading recurring payments…"}</p>;
  const plans = data.items.filter(
    (b) =>
      (status === "All" || status === b.status) &&
      [b.name, b.merchant, b.category]
        .join(" ")
        .toLowerCase()
        .includes(search.trim().toLowerCase()),
  );
  const rows = plans
    .flatMap((b) =>
      [...b.pending, ...b.history].map((p) => ({
        ...p,
        name: b.name,
        reminder: b.reminder,
      })),
    )
    .sort((a, b) => a.due.localeCompare(b.due));
  if (compact) {
    const upcoming = rows.filter(
      (p) => p.reminder && ["Due Today", "Upcoming"].includes(p.status),
    );
    return (
      <article className="panel goal-overview">
        <div className="row">
          <h3>
            <Bell /> Payment reminders
          </h3>
          <Link to="/dashboard/recurring">
            Manage recurring expenses <ArrowRight size={16} />
          </Link>
        </div>
        <p>Next 30 days · Estimates only</p>
        {upcoming.length ? (
          upcoming.map((p, i) => (
            <div className="bill-line" key={i}>
              {display(p.due)} · {p.name}
              <b>{money(p.amount)}</b>
            </div>
          ))
        ) : (
          <small>No upcoming reminders enabled for this period.</small>
        )}
      </article>
    );
  }
  const payments = rows.filter(
    (p) => state === "All payments" || p.status === state,
  );
  return (
    <div className="planner editor bills" aria-busy={busy}>
      <div className="row">
        <h2>Recurring Expenses</h2>
        <button className="btn" disabled={busy} onClick={() => edit({})}>
          <Plus />
          New plan
        </button>
      </div>
      <article className="panel balance-plan">
        <b className="plan-title">
          <Repeat />
          Estimated commitments · Active plans
        </b>
        <div className="figures">
          {[
            ["Monthly", data.monthly],
            ["Annual", data.annual],
            ["Next 7 days", data.week],
            ["Next 30 days", data.month],
          ].map(([label, value]) => (
            <div key={label}>
              {label}
              <strong>{money(value)}</strong>
            </div>
          ))}
        </div>
        <p>
          Confirmed income this month · {money(data.income)}{" "}
          {data.above_income &&
            " · Monthly commitments exceed confirmed income"}
        </p>
        {data.budgets.map((b) => (
          <p key={b.category}>
            {b.category} budget · {money(b.amount)} estimated against{" "}
            {money(b.limit)} {b.over && " · Above limit"}
          </p>
        ))}
        {!data.budgets.length && <p>No comparable budget for this month.</p>}
        <p>
          Forecasts are separate from classified expenses. Upcoming totals
          include today and exclude matches.
        </p>
        {data.incomplete && (
          <p>
            Statement coverage may be incomplete. An unmatched payment does not
            mean a bill is unpaid.
          </p>
        )}
      </article>
      {!editor && error && <div role="alert">{error}</div>}
      <fieldset disabled={busy}>
        <legend>Review and manage plans</legend>
        <article className="panel ideas">
          <h3>Detection review · {data.candidates.length}</h3>
          <p>
            Up to 12 months of debit history. Confidence is a rule-based
            estimate. Confirm only payments you recognize.
          </p>
          {data.candidates.map((c) => (
            <div key={c.key} className="limit-row">
              <div className="row">
                <b>
                  {c.name} · {c.category}
                </b>
                <b>{c.confidence}% confidence</b>
              </div>
              <p>
                {c.reason} ·{" "}
                {data.accounts.find((a) => a.id === c.account)?.alias}
              </p>
              <p>
                {money(c.amount)} · {cadence(c)} · Next {display(c.due)}{" "}
                {c.increase && " · Possible price increase"}
              </p>
              <Evidence rows={c.matches} />
              <div className="plan-actions">
                <button
                  className="btn"
                  onClick={() => save({ action: "confirm", key: c.key })}
                >
                  Confirm
                </button>
                <button onClick={() => edit({ candidate: c })}>
                  Edit suggestion
                </button>
                <button onClick={() => save({ action: "reject", key: c.key })}>
                  Reject
                </button>
                <button onClick={() => save({ action: "dismiss", key: c.key })}>
                  Dismiss
                </button>
              </div>
            </div>
          ))}
        </article>
        <div className="goal-filter">
          <label>
            Search plans
            <input
              type="search"
              value={search}
              onChange={(e) => query(e.target.value)}
              placeholder="Merchant or category"
            />
          </label>
          <label>
            Plan status
            <select
              aria-label="Plan status"
              value={status}
              onChange={(e) => filter(e.target.value)}
            >
              {["All", "Active", "Paused", "Cancelled"].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
          <label>
            Payment status
            <select
              aria-label="Payment status"
              value={state}
              onChange={(e) => select(e.target.value)}
            >
              {[
                "All payments",
                "Upcoming",
                "Due Today",
                "Paid",
                "Unverified Overdue",
              ].map((s) => (
                <option key={s}>{s}</option>
              ))}
            </select>
          </label>
        </div>
        <div className="plan-pair">
          <Calendar rows={rows} today={data.today} />
          <article className="panel">
            <h3>Payment list</h3>
            <p>
              Past dates without a matching debit remain unverified. Check your
              statements for missed matches.
            </p>
            <div className="bill-scroll">
              {payments.length
                ? payments.map((p, i) => (
                    <div className="bill-line" key={i}>
                      <span>
                        {p.name} · {display(p.due)}
                        <br />
                        <small>{p.status}</small>
                      </span>
                      <b>{money(p.amount)}</b>
                    </div>
                  ))
                : "No matching payments."}
            </div>
          </article>
        </div>
        <h3>My plans · {plans.length}</h3>
        <div className="plan-pair">
          {plans.map((b) => {
            function action(action: string) {
              if (
                action !== "cancel" ||
                confirm(
                  "Cancel tracking for " +
                    b.name +
                    " permanently? This will not cancel the service with the provider.",
                )
              )
                save({ action, id: b.id, version: b.version });
            }
            return (
              <article key={b.id} className="panel bill-card">
                <div className="row">
                  <h3>{b.name}</h3>
                  <span className="tag">{b.status}</span>
                </div>
                <p>
                  {b.category} · {cadence(b)} ·{" "}
                  {data.accounts.find((a) => a.id === b.account)?.alias ??
                    "All accounts"}
                </p>
                <strong>{money(b.amount)}</strong>
                <p>
                  {b.low && b.high
                    ? "Variable · " + money(b.low) + " – " + money(b.high)
                    : "Fixed payment"}
                </p>
                {b.status === "Active" && (
                  <p>
                    Next due · {display(b.due)}{" "}
                    {b.reminder && " · Reminders on"}
                  </p>
                )}
                {b.notes && <p>{b.notes}</p>}
                {b.increase && (
                  <p className="bill-flag">Possible price increase</p>
                )}
                {b.duplicate && (
                  <p className="bill-flag">Possible duplicate subscription</p>
                )}
                {b.pending.some((p) => p.status === "Unverified Overdue") && (
                  <p className="bill-flag">
                    Missing debit match · Review history
                  </p>
                )}
                <Evidence rows={b.history} />
                {b.status !== "Cancelled" && (
                  <div className="plan-actions">
                    <button onClick={() => edit({ bill: b })}>Edit plan</button>
                    {b.status === "Active" ? (
                      <button onClick={() => action("pause")}>Pause</button>
                    ) : (
                      <button onClick={() => action("resume")}>Resume</button>
                    )}
                    <button onClick={() => action("cancel")}>
                      Cancel plan
                    </button>
                  </div>
                )}
              </article>
            );
          })}
        </div>
        {!plans.length && (
          <p>
            No matching plans. Add a recurring expense or review a suggestion.
          </p>
        )}
      </fieldset>
      {editor && (
        <Editor
          edit={editor}
          save={save}
          close={() => edit()}
          data={data}
          error={error}
          busy={busy}
        />
      )}
    </div>
  );
}
