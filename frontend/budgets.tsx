import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { Wallet, Sparkles, Copy, ArrowUpRight } from "lucide-react";
import { call } from "./api";
import { currentMonth, money } from "./format";
import "./budgets.css";

type Allocation = { category: string; limit: string };
type Usage = {
  limit: string;
  spent: string;
  remaining: string;
  overspent: string;
  percent: string | null;
  warning: number;
};
type Snapshot = {
  month: string;
  expenses: string;
  spending: Record<string, string>;
  incomplete: boolean;
  observed: boolean;
};
type Plan = Snapshot & {
  categories: string[];
  items: (Usage & Allocation & { recurring: boolean; series: string | null })[];
  summary:
    | (Usage & {
        daily: string | null;
        pace: string | null;
        overall: boolean;
        outside: string;
      })
    | null;
  history: Snapshot[];
  confirmed: string;
  copyable: string[];
  skipped: string[];
  suggestions: (Allocation & { average: string })[];
  dismissed: string[];
};
type Save = (body: Record<string, unknown>) => Promise<void>;

function Meter({ item }: { item: Usage }) {
  const ratio =
    item.percent === null ? (item.warning ? 100 : 0) : Number(item.percent);
  return (
    <div className="meter" data-level={item.warning}>
      <div className="track" aria-hidden="true">
        <div style={{ width: Math.min(100, ratio) + "%" }} />
      </div>
      <div className="row">
        <b>
          {item.percent === null ? "Zero limit" : item.percent + "% used"} ·{" "}
          {item.overspent !== "0.00"
            ? "Over limit"
            : item.warning === 100
              ? "Limit reached"
              : item.warning === 90
                ? "90% alert"
                : item.warning === 75
                  ? "75% alert"
                  : "Within limit"}
        </b>
        <span>
          {item.overspent !== "0.00"
            ? money(item.overspent) + " overspent"
            : money(item.remaining) + " remaining"}
        </span>
      </div>
    </div>
  );
}

function Overview({ data, compact }: { data: Plan; compact: boolean }) {
  const item = data.summary;
  return (
    <article className="panel balance-plan">
      <div className="row">
        <b className="plan-title">
          <Wallet size={19} />
          {item?.overall
            ? "Overall budget"
            : item
              ? "Budgeted categories"
              : "Monthly budget"}{" "}
          · {data.month}
        </b>
        {compact && (
          <Link to="/dashboard/budgets">
            Manage budgets <ArrowUpRight size={16} />
          </Link>
        )}
      </div>
      {item ? (
        <>
          <div className="figures">
            {[
              ["Allocated", item.limit],
              ["Spent", item.spent],
              ["Remaining", item.remaining],
              ["Overspent", item.overspent],
            ].map(([label, value]) => (
              <div key={label}>
                {label}
                <strong>{money(value)}</strong>
              </div>
            ))}
          </div>
          <Meter item={item} />
          {!item.overall && (
            <p>
              {money(item.outside)} in other expenses is outside these limits.
              Remaining is pooled across budgeted categories.
            </p>
          )}
          {data.items.some((i) => i.category !== "Overall" && i.warning) && (
            <p>
              Category alerts ·{" "}
              {data.items
                .filter((i) => i.category !== "Overall" && i.warning)
                .map((i) => i.category)
                .join(", ")}
            </p>
          )}
        </>
      ) : (
        <p>
          No limits set. Classified spending totals{" "}
          <b>{money(data.expenses)}</b> across all accounts.
        </p>
      )}
      {data.incomplete && (
        <p>
          Incomplete coverage · Statement dates may leave gaps. Spending is an
          estimate.
        </p>
      )}
    </article>
  );
}

function LimitForm({
  data,
  save,
  edit,
  initial,
  cancel,
}: {
  data: Plan;
  save: Save;
  edit?: boolean;
  initial?: Allocation;
  cancel?: () => void;
}) {
  const available = data.categories.filter(
    (c) => !data.items.some((i) => i.category === c),
  );
  if (!edit && !available.length) return null;
  return (
    <form
      className="limit-fields"
      onSubmit={(e) => {
        e.preventDefault();
        const values = new FormData(e.currentTarget);
        void save({
          action: edit ? "edit" : "create",
          category: initial?.category ?? values.get("category"),
          limit: values.get("limit"),
          recurring: values.get("scope") === "series",
        });
      }}
    >
      {initial ? (
        <b>{initial.category}</b>
      ) : (
        <label>
          Budget
          <select name="category">
            {available.map((c) => (
              <option key={c}>{c}</option>
            ))}
          </select>
        </label>
      )}
      <label>
        Limit in INR
        <input
          name="limit"
          required
          inputMode="decimal"
          pattern="[0-9]{1,16}([.][0-9]{1,2})?"
          placeholder="0.00"
          defaultValue={initial?.limit}
        />
      </label>
      <label>
        Applies to
        <select name="scope">
          <option value="monthly">This month only</option>
          <option value="series">This and following months</option>
        </select>
      </label>
      <button className="btn">
        {edit ? "Save changes" : initial ? "Accept" : "Add budget"}
      </button>
      {cancel && (
        <button type="button" onClick={cancel}>
          Cancel
        </button>
      )}
    </form>
  );
}

function Trends({ data }: { data: Plan }) {
  const bars = (rows: [string, string | null][]) => {
    const peak = Math.max(1, ...rows.map(([, v]) => Number(v)));
    return rows.map(([k, v]) => (
      <div className="trend" key={k}>
        <div className="row">
          <span>{k}</span>
          <b>{v === null ? "No postings" : money(v)}</b>
        </div>
        <div className="track" aria-hidden="true">
          <div style={{ width: (100 * Number(v)) / peak + "%" }} />
        </div>
      </div>
    ));
  };
  return (
    <div className="plan-pair">
      <article className="panel">
        <h3>Category spending</h3>
        <p>All expenses · {money(data.expenses)}</p>
        {Object.keys(data.spending).length ? (
          bars(Object.entries(data.spending))
        ) : (
          <p>No classified expenses this month.</p>
        )}
        <Link to={"/dashboard/categories?month=" + data.month}>
          Review categories →
        </Link>
      </article>
      <article className="panel">
        <h3>Monthly comparison</h3>
        <p>All expenses · * incomplete coverage</p>
        {bars(
          [...data.history, data].map((m) => [
            m.month + (m.incomplete ? " *" : ""),
            m.observed ? m.expenses : null,
          ]),
        )}
      </article>
    </div>
  );
}

function Details({ data, save }: { data: Plan; save: Save }) {
  const [edit, setEdit] = useState("");
  const observed = data.history.filter((m) => m.observed);
  return (
    <>
      {data.summary && (
        <div className="plan-pair">
          <article className="panel">
            <b>Daily allowance · estimate</b>
            <strong>
              {data.summary.daily === null
                ? "Month ended"
                : money(data.summary.daily)}
            </strong>
            <small>
              Remaining funds divided by days left, including today.
            </small>
          </article>
          <article className="panel">
            <b>Spending pace · estimate</b>
            <strong>
              {data.summary.pace === null
                ? "Upcoming"
                : money(data.summary.pace) + " / day"}
            </strong>
            <small>Tracked spending divided by elapsed calendar days.</small>
          </article>
        </div>
      )}
      <article className="panel">
        <div className="row">
          <h3>Spending limits</h3>
          {data.copyable.length > 0 && (
            <button
              onClick={() => {
                if (
                  confirm(
                    "Copy missing limits for " +
                      data.copyable.join(", ") +
                      " into " +
                      data.month +
                      " only?",
                  )
                )
                  void save({ action: "copy" });
              }}
            >
              <Copy />
              Copy previous month
            </button>
          )}
        </div>
        <p>
          Overall covers all expenses. Category limits are tracked separately.
          Recurring changes apply until the next series change and keep other
          monthly overrides.
        </p>
        <LimitForm data={data} save={save} />
        {data.items.map((i) => {
          const category = i.category;
          return (
            <div key={category} className="limit-row">
              <div className="row">
                <b>
                  {category} · {money(i.spent)} of {money(i.limit)}
                </b>
                <small>
                  {i.recurring
                    ? "Recurring"
                    : i.series
                      ? "Monthly override · usual " + money(i.series)
                      : "One month"}
                </small>
              </div>
              <Meter item={i} />
              {edit === category ? (
                <LimitForm
                  data={data}
                  initial={i}
                  edit
                  save={save}
                  cancel={() => setEdit("")}
                />
              ) : (
                <div className="plan-actions">
                  <button
                    aria-label={"Edit " + category}
                    onClick={() => setEdit(category)}
                  >
                    Edit
                  </button>
                  <button
                    aria-label={"Delete " + category}
                    onClick={() => {
                      if (
                        confirm(
                          "Delete " +
                            category +
                            " for " +
                            data.month +
                            " only?",
                        )
                      )
                        void save({ action: "delete", category });
                    }}
                  >
                    Delete this month
                  </button>
                  {i.series && !i.recurring && (
                    <button
                      onClick={() => void save({ action: "reset", category })}
                    >
                      Use recurring limit
                    </button>
                  )}
                  {i.series && (
                    <button
                      onClick={() => {
                        if (
                          confirm(
                            "Delete " +
                              category +
                              " this month and stop recurrence? Future overrides and later series changes stay in place.",
                          )
                        )
                          void save({
                            action: "delete",
                            category,
                            recurring: true,
                          });
                      }}
                    >
                      Stop from this month
                    </button>
                  )}
                </div>
              )}
            </div>
          );
        })}
        {data.skipped.map((category) => (
          <button
            key={category}
            onClick={() => void save({ action: "reset", category })}
          >
            Restore recurring {category}
          </button>
        ))}
      </article>
      <Trends data={data} />
      <article className="panel ideas">
        <h3 className="plan-title">
          <Sparkles size={20} />
          Suggested limits
        </h3>
        <p>
          Estimates average expenses across {observed.length} of the previous 3
          months with postings. Months without postings are omitted.{" "}
          {data.confirmed === "0.00"
            ? "No confirmed income this month. Estimates use spending alone."
            : "Confirmed income of " +
              money(data.confirmed) +
              " caps the overall estimate and scales category averages proportionally."}
        </p>
        {observed.length < 3 && (
          <p>
            <b>Insufficient history for a full three-month average.</b>
          </p>
        )}
        {data.history.some((h) => h.incomplete) && (
          <p>Incomplete statement coverage may understate spending.</p>
        )}
        {data.suggestions.length === 0 && <p>No new suggestions available.</p>}
        {data.suggestions.map((s) => (
          <div className="limit-row" key={s.category}>
            <div className="row">
              <span>
                Average {money(s.average)} · Suggested {money(s.limit)}
              </span>
              <button
                aria-label={"Dismiss " + s.category}
                onClick={() =>
                  void save({ action: "dismiss", category: s.category })
                }
              >
                Dismiss
              </button>
            </div>
            <LimitForm data={data} initial={s} save={save} />
          </div>
        ))}
        {data.dismissed.map((category) => (
          <button
            key={category}
            onClick={() => void save({ action: "restore", category })}
          >
            Show {category} suggestion
          </button>
        ))}
      </article>
    </>
  );
}

export function Budgets({ compact = false }: { compact?: boolean }) {
  const [month, select] = useState(currentMonth);
  const [data, set] = useState<Plan>();
  const [error, warn] = useState("");
  const [busy, lock] = useState(false);
  const [version, reload] = useState(0);
  const path = "budgets/" + month;
  useEffect(() => {
    let active = true;
    set(undefined);
    warn("");
    if (month)
      call(path)
        .then((r) => {
          if (active) set(r);
        })
        .catch((e) => {
          if (active) warn(e.message);
        });
    return () => {
      active = false;
    };
  }, [path, version]);
  const save: Save = async (body) => {
    lock(true);
    warn("");
    try {
      await call(path, body);
      reload((n) => n + 1);
    } catch (e) {
      warn((e as Error).message);
    } finally {
      lock(false);
    }
  };
  return (
    <div className="planner editor" aria-busy={busy}>
      {!compact && (
        <div className="row">
          <h2>Budgets</h2>
          <label>
            Month
            <input
              type="month"
              min="0002-01"
              max="9998-12"
              value={month}
              disabled={busy}
              onChange={(e) => select(e.target.value)}
            />
          </label>
        </div>
      )}
      {error && (
        <div role="alert">
          {error}
          <button onClick={() => reload((n) => n + 1)}>Reload</button>
        </div>
      )}
      {!month ? (
        <p>Select a month.</p>
      ) : data?.month === month ? (
        <>
          <Overview data={data} compact={compact} />
          {!compact && (
            <fieldset disabled={busy}>
              <legend>Manage monthly budgets</legend>
              <Details key={month + version} data={data} save={save} />
            </fieldset>
          )}
        </>
      ) : (
        !error && <p role="status">Loading budgets…</p>
      )}
      {busy && <div role="status">Saving budget…</div>}
    </div>
  );
}
