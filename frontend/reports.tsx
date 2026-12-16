import { useEffect, useState, type ReactNode } from "react";
import {
  BarChart,
  Bar,
  LineChart,
  Line,
  PieChart,
  Pie,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  CartesianGrid,
} from "recharts";
import {
  ArrowDownLeft,
  ArrowUpRight,
  ChartNoAxesCombined,
  Download,
  Info,
  Percent,
  Printer,
  Sparkles,
  Wallet,
} from "lucide-react";
import { flushSync } from "react-dom";
import { Link } from "react-router-dom";
import { call } from "./api";
import { money, currentMonth } from "./format";
import "./reports.css";

type Filters = { period: string; start: string; end?: string; account: string };
type Period = {
  start: string;
  end: string;
  observed: boolean;
  incomplete: boolean;
  postings: number;
  totals: Record<string, string>;
  rate: string | null;
};
type Amount = { name: string; amount: string };
type Point = {
  label: string;
  income: string;
  expenses: string;
  savings: string;
  observed: boolean;
  incomplete: boolean;
};
type Report = {
  current: Period;
  previous: Period;
  accounts: Record<string, string>;
  account: string;
  categories: Amount[];
  merchants: (Amount & { count: number })[];
  insights: string[];
  trends: Point[];
  budgets: {
    month: string;
    observed: boolean;
    incomplete: boolean;
    category: string;
    summary: boolean;
    limit: string;
    spent: string;
    percent: string | null;
    overspent: string;
  }[];
  goals: {
    name: string;
    saved: string;
    target: string;
    status: string;
    percent: string;
  }[];
  contributions: (Amount & { date: string })[];
  recurring: {
    monthly: string;
    annual: string;
    plans: (Amount & { frequency: string; days: number | null })[];
    matched: Amount[];
  };
  rows: {
    date: string;
    account: string;
    description: string;
    category: string;
    counted: string;
    uncertain: boolean;
    amount: string;
  }[];
};
const measures = [
  ["income", "Total income", ArrowDownLeft],
  ["expenses", "Expenses", ArrowUpRight],
  ["savings", "Net savings", Wallet],
  ["rate", "Savings rate", Percent],
] as const;
const movements = [
  ["salary", "Salary"],
  ["other", "Additional income"],
  ["deposits", "Deposits"],
  ["withdrawals", "Withdrawals"],
];
const pct = (value: string | null) => (value === null ? "—" : value + "%");
const show = (p: Period, k: string) =>
  !p.observed || (!p.postings && ["deposits", "withdrawals"].includes(k))
    ? "—"
    : k === "rate"
      ? pct(p.rate)
      : money(p.totals[k]);
const dates = (p: Period) => p.start + " – " + p.end;
const palette = [
  "#0ba479",
  "#517de4",
  "#e99735",
  "#a575e2",
  "#df627f",
  "#36b8c8",
  "#bd864f",
  "#768fa7",
  "#83b338",
  "#d06cae",
  "#7680b4",
];
const series = [
  ["income", "Income", palette[0]],
  ["expenses", "Expenses", palette[1]],
  ["savings", "Savings", palette[2]],
] as const;

function Table({
  columns,
  rows,
  caption,
}: {
  columns: string[];
  rows: ReactNode[][];
  caption: string;
}) {
  if (!rows.length) return <p>No records to show.</p>;
  return (
    <div
      className={"report-scroll" + (columns.length > 3 ? " wide-report" : "")}
      tabIndex={0}
      role="region"
      aria-label={caption}
    >
      <table aria-label={caption}>
        <thead>
          <tr>
            {columns.map((h) => (
              <th scope="col" key={h}>
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i}>
              {r.map((v, j) => (
                <td data-label={columns[j]} key={j}>
                  <span>{v}</span>
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function FiltersForm({
  accounts,
  apply,
  busy,
  initial,
}: {
  accounts: Report["accounts"];
  apply: (f: Filters) => void;
  busy: boolean;
  initial: Filters;
}) {
  const [period, setPeriod] = useState(initial.period);
  const [month, setMonth] = useState(initial.start.slice(0, 7));
  const [year, setYear] = useState(month.slice(0, 4));
  const [quarter, setQuarter] = useState(
    Math.floor((Number(month.slice(5)) - 1) / 3),
  );
  return (
    <form
      className="editor panel report-filter"
      onSubmit={(e) => {
        e.preventDefault();
        if (busy) return;
        const f = new FormData(e.currentTarget);
        const account = String(f.get("account"));
        if (period === "custom")
          apply({
            period,
            account,
            start: String(f.get("start")),
            end: String(f.get("end")),
          });
        else
          apply({
            period,
            account,
            start:
              (period === "monthly"
                ? month
                : year +
                  "-" +
                  String(period === "yearly" ? 1 : quarter * 3 + 1).padStart(
                    2,
                    "0",
                  )) + "-01",
          });
      }}
    >
      <label>
        Period
        <select
          aria-label="Period"
          value={period}
          onChange={(e) => setPeriod(e.target.value)}
        >
          {["monthly", "quarterly", "yearly", "custom"].map((k) => (
            <option key={k} value={k}>
              {k[0].toUpperCase() + k.slice(1)}
            </option>
          ))}
        </select>
      </label>
      {period === "monthly" ? (
        <label>
          Month
          <input
            required
            type="month"
            min="1900-01"
            max="9998-12"
            value={month}
            onChange={(e) => setMonth(e.target.value)}
          />
        </label>
      ) : period === "custom" ? (
        <>
          <label>
            From
            <input
              type="date"
              name="start"
              defaultValue={initial.start}
              required
            />
          </label>
          <label>
            Through
            <input
              type="date"
              name="end"
              defaultValue={new Intl.DateTimeFormat("sv-SE", {
                timeZone: "Asia/Kolkata",
              }).format(new Date())}
              required
            />
          </label>
        </>
      ) : (
        <>
          {period === "quarterly" && (
            <label>
              Quarter
              <select
                aria-label="Quarter"
                value={quarter}
                onChange={(e) => setQuarter(Number(e.target.value))}
              >
                {[
                  "Q1 · Jan–Mar",
                  "Q2 · Apr–Jun",
                  "Q3 · Jul–Sep",
                  "Q4 · Oct–Dec",
                ].map((q, i) => (
                  <option key={q} value={i}>
                    {q}
                  </option>
                ))}
              </select>
            </label>
          )}
          <label>
            Year
            <input
              type="number"
              min="1900"
              max="9998"
              value={year}
              required
              onChange={(e) => setYear(e.target.value)}
            />
          </label>
        </>
      )}
      <label>
        Bank account
        <select name="account">
          <option value="0">All accounts</option>
          {Object.entries(accounts).map(([id, label]) => (
            <option value={id} key={id}>
              {label}
            </option>
          ))}
        </select>
      </label>
      <button className="btn" disabled={busy}>
        Run report
      </button>
    </form>
  );
}

function Summary({ data }: { data: Report }) {
  const { current: c, previous: p } = data;
  return (
    <>
      <div className="range-note">
        <b>
          {data.account} · {dates(c)} · INR
        </b>
        <span>Compared with {dates(p)}</span>
      </div>
      {(c.incomplete || p.incomplete) && (
        <div className="report-warning">
          <Info size={18} />
          <span>
            {c.incomplete
              ? c.postings
                ? "Incomplete coverage for this period. "
                : "No bank postings in this period. "
              : ""}
            {p.incomplete ? "Previous coverage is incomplete. " : ""}Only
            recorded activity is shown. Missing statements can change totals.
          </span>
        </div>
      )}
      {!c.observed && (
        <article className="panel report-empty">
          <ChartNoAxesCombined />
          <h3>No activity recorded</h3>
          <p>
            Choose another period or{" "}
            <Link to="/dashboard/banking">import a statement</Link> to start a
            report.
          </p>
        </article>
      )}
      <div className="report-metrics">
        {measures.map(([key, title, Icon]) => (
          <article className="panel" key={key}>
            <div className="row">
              {title}
              <Icon size={18} />
            </div>
            <strong>{show(c, key)}</strong>
            <small>
              {p.observed ? "Previous " + show(p, key) : "No prior records"}
            </small>
          </article>
        ))}
      </div>
      <div className="panel report-movements">
        {movements.map(([key, title]) => (
          <div key={key}>
            {title}
            <b>{show(c, key)}</b>
            <small>Previous {show(p, key)}</small>
          </div>
        ))}
        <p>
          Deposits and withdrawals include transfers. Income includes confirmed
          salary and other recognized receipts. Savings rate requires positive
          income.
        </p>
      </div>
      {data.insights.length > 0 && (
        <div className="report-notes">
          <Sparkles size={19} />
          <div>
            {data.insights.map((note) => (
              <p key={note}>{note}</p>
            ))}
          </div>
        </div>
      )}
    </>
  );
}

const compact = new Intl.NumberFormat("en-IN", {
  notation: "compact",
  maximumFractionDigits: 1,
});
const tick = (label: string) =>
  label.length === 10
    ? label.slice(8) + "/" + label.slice(5, 7)
    : label.slice(5) + "/" + label.slice(2, 4);
const tooltipStyle = {
  background: "var(--paper)",
  border: "1px solid var(--edge)",
  borderRadius: 12,
  color: "var(--ink)",
};
function Activity({
  points,
  lines = false,
}: {
  points: Point[];
  lines?: boolean;
}) {
  const keys = series.slice(0, lines ? 3 : 2);
  const values = points.map((p) => ({
    label: p.label,
    raw: p,
    ...Object.fromEntries(
      keys.map(([k]) => [k, p.observed ? Number(p[k]) : null]),
    ),
  }));
  const axes = (
    <>
      <CartesianGrid
        stroke="var(--edge)"
        vertical={false}
        strokeDasharray="4 4"
      />
      <XAxis
        dataKey="label"
        tickFormatter={tick}
        minTickGap={14}
        tickLine={false}
        axisLine={false}
        tick={{ fill: "var(--text)", fontSize: 11 }}
      />
      <YAxis
        tickFormatter={(v) => compact.format(v)}
        width={50}
        tickLine={false}
        axisLine={false}
        tick={{ fill: "var(--text)", fontSize: 11 }}
      />
      <Tooltip
        cursor={lines ? { stroke: "var(--text)" } : { fill: "var(--mint)" }}
        content={({ payload }) => {
          const p: Point | undefined = payload?.[0]?.payload?.raw;
          return (
            p && (
              <div className="report-tooltip" style={tooltipStyle}>
                <b>{p.label}</b>
                {keys.map(([k, n]) => (
                  <div key={k}>
                    {n} · {money(p[k])}
                  </div>
                ))}
              </div>
            )
          );
        }}
      />
    </>
  );
  return (
    <article className="panel">
      <h3>{lines ? "Income, spending & savings" : "Income vs expenses"}</h3>
      <div className="report-key">
        {keys.map(([k, n, color]) => (
          <span key={k}>
            <span className="report-dot" style={{ background: color }} />
            {n}
          </span>
        ))}
      </div>
      <div className="report-plot">
        <ResponsiveContainer width="100%" height="100%" minWidth={0}>
          {lines ? (
            <LineChart data={values} margin={{ top: 10, right: 14 }}>
              {axes}
              {keys.map(([k, name, color]) => (
                <Line
                  key={k}
                  dataKey={k}
                  name={name}
                  dot={{ r: 3 }}
                  strokeWidth={2.5}
                  stroke={color}
                  isAnimationActive={false}
                />
              ))}
            </LineChart>
          ) : (
            <BarChart data={values} margin={{ top: 10, right: 14 }}>
              {axes}
              {keys.map(([k, name, color]) => (
                <Bar
                  key={k}
                  dataKey={k}
                  name={name}
                  fill={color}
                  radius={[4, 4, 0, 0]}
                  maxBarSize={40}
                  isAnimationActive={false}
                />
              ))}
            </BarChart>
          )}
        </ResponsiveContainer>
      </div>
      <small>
        {points[0].label.length === 10 ? "Daily" : "Monthly"} · INR · Gaps
        indicate no records
      </small>
    </article>
  );
}
function Breakdown({ data }: { data: Report }) {
  const slices = data.categories.map((c, i) => ({
    ...c,
    fill: palette[i],
    value: Number(c.amount),
  }));
  return (
    <>
      <div className="report-duo">
        <Activity points={data.trends} />
        <Activity points={data.trends} lines />
      </div>
      <details className="panel report-values">
        <summary>View chart data</summary>
        <Table
          caption="Recorded trends"
          columns={["Period", "Income", "Expenses", "Savings", "Coverage"]}
          rows={data.trends.map((p) => [
            p.label,
            ...series.map(([k]) => (p.observed ? money(p[k]) : "—")),
            !p.observed
              ? "No records"
              : p.incomplete
                ? "Partial"
                : "Unverified",
          ])}
        />
      </details>
      <div className="report-duo">
        <article className="panel">
          <h3>Spending by category</h3>
          {!slices.length ? (
            <p>No classified spending to compare.</p>
          ) : (
            <>
              <div className="report-donut">
                <ResponsiveContainer width="100%" height="100%" minWidth={0}>
                  <PieChart>
                    <Pie
                      data={slices}
                      nameKey="name"
                      dataKey="value"
                      innerRadius="66%"
                      outerRadius="93%"
                      stroke="var(--paper)"
                      strokeWidth={3}
                      isAnimationActive={false}
                    />
                    <Tooltip
                      contentStyle={tooltipStyle}
                      itemStyle={{ color: "var(--ink)" }}
                      formatter={(_, name, entry) => [
                        money(entry.payload.amount),
                        name,
                      ]}
                    />
                  </PieChart>
                </ResponsiveContainer>
              </div>
              {slices.map((s) => (
                <div className="report-line" key={s.name}>
                  <span>
                    <span
                      className="report-dot"
                      style={{ background: s.fill }}
                    />
                    {s.name}
                  </span>
                  <b>{money(s.amount)}</b>
                </div>
              ))}
            </>
          )}
        </article>
        <article className="panel">
          <h3>Top merchants</h3>
          <p>Estimated from descriptions of classified expenses.</p>
          {data.merchants.map((m, i) => (
            <div className="report-line" key={m.name}>
              <span>
                {i + 1}. {m.name}
                <small> · {m.count}×</small>
              </span>
              <b>{money(m.amount)}</b>
            </div>
          ))}
          {!data.merchants.length && <p>No merchant spending found.</p>}
        </article>
      </div>
    </>
  );
}

function Plans({ data, all }: { data: Report; all: boolean }) {
  const r = data.recurring;
  return (
    <>
      <article className="panel">
        <h3>Budget utilization</h3>
        <p>
          Selected spending against full monthly limits. Bold rows summarize
          each month. Overall takes precedence over individual categories.
        </p>
        <Table
          caption="Budget utilization"
          columns={["Month", "Scope", "Limit", "Spent", "Used", "Overspent"]}
          rows={data.budgets.map((b) => [
            b.incomplete && b.observed ? b.month + " · Partial" : b.month,
            b.summary ? <b>{b.category}</b> : b.category,
            money(b.limit),
            b.observed ? money(b.spent) : "No postings",
            b.observed ? pct(b.percent) : "—",
            b.observed ? money(b.overspent) : "—",
          ])}
        />
      </article>
      <div className="report-duo">
        <article className="panel">
          <h3>Savings goals</h3>
          {all ? (
            <>
              <p>
                Current progress · Virtual allocations are separate from net
                savings.
              </p>
              {data.goals.map((g, i) => (
                <div key={i} className="report-goal">
                  <div className="row">
                    <b>
                      {g.name} · {g.status}
                    </b>
                    <span>{pct(g.percent)}</span>
                  </div>
                  <progress aria-label={g.name} value={g.percent} max={100} />
                  <small>
                    {money(g.saved)} of {money(g.target)}
                  </small>
                </div>
              ))}
              {!data.goals.length && <p>No goals yet.</p>}
              <h4>Contributions & withdrawals in period</h4>
              <Table
                caption="Goal history"
                columns={["Date", "Goal", "Change"]}
                rows={data.contributions.map((a) => [
                  a.date,
                  a.name,
                  money(a.amount),
                ])}
              />
            </>
          ) : (
            <p>Select All accounts to view personal goals and their history.</p>
          )}
        </article>
        <article className="panel">
          <h3>Recurring expenses</h3>
          <p>Matched debits in period · Already included in bank movements.</p>
          <Table
            caption="Recurring matches"
            columns={["Plan", "Matched"]}
            rows={r.matched.map((a) => [a.name, money(a.amount)])}
          />
          <h4>Estimated commitments today</h4>
          <p>
            Active {all ? "" : "account-specific "}plans only. Forecasts stay
            separate from expenses.
          </p>
          <div className="report-line">
            Monthly<b>{money(r.monthly)}</b>
          </div>
          <div className="report-line">
            Annual<b>{money(r.annual)}</b>
          </div>
          <Table
            caption="Active plans"
            columns={["Plan", "Frequency", "Estimate"]}
            rows={r.plans.map((a) => [
              a.name,
              a.days ? "Every " + a.days + " days" : a.frequency,
              money(a.amount),
            ])}
          />
        </article>
      </div>
    </>
  );
}

function Transactions({ rows }: { rows: Report["rows"] }) {
  const [search, type] = useState("");
  const [page, go] = useState(0);
  const [printing, print] = useState(false);
  useEffect(() => {
    const start = () => flushSync(() => print(true)),
      end = () => print(false);
    window.addEventListener("beforeprint", start);
    window.addEventListener("afterprint", end);
    return () => {
      window.removeEventListener("beforeprint", start);
      window.removeEventListener("afterprint", end);
    };
  }, []);
  const filtered = rows.filter((r) =>
    [r.date, r.account, r.description, r.category, r.counted, r.amount].some(
      (v) => v.toLowerCase().includes(search.trim().toLowerCase()),
    ),
  );
  const shown = printing ? rows : filtered.slice(page * 10, page * 10 + 10);
  return (
    <article className="panel report-ledger">
      <div className="row">
        <h3>Transactions</h3>
        <input
          type="search"
          aria-label="Search transactions"
          placeholder="Search transactions"
          value={search}
          onChange={(e) => {
            type(e.target.value);
            go(0);
          }}
        />
      </div>
      <p>
        Includes external income. Search only filters this table. Exports
        include the full period.
      </p>
      <Table
        caption="Report transactions"
        columns={[
          "Date",
          "Account",
          "Description",
          "Category",
          "Counted as",
          "Amount",
        ]}
        rows={shown.map((r) => [
          r.date,
          r.account,
          r.description,
          r.category,
          <>
            {r.counted}
            {r.uncertain && <small> · Review</small>}
          </>,
          money(r.amount),
        ])}
      />
      <div className="report-pages">
        <small aria-live="polite">
          {filtered.length ? page * 10 + 1 : 0}–
          {Math.min(filtered.length, page * 10 + 10)} of {filtered.length}
        </small>
        <button disabled={page === 0} onClick={() => go(page - 1)}>
          Previous
        </button>
        <button
          disabled={(page + 1) * 10 >= filtered.length}
          onClick={() => go(page + 1)}
        >
          Next
        </button>
      </div>
    </article>
  );
}

export default function Reports() {
  const [initial] = useState<Filters>({
    period: "monthly",
    start: currentMonth() + "-01",
    account: "0",
  });
  const [filters, apply] = useState(initial);
  const [accounts, saveAccounts] = useState<Report["accounts"]>({});
  const [data, set] = useState<Report>();
  const [error, warn] = useState("");
  const [dirty, changed] = useState(false);
  const [busy, working] = useState(true);
  useEffect(() => {
    let live = true;
    changed(false);
    working(true);
    warn("");
    set(undefined);
    call("reports", filters)
      .then((r: Report) => {
        if (live) {
          set(r);
          saveAccounts(r.accounts);
        }
      })
      .catch((e) => {
        if (live) warn(e.message);
      })
      .finally(() => {
        if (live) working(false);
      });
    return () => {
      live = false;
    };
  }, [filters]);
  async function download(file: string) {
    working(true);
    warn("");
    try {
      const blob = await call("reports/export", { ...filters, file });
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = "Finora-" + data?.current.start + "." + file;
      link.click();
      setTimeout(() => URL.revokeObjectURL(link.href), 30000);
    } catch (e) {
      warn((e as Error).message);
    } finally {
      working(false);
    }
  }
  return (
    <div className="reports">
      <div className="row report-title">
        <h2>Financial reports</h2>
        {data && (
          <div className="report-actions">
            {["pdf", "xlsx", "csv"].map((file) => (
              <button
                key={file}
                disabled={busy || dirty}
                onClick={() => download(file)}
              >
                <Download />
                {file.toUpperCase()}
              </button>
            ))}
            <button
              disabled={busy || dirty}
              onClick={() => window.print()}
              aria-label="Print report"
            >
              <Printer />
            </button>
          </div>
        )}
      </div>
      <div onChange={() => changed(true)}>
        <FiltersForm
          accounts={accounts}
          busy={busy}
          apply={apply}
          initial={initial}
        />
      </div>
      {dirty && data && (
        <p role="status">
          Run the report to apply your new filters before downloading.
        </p>
      )}
      {busy && (
        <p role="status">{data ? "Preparing download…" : "Building report…"}</p>
      )}
      {error && <p role="alert">{error}</p>}
      {data && (
        <>
          <Summary data={data} />
          {data.current.observed && <Breakdown data={data} />}
          <Plans data={data} all={filters.account === "0"} />
          <Transactions rows={data.rows} />
        </>
      )}
    </div>
  );
}
