import { useEffect, useRef, useState, type FormEvent } from "react";
import { Link } from "react-router-dom";
import {
  Target,
  Shield,
  Car,
  House,
  Book,
  Plane,
  Laptop,
  ChartPie,
  Heart,
  Plus,
  ArrowRight,
  PiggyBank,
} from "lucide-react";
import { call } from "./api";
import { money } from "./format";
import "./goals.css";

const symbols = {
  Target,
  Shield,
  Car,
  House,
  Book,
  Plane,
  Laptop,
  Chart: ChartPie,
  Heart,
};
type Entry = {
  id: number;
  date: string;
  note: string;
  amount: string;
  posting: number | null;
};
type Goal = {
  id: number;
  version: number;
  name: string;
  description: string;
  category: string;
  icon: keyof typeof symbols;
  priority: string;
  deadline: string | null;
  status: string;
  monthly: string | null;
  target: string;
  initial: string;
  saved: string;
  remaining: string;
  percent: string;
  required: string | null;
  estimate: string | null;
  overdue: boolean;
  history: Entry[];
};
type Report = {
  items: Goal[];
  today: string;
  saved: string;
  required: string;
  surplus: string;
  shortfall: string;
  incomplete: boolean;
  categories: string[];
  icons: string[];
  priorities: string[];
  postings: {
    id: number;
    description: string;
    date: string;
    amount: string;
    available: string;
  }[];
};
type Editor = { goal?: Goal; kind?: "save" | "withdraw"; entry?: Entry };
const byDate = (a: Goal, b: Goal) =>
  (a.deadline ?? "z").localeCompare(b.deadline ?? "z");
const calendar = (day: string) =>
  new Date(day + "T00:00:00").toLocaleDateString("en-IN", {
    day: "numeric",
    month: "short",
    year: "numeric",
  });

function GoalForm({
  editor,
  data,
  close,
  save,
  error,
  busy,
}: {
  editor: Editor;
  data: Report;
  close: () => void;
  save: (body: object) => void;
  error: string;
  busy: boolean;
}) {
  const ref = useRef<HTMLDialogElement>(null);
  useEffect(() => {
    const dialog = ref.current!;
    dialog.showModal();
    return () => dialog.close();
  }, []);
  const { goal: g, kind, entry: e } = editor;
  const title = kind
    ? e
      ? "Edit entry"
      : kind === "save"
        ? "Add contribution"
        : "Withdraw savings"
    : g
      ? "Edit goal"
      : "New savings goal";
  function submit(event: FormEvent<HTMLFormElement>) {
    event.preventDefault();
    const fields = Object.fromEntries(new FormData(event.currentTarget));
    const base = { goal: g?.id, version: g?.version };
    if (kind) {
      if (e && !confirm("Save changes to this entry?")) return;
      save({
        ...base,
        ...fields,
        action: e ? "change" : "add",
        kind,
        entry: e?.id,
        confirm: !!e,
        posting: fields.posting || null,
      });
    } else
      save({
        ...base,
        ...fields,
        action: g ? "edit" : "create",
        initial: fields.initial || "0",
        monthly: fields.monthly || null,
        deadline: fields.deadline || null,
      });
  }
  const amount = (
    label: string,
    name: string,
    value?: string | null,
    required = false,
  ) => (
    <label>
      {label}
      <input
        name={name}
        defaultValue={value ?? ""}
        required={required}
        inputMode="decimal"
        pattern="[0-9]{1,16}([.][0-9]{1,2})?"
        placeholder="0.00"
        title="Enter rupees with up to two decimal places"
      />
    </label>
  );
  const select = (
    label: string,
    name: string,
    options: string[],
    value: string,
  ) => (
    <label>
      {label}
      <select name={name} defaultValue={value}>
        {options.map((x) => (
          <option key={x}>{x}</option>
        ))}
      </select>
    </label>
  );
  return (
    <dialog
      className="panel goal-dialog"
      ref={ref}
      aria-labelledby="goal-title"
      onCancel={(event) => {
        event.preventDefault();
        if (!busy) close();
      }}
    >
      <form onSubmit={submit}>
        <h3 id="goal-title">{title}</h3>
        {kind ? (
          <>
            <p>
              {g?.name} · {money(g!.saved)} saved
            </p>
            <div className="fields">
              {amount("Amount (₹)", "amount", e?.amount.replace("-", ""), true)}
              <label>
                Date
                <input
                  required
                  type="date"
                  name="date"
                  max={data.today}
                  defaultValue={e?.date ?? data.today}
                />
              </label>
            </div>
            <label>
              Note (optional)
              <input maxLength={250} name="note" defaultValue={e?.note} />
            </label>
            {kind === "save" && (
              <label>
                Link transaction (optional)
                <select name="posting" defaultValue={e?.posting ?? ""}>
                  <option value="">No linked transaction</option>
                  {e?.posting &&
                    !data.postings.some((p) => p.id === e.posting) && (
                      <option value={e.posting}>
                        Keep transaction #{e.posting}
                      </option>
                    )}
                  {data.postings.map((p) => (
                    <option key={p.id} value={p.id}>
                      #{p.id} · {p.date} · {p.description} · {money(p.amount)} ·{" "}
                      {money(p.available)} free
                    </option>
                  ))}
                </select>
                <small>
                  Latest 100 postings. Free amounts exclude existing
                  allocations, including this entry.
                </small>
              </label>
            )}
          </>
        ) : (
          <>
            <label>
              Goal name
              <input
                name="name"
                maxLength={80}
                required
                defaultValue={g?.name}
                placeholder="e.g. Emergency reserve"
              />
            </label>
            <label>
              Description (optional)
              <input
                name="description"
                maxLength={400}
                defaultValue={g?.description}
              />
            </label>
            <div className="fields">
              {amount("Target (₹)", "target", g?.target, true)}
              {amount("Initial savings (₹, optional)", "initial", g?.initial)}
              <label>
                Target date (optional)
                <input
                  name="deadline"
                  type="date"
                  defaultValue={g?.deadline ?? ""}
                />
              </label>
              {amount("Monthly target (₹, optional)", "monthly", g?.monthly)}
              {select(
                "Category",
                "category",
                data.categories,
                g?.category ?? "Custom",
              )}
              {select(
                "Priority",
                "priority",
                data.priorities,
                g?.priority ?? "Medium",
              )}
              {select("Icon", "icon", data.icons, g?.icon ?? "Target")}
            </div>
          </>
        )}
        <small>
          Virtual allocations only. No transfers or changes to your bank
          balance.
        </small>
        {error && <div role="alert">{error}</div>}
        <div className="goal-actions">
          <button className="btn" disabled={busy}>
            {busy ? "Saving…" : kind ? "Save entry" : "Save goal"}
          </button>
          <button type="button" disabled={busy} onClick={close}>
            Cancel
          </button>
        </div>
      </form>
    </dialog>
  );
}

export function Goals({ compact = false }: { compact?: boolean }) {
  const [data, setData] = useState<Report>();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [editor, setEditor] = useState<Editor>();
  const [search, setSearch] = useState("");
  const [status, setStatus] = useState("Current");
  const [order, setOrder] = useState("Target date");
  const [revision, refresh] = useState(0);
  useEffect(() => {
    let live = true;
    call("goals")
      .then((r) => {
        if (live) setData(r);
      })
      .catch((e) => {
        if (live) setError(e.message);
      });
    return () => {
      live = false;
    };
  }, [revision]);
  function edit(next?: Editor) {
    setEditor(next);
    setError("");
  }
  async function save(body: object) {
    if (busy) return;
    setBusy(true);
    setError("");
    try {
      await call("goals", body);
      if (editor && !editor.goal) {
        setStatus("Current");
        setSearch("");
      }
      setEditor(undefined);
      setData(undefined);
      refresh((v) => v + 1);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  if (!data) return <p role="status">{error || "Loading savings goals…"}</p>;
  const active = data.items.filter((g) => g.status === "Active");
  const upcoming = active
    .filter((g) => g.deadline)
    .sort(byDate)
    .slice(0, 3);
  if (compact)
    return (
      <article className="panel goal-overview">
        <div className="row">
          <h3>
            <PiggyBank /> Savings goals
          </h3>
          <Link to="/dashboard/goals">
            Manage goals <ArrowRight size={16} />
          </Link>
        </div>
        <p>
          {money(data.saved)} saved · {active.length} active · Excludes archived
          goals
        </p>
        {upcoming.length > 0 && <strong>Upcoming & overdue targets</strong>}
        {upcoming.map((g) => (
          <div className="row" key={g.id}>
            <span>
              {g.name} · {g.overdue ? "Overdue · " : ""}
              {calendar(g.deadline!)}
            </span>
            <b>{money(g.remaining)} left</b>
          </div>
        ))}
      </article>
    );
  const visible = data.items
    .filter(
      (g) =>
        (status === "All" ||
          (status === "Current"
            ? g.status !== "Archived"
            : g.status === status)) &&
        [g.name, g.description, g.category]
          .join(" ")
          .toLowerCase()
          .includes(search.trim().toLowerCase()),
    )
    .sort((a, b) =>
      order === "Priority"
        ? data.priorities.indexOf(a.priority) -
            data.priorities.indexOf(b.priority) || byDate(a, b)
        : byDate(a, b),
    );

  function card(g: Goal) {
    const Symbol = symbols[g.icon] || Target;
    const archived = g.status === "Archived";
    const percent = Number(g.percent);
    const act = (action: string, entry?: Entry) => {
      const message =
        action === "delete"
          ? "Permanently delete " +
            g.name +
            " and its entire history? This cannot be undone."
          : action === "remove"
            ? "Delete this entry permanently?"
            : "";
      if (!message || confirm(message))
        save({
          action,
          goal: g.id,
          version: g.version,
          entry: entry?.id,
          confirm: !!message,
        });
    };
    return (
      <article className="panel savings-card" key={g.id}>
        <div className="row">
          <i>
            <Symbol />
          </i>
          <span>
            {g.category} · {g.priority} priority
          </span>
          <b>{g.status}</b>
        </div>
        <div className="goal-track">
          <div>
            <h3>{g.name}</h3>
            <small>{g.description}</small>
            <strong>{money(g.saved)}</strong> of {money(g.target)}
          </div>
          <div
            className="goal-ring"
            style={{
              background:
                "conic-gradient(var(--accent) " + percent + "%,var(--edge) 0)",
            }}
          >
            <b>{percent}%</b>
          </div>
        </div>
        <div className="milestones">
          {[25, 50, 75, 100].map((m) => (
            <span className={percent >= m ? "reached" : ""} key={m}>
              {percent >= m ? "✓ " : ""}
              {m}%
            </span>
          ))}
        </div>
        <dl>
          <dt>Remaining</dt>
          <dd>{money(g.remaining)}</dd>
          <dt>{g.overdue ? "Overdue" : "Target date"}</dt>
          <dd>{g.deadline ? calendar(g.deadline) : "Flexible"}</dd>
          {g.monthly && (
            <>
              <dt>Monthly target</dt>
              <dd>{money(g.monthly)}</dd>
            </>
          )}
          {g.required && (
            <>
              <dt>{g.overdue ? "Needed now" : "Needed per month"}</dt>
              <dd>{money(g.required)}</dd>
            </>
          )}
          {g.status === "Active" && (
            <>
              <dt>Estimated finish</dt>
              <dd>{g.estimate ?? "Insufficient history"}</dd>
            </>
          )}
        </dl>
        {!archived && (
          <div className="goal-actions">
            <button
              className="btn"
              onClick={() => edit({ goal: g, kind: "save" })}
            >
              <Plus />
              Contribute
            </button>
            <button
              onClick={() => edit({ goal: g, kind: "withdraw" })}
              disabled={g.saved === "0.00"}
            >
              Withdraw
            </button>
          </div>
        )}
        <details>
          <summary>History ({g.history.length})</summary>
          <p>Initial savings · {money(g.initial)}</p>
          {g.history.map((e) => (
            <div className="allocation" key={e.id}>
              <div className="row">
                <span>{calendar(e.date)}</span>
                <b>{money(e.amount)}</b>
              </div>
              {e.note}
              {e.posting && <p>Transaction #{e.posting}</p>}
              {!archived && (
                <div className="goal-actions">
                  <button
                    onClick={() =>
                      edit({
                        goal: g,
                        entry: e,
                        kind: e.amount.startsWith("-") ? "withdraw" : "save",
                      })
                    }
                  >
                    Edit entry
                  </button>
                  <button onClick={() => act("remove", e)}>Delete entry</button>
                </div>
              )}
            </div>
          ))}
        </details>
        <div className="goal-actions">
          {!archived && (
            <button onClick={() => edit({ goal: g })}>Edit goal</button>
          )}
          <button onClick={() => act(archived ? "restore" : "archive")}>
            {archived ? "Restore" : "Archive"}
          </button>
          <button onClick={() => act("delete")}>Delete goal</button>
        </div>
      </article>
    );
  }
  return (
    <div className="planner editor savings">
      <div className="row">
        <h2>Savings Goals</h2>
        <button className="btn" onClick={() => edit({})}>
          <Plus />
          New goal
        </button>
      </div>
      <article className="panel balance-plan">
        <b>Current goals · {active.length} active</b>
        <div className="figures">
          <div>
            Saved<strong>{money(data.saved)}</strong>
          </div>
          <div>
            Needed monthly<strong>{money(data.required)}</strong>
          </div>
          <div>
            Month surplus<strong>{money(data.surplus)}</strong>
          </div>
          <div>
            Estimated gap<strong>{money(data.shortfall)}</strong>
          </div>
        </div>
        <p>
          Estimates for {data.today.slice(0, 7)} · Dated goals share this
          month’s income less expenses. Archived savings are excluded. No money
          moves.
        </p>
        {data.incomplete && (
          <p>
            Statement coverage may be incomplete. Check income and expenses
            before relying on these estimates.
          </p>
        )}
      </article>
      <details>
        <summary>How estimates work</summary>
        <p>
          Remaining savings are spread across calendar months including this one
          and the target month. Overdue amounts are due now. The gap compares
          the total needed with positive surplus. Finish estimates use average
          net contributions over up to three previous months since your first
          entry, including quiet months. Initial savings and optional targets do
          not predict transfers.
        </p>
      </details>
      <div className="goal-filter">
        <label>
          Search goals
          <input
            type="search"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            placeholder="Name or category"
          />
        </label>
        <label>
          Status
          <select
            aria-label="Status"
            value={status}
            onChange={(e) => setStatus(e.target.value)}
          >
            {["Current", "Active", "Completed", "Archived", "All"].map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Sort by
          <select
            aria-label="Sort by"
            value={order}
            onChange={(e) => setOrder(e.target.value)}
          >
            <option>Target date</option>
            <option>Priority</option>
          </select>
        </label>
      </div>
      {!editor && error && <div role="alert">{error}</div>}
      <fieldset disabled={busy}>
        <legend>Goals</legend>
        <div className="goal-list">{visible.map(card)}</div>
        {!visible.length && (
          <article className="panel">
            {data.items.length
              ? "No matching goals. Try another status or search."
              : "Create your first goal to track savings and milestones."}
          </article>
        )}
      </fieldset>
      {editor && (
        <GoalForm
          editor={editor}
          close={() => edit()}
          data={data}
          save={save}
          busy={busy}
          error={error}
        />
      )}
    </div>
  );
}
