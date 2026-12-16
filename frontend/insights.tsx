import { useEffect, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import {
  BarChart,
  Tooltip,
  Bar,
  ResponsiveContainer,
  XAxis,
  ReferenceLine,
} from "recharts";
import { ArrowDownLeft, ArrowUpRight, Wallet } from "lucide-react";
import { call } from "./api";
import "./insights.css";
import { Contours } from "./finish";

type Entry = { id: number; date: string; amount: string; description: string };
type Row = Entry & {
  category: string;
  account: number;
  reason: string;
  eligible: boolean;
  linked: boolean;
  uncertain: boolean;
  counted: string;
  rejected: boolean;
  manual: boolean;
};
type Receipt = Entry & { kind: string; posting: number | null };
type Totals = Record<string, string>;
type Report = {
  month: string;
  accounts: Record<string, string>;
  totals: Totals;
  previous: { month: string; totals: Totals; gaps: string[] };
  rate: string | null;
  rows: Row[];
  records: Receipt[];
  candidates: (Row & { confidence: number; reasons: string[] })[];
  salary_set: boolean;
  rules: { id: number; keyword: string; category: string; direction: string }[];
  gaps: string[];
  spending: Totals;
  credit: string[];
  debit: string[];
  kinds: string[];
};
type Save = (fields: Record<string, unknown>) => Promise<boolean>;
type Props = { data: Report; save: Save; account: string };

import { money, currentMonth } from "./format";
const options = (values: string[]) =>
  values.map((v) => <option key={v}>{v}</option>);
export function Insights({ categories = false }: { categories?: boolean }) {
  const [query, setQuery] = useSearchParams();
  const selected = query.get("month") || "";
  const month = /^[0-9]{4}-(0[1-9]|1[0-2])$/.test(selected)
    ? selected
    : currentMonth();
  const id = query.get("account") || "";
  const account = /^[1-9][0-9]{0,17}$/.test(id) ? id : "0";
  const [data, set] = useState<Report>();
  const [busy, lock] = useState(false);
  const [error, warn] = useState("");
  const [version, reload] = useState(0);
  const path =
    "intelligence/" +
    encodeURIComponent(month) +
    "/" +
    encodeURIComponent(account);
  useEffect(() => {
    let live = true;
    set(undefined);
    warn("");
    call(path)
      .then((result) => {
        if (live) set(result);
      })
      .catch((e) => {
        if (live) warn(e.message);
      });
    return () => {
      live = false;
    };
  }, [path, version]);
  const save: Save = async (fields) => {
    lock(true);
    warn("");
    try {
      await call(path, fields);
      set(await call(path));
      return true;
    } catch (e) {
      warn((e as Error).message);
      return false;
    } finally {
      lock(false);
    }
  };
  const props = data && { data, account, save };
  const count = data?.rows.filter((r) => r.uncertain).length;
  return (
    <div className="banking insights">
      <h2>{categories ? "Categories" : "Income Analysis"}</h2>
      <fieldset className="flow" disabled={busy} aria-busy={busy}>
        <div className="editor panel filters">
          <label>
            Month
            <input
              type="month"
              required
              min="0002-01"
              max="9998-12"
              value={month}
              onChange={(e) => {
                if (e.target.value)
                  setQuery({ month: e.target.value, account });
              }}
            />
          </label>
          <label>
            Bank account
            <select
              value={account}
              onChange={(e) => setQuery({ month, account: e.target.value })}
            >
              <option value="0">All accounts</option>
              {Object.entries(data?.accounts || {}).map(([id, label]) => (
                <option key={id} value={id}>
                  {label}
                </option>
              ))}
            </select>
          </label>
          <button onClick={() => reload(version + 1)}>Reanalyze</button>
        </div>
        {error && (
          <div className="notice" role="alert">
            {error}
          </div>
        )}
        <span role="status">
          {busy ? "Saving…" : !data && !error ? "Analyzing transactions…" : ""}
        </span>
        {data && props && (
          <>
            <div className="row review-note">
              <p>
                {!Object.keys(data.accounts).length
                  ? "No bank accounts connected."
                  : data.gaps.length
                    ? "Coverage may be incomplete · " + data.gaps.join(", ")
                    : "Statement continuity unverified."}
              </p>
              <Link
                to={
                  "/dashboard/" +
                  (categories ? "income" : "categories") +
                  "?month=" +
                  month +
                  "&account=" +
                  account
                }
              >
                {categories
                  ? "Income analysis"
                  : count + " to review · Categories"}{" "}
                →
              </Link>
            </div>
            {categories ? (
              <CategoryEditor {...props} />
            ) : (
              <>
                <Summary data={data} />
                <Receipts {...props} />
                <Comparison data={data} />
              </>
            )}
          </>
        )}
      </fieldset>
    </div>
  );
}

const metrics = [
  ["income", "Total income", ArrowDownLeft],
  ["expenses", "Expenses", ArrowUpRight],
  ["savings", "Net savings", Wallet],
] as const;

function Summary({ data: d }: { data: Report }) {
  const t = d.totals;
  return (
    <div className="summary">
      {metrics.map(([k, label, Icon]) => (
        <article key={k} className="panel">
          <div className="row">
            {label}
            <Icon size={20} />
          </div>
          <strong>{money(t[k])}</strong>
          <small>
            {k === "savings"
              ? d.rate === null
                ? "Savings rate unavailable"
                : d.rate + "% savings rate"
              : k === "income"
                ? "Salary " + money(t.salary)
                : "Classified spending only"}
          </small>
        </article>
      ))}
      <div className="row cash">
        <span>
          Other income <b>{money(t.other)}</b>
        </span>
        <span>
          Deposits <b>{money(t.deposits)}</b>
        </span>
        <span>
          Withdrawals <b>{money(t.withdrawals)}</b>
        </span>
      </div>
    </div>
  );
}

export function Snapshot() {
  const [data, set] = useState<Report>();
  const [failed, fail] = useState(false);
  useEffect(() => {
    let live = true;
    call("intelligence/" + currentMonth() + "/0")
      .then((d) => {
        if (live) set(d);
      })
      .catch(() => {
        if (live) fail(true);
      });
    return () => {
      live = false;
    };
  }, []);
  if (failed)
    return (
      <p role="alert">
        Monthly activity unavailable.{" "}
        <Link to="/dashboard/income">Open Income Analysis</Link>
      </p>
    );
  if (!data) return <p role="status">Loading monthly activity...</p>;
  if (!data.rows.length && !data.records.length)
    return (
      <article className="panel snapshot">
        <Contours />
        <div>
          <i>
            <Wallet />
          </i>
          <h3>No activity recorded this month</h3>
          <p>
            Import a statement or add income to see your monthly income,
            expenses and net savings here.
          </p>
          <Link to="/dashboard/income">
            Review monthly income <ArrowUpRight size={17} />
          </Link>
        </div>
      </article>
    );
  return (
    <div className="banking insights snapshot-data">
      <Summary data={data} />
      <div className="review-note row">
        <span>
          {data.gaps.length
            ? "Coverage may be incomplete · " + data.gaps.join(", ")
            : "Statement continuity unverified."}{" "}
          {data.rows.some((r) => r.uncertain) &&
            "Some classifications need review."}
        </span>
        <Link to="/dashboard/income">Review monthly income</Link>
      </div>
      <Comparison data={data} />
    </div>
  );
}

function Comparison({ data: d }: { data: Report }) {
  const chart = metrics.map(([k, name]) => ({
    name,
    now: Number(d.totals[k]),
    before: Number(d.previous.totals[k]),
  }));
  return (
    <div className="compare">
      <article className="panel">
        <h3>Month over month</h3>
        <p>
          {d.previous.gaps.length > 0
            ? "Prior coverage may be incomplete."
            : "Based on available postings and receipts."}
        </p>
        <div className="period-key">
          <span>{d.previous.month}</span>
          <span>{d.month}</span>
        </div>
        <div aria-hidden="true">
          <ResponsiveContainer width="100%" height={154}>
            <BarChart data={chart} barGap={5}>
              <XAxis
                dataKey="name"
                axisLine={false}
                tickLine={false}
                tick={{ fontSize: 11, fill: "var(--text)" }}
                interval="preserveStartEnd"
              />
              <Tooltip
                cursor={{ fill: "var(--mint)" }}
                contentStyle={{
                  background: "var(--paper)",
                  border: "1px solid var(--edge)",
                  borderRadius: 12,
                }}
                itemStyle={{ color: "var(--ink)" }}
                formatter={(_, name, item) => {
                  const metric = metrics.find(
                    ([, label]) => label === item.payload.name,
                  )?.[0];
                  return [
                    metric
                      ? money(
                          (item.dataKey === "now" ? d : d.previous).totals[
                            metric
                          ],
                        )
                      : "",
                    String(name),
                  ];
                }}
              />
              <ReferenceLine y={0} stroke="var(--edge)" />
              <Bar
                isAnimationActive={false}
                name={d.previous.month}
                dataKey="before"
                fill="var(--prior)"
                radius={5}
                maxBarSize={34}
              />
              <Bar
                isAnimationActive={false}
                name={d.month}
                dataKey="now"
                fill="var(--accent)"
                radius={5}
                maxBarSize={34}
              />
            </BarChart>
          </ResponsiveContainer>
        </div>
        <table>
          <thead>
            <tr>
              <th>Metric</th>
              <th>{d.previous.month}</th>
              <th>{d.month}</th>
            </tr>
          </thead>
          <tbody>
            {metrics.map(([k, label]) => (
              <tr key={k}>
                <th>{label}</th>
                <td>{money(d.previous.totals[k])}</td>
                <td>{money(d.totals[k])}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </article>
      <article className="panel">
        <h3>Spending by category</h3>
        {Object.entries(d.spending).map(([label, value]) => (
          <div className="share" key={label}>
            <div className="row">
              <span>{label}</span>
              <b>{money(value)}</b>
            </div>
            <progress
              aria-label={label}
              value={Number(value)}
              max={Number(d.totals.expenses)}
            />
          </div>
        ))}
        {!Object.keys(d.spending).length && (
          <p>No classified expenses this month.</p>
        )}
        <p>
          Transfers, investments and cash withdrawals are excluded from
          spending. Refunds are excluded from income.
        </p>
      </article>
    </div>
  );
}

function Receipts({ data: d, save, account }: Props) {
  const [draft, edit] = useState<Partial<Receipt>>();
  const [index, pick] = useState(0);
  const c = d.candidates[index] || d.candidates[0];
  const all = account === "0";
  const deposits = d.rows.filter((r) => r.eligible || r.id === draft?.posting);
  const start = (kind: string, manual = false) =>
    edit({ kind, posting: manual ? null : undefined });
  const submit = async (e: React.FormEvent<HTMLFormElement>) => {
    e.preventDefault();
    const form = Object.fromEntries(new FormData(e.currentTarget));
    if (
      await save({
        action: "income",
        id: draft?.id,
        ...form,
        posting: draft?.posting ?? null,
      })
    )
      edit(undefined);
  };
  return (
    <>
      {!draft && !d.salary_set && (
        <article className="panel suggestion">
          <div className="row">
            <span className="tag">Optional · Salary review</span>
            {c && <b>{c.confidence}% confidence</b>}
          </div>
          {c ? (
            <>
              <h3>Is this your salary for this month?</h3>
              <strong>{money(c.amount)}</strong>
              <p>
                {c.description} · {c.date} · {d.accounts[c.account]}
              </p>
              <p>
                {c.reasons.join(" · ")}. Confidence reflects the matching rules.
              </p>
            </>
          ) : (
            <p>No salary selected. You can leave this blank.</p>
          )}
          <div className="row">
            {c && (
              <>
                <button
                  className="btn"
                  onClick={() =>
                    save({ action: "income", kind: "Salary", posting: c.id })
                  }
                >
                  Confirm
                </button>
                <button
                  onClick={() =>
                    save({ action: "decision", posting: c.id, rejected: true })
                  }
                >
                  Reject
                </button>
                {d.candidates.length > 1 && (
                  <button
                    onClick={() => pick((index + 1) % d.candidates.length)}
                  >
                    Next suggestion
                  </button>
                )}
              </>
            )}
            <button onClick={() => start("Salary")}>
              {c ? "Select Another Transaction" : "Select deposit"}
            </button>
            {all ? (
              <button onClick={() => start("Salary", true)}>
                Enter Manually
              </button>
            ) : (
              <Link to={"/dashboard/income?month=" + d.month}>
                Enter manually in All accounts
              </Link>
            )}
          </div>
        </article>
      )}
      {draft && (
        <form onSubmit={submit} className="editor panel">
          <h3>{draft.id ? "Edit income" : "Record income"}</h3>
          <div className="fields">
            <label>
              Income type
              <select name="kind" defaultValue={draft.kind}>
                {options(
                  d.kinds.filter(
                    (k) =>
                      k !== "Salary" ||
                      !d.salary_set ||
                      d.records.find((r) => r.id === draft.id)?.kind ===
                        "Salary",
                  ),
                )}
              </select>
            </label>
            <label>
              Source
              <select
                required
                value={
                  draft.posting === null ? "external" : draft.posting || ""
                }
                onChange={(e) =>
                  edit({
                    ...draft,
                    posting:
                      e.target.value === "external"
                        ? null
                        : Number(e.target.value),
                  })
                }
              >
                <option value="" disabled>
                  Choose deposit
                </option>
                {all && <option value="external">External · manual</option>}
                {deposits.map((p) => (
                  <option key={p.id} value={p.id}>
                    {p.date} · {money(p.amount)} · {p.description} ·{" "}
                    {d.accounts[p.account]} #{p.id}
                  </option>
                ))}
              </select>
            </label>
          </div>
          {draft.posting === null ? (
            <div className="fields">
              <label>
                Received on
                <input
                  type="date"
                  name="date"
                  defaultValue={draft.date || d.month + "-01"}
                  required
                />
              </label>
              <label>
                Amount in INR
                <input
                  name="amount"
                  inputMode="decimal"
                  pattern="[0-9]+([.][0-9]{1,2})?"
                  defaultValue={draft.amount}
                  required
                />
              </label>
            </div>
          ) : (
            <p>
              Linked deposits use the bank date and amount.{" "}
              {deposits.length === 0 &&
                "No eligible deposits. Check Categories or use All accounts for external income."}
            </p>
          )}
          <label>
            Description
            <input
              name="description"
              maxLength={200}
              defaultValue={draft.description}
              required={draft.posting === null}
              placeholder="Defaults to the bank description for deposits"
            />
          </label>
          <div className="row">
            <button className="btn">Save income</button>
            <button type="button" onClick={() => edit(undefined)}>
              Cancel
            </button>
          </div>
        </form>
      )}
      <article className="panel">
        <div className="row">
          <h3>Income records</h3>
          {!draft && (
            <button className="btn" onClick={() => start("Freelance", all)}>
              Add income
            </button>
          )}
        </div>
        <p>
          {all
            ? "External entries appear only in All accounts."
            : "External entries are hidden by this filter."}{" "}
          Salary counts only after confirmation.
        </p>
        {d.records.map((r) => (
          <div className="entry" key={r.id}>
            <div>
              <b>
                {r.kind} · {money(r.amount)}
              </b>
              <p>
                {r.date} · {r.description} ·{" "}
                {r.posting ? "Deposit #" + r.posting : "External"}
              </p>
            </div>
            {!draft && (
              <div className="row">
                <button onClick={() => edit(r)}>Edit</button>
                <button
                  onClick={() => {
                    if (
                      window.confirm(
                        "Remove this income record? Any linked deposit will return to category rules.",
                      )
                    )
                      save({ action: "remove_income", id: r.id });
                  }}
                >
                  Remove
                </button>
              </div>
            )}
          </div>
        ))}
        {d.rows
          .filter((r) => !r.linked && r.counted === "Other income")
          .map((r) => (
            <div className="entry" key={"p" + r.id}>
              <div>
                <b>Other income · {money(r.amount)}</b>
                <p>
                  {r.date} · {r.description} · {r.reason}
                </p>
              </div>
              {!draft && (
                <button onClick={() => edit({ kind: "Other", posting: r.id })}>
                  Link deposit
                </button>
              )}
            </div>
          ))}
        {!d.records.length &&
          !d.rows.some((r) => r.counted === "Other income") && (
            <p>No recorded income in this view.</p>
          )}
      </article>
    </>
  );
}

function CategoryEditor({ data: d, save }: Props) {
  const [direction, setDirection] = useState<"debit" | "credit">("debit");
  const [filter, choose] = useState("");
  const [limit, more] = useState(30);
  const list = d.rows.filter(
    (r) =>
      !filter || (filter === "Review" ? r.uncertain : r.category === filter),
  );
  return (
    <>
      <form
        className="editor panel"
        onSubmit={async (e) => {
          e.preventDefault();
          const form = e.currentTarget;
          if (
            await save({
              action: "rule",
              ...Object.fromEntries(new FormData(form)),
            })
          )
            form.reset();
        }}
      >
        <h3>Personal rules</h3>
        <p>
          Apply across all months and accounts. The newest matching keyword
          wins. Manual corrections and linked income stay fixed.
        </p>
        <div className="filters">
          <label>
            Contains
            <input
              name="keyword"
              minLength={2}
              maxLength={80}
              required
              placeholder="Merchant or payer"
            />
          </label>
          <label>
            Direction
            <select
              name="direction"
              value={direction}
              onChange={(e) => setDirection(e.target.value as typeof direction)}
            >
              <option value="debit">Withdrawal</option>
              <option value="credit">Deposit</option>
            </select>
          </label>
          <label>
            Assign category
            <select name="category" key={direction}>
              {options(d[direction])}
            </select>
          </label>
        </div>
        <button className="btn">Save rule</button>
        {d.rules.map((r) => (
          <div className="entry" key={r.id}>
            <span>
              {r.keyword} · {r.direction} → <b>{r.category}</b>
            </span>
            <button
              type="button"
              onClick={() => save({ action: "remove_rule", id: r.id })}
            >
              Remove rule
            </button>
          </div>
        ))}
      </form>
      <article className="panel editor">
        <div className="row">
          <h3>Transactions · {list.length}</h3>
          <label>
            Show
            <select
              value={filter}
              onChange={(e) => {
                choose(e.target.value);
                more(30);
              }}
            >
              <option value="">All categories</option>
              <option value="Review">Needs review</option>
              {options([...new Set([...d.credit, ...d.debit])])}
            </select>
          </label>
        </div>
        <p>
          Choose a category to save a correction. Use automatic rules to clear
          it.
        </p>
        {list.slice(0, limit).map((r) => (
          <div className="entry" key={r.id}>
            <div>
              <b>{r.description}</b>
              <p>
                {r.date} · {d.accounts[r.account]} · {money(r.amount)}
              </p>
              <p>
                {r.uncertain && <b>Review · </b>}
                {r.reason} · {r.counted || "Excluded from income and expenses"}
              </p>
            </div>
            {r.linked ? (
              <Link to={"/dashboard/income?month=" + d.month}>
                {r.category} · Edit income →
              </Link>
            ) : (
              <label>
                Category for #{r.id}
                <select
                  value={r.category}
                  onChange={(e) =>
                    save({
                      action: "decision",
                      posting: r.id,
                      category: e.target.value,
                    })
                  }
                >
                  {options(r.amount.startsWith("-") ? d.debit : d.credit)}
                  {r.manual && <option value="">Use automatic rules</option>}
                </select>
              </label>
            )}
          </div>
        ))}
        {list.length > limit && (
          <button onClick={() => more(limit + 30)}>Show more</button>
        )}
        {!list.length && <p>No matching transactions.</p>}
      </article>
    </>
  );
}
