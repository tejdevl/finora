import { useEffect, useRef, useState } from "react";
import { Link, useLocation } from "react-router-dom";
import {
  Bell,
  ArrowRight,
  CalendarClock,
  ChartPie,
  CheckCheck,
  FileCheck2,
  Files,
  Landmark,
  Mail,
  MailOpen,
  RefreshCw,
  Search,
  ShieldCheck,
  SlidersHorizontal,
  Target,
  Trash2,
  TrendingUp,
  Trophy,
} from "lucide-react";
import { call } from "./api";
import "./notifications.css";

const types = {
  budget: ["Budget limits", ChartPie, "Budgets"],
  income: ["Income review", Landmark, "Income Analysis"],
  payment: ["Payment reminders", CalendarClock, "Recurring expenses"],
  price: ["Price increases", TrendingUp, "Recurring expenses"],
  milestone: ["Savings milestones", Trophy, "Savings goals"],
  deadline: ["Goal deadlines", Target, "Savings goals"],
  statement: ["Statement imports", FileCheck2, "Banking"],
  summary: ["Monthly summaries", Files, "Reports"],
  spending: ["Unusual spending", ChartPie, "Reports"],
  security: ["Account security", ShieldCheck, "Security"],
} as const;
type Kind = keyof typeof types;
const kinds = Object.keys(types) as Kind[];
type Settings = Record<Exclude<Kind, "security">, boolean> & {
  days: number;
  threshold: number;
};
type Item = {
  id: number;
  title: string;
  message: string;
  link: string;
  kind: Kind;
  severity: string;
  created: string;
  read: boolean;
};
type Preview = { unread: number; items: Item[] };
type Inbox = Preview & { total: number; page: number; settings: Settings };
const center = "/dashboard/notifications";
const updated = "finora-alerts";
const time = new Intl.DateTimeFormat("en-IN", {
  dateStyle: "medium",
  timeStyle: "short",
  timeZone: "Asia/Kolkata",
});
function Icon({ item }: { item: Item }) {
  const Symbol = types[item.kind][1];
  return (
    <i className={"notice-icon " + item.severity}>
      <Symbol size={20} aria-hidden />
    </i>
  );
}

export function AlertBell() {
  const [data, set] = useState<Preview>(),
    [open, toggle] = useState(false),
    [error, fail] = useState(false);
  const { pathname } = useLocation();
  const box = useRef<HTMLDivElement>(null);
  useEffect(() => toggle(false), [pathname]);
  useEffect(() => {
    let active = true,
      busy = false,
      queued = false,
      timer: number;
    async function poll() {
      clearTimeout(timer);
      if (!active || document.hidden) return;
      if (busy) {
        queued = true;
        return;
      }
      busy = true;
      try {
        const result = await call("notifications");
        if (active) {
          set(result);
          fail(false);
        }
      } catch {
        if (active) fail(true);
      } finally {
        busy = false;
        if (active && !document.hidden)
          timer = window.setTimeout(poll, queued ? 0 : 45000);
        queued = false;
      }
    }
    poll();
    document.addEventListener("visibilitychange", poll);
    window.addEventListener(updated, poll);
    return () => {
      active = false;
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", poll);
      window.removeEventListener(updated, poll);
    };
  }, []);
  useEffect(() => {
    function outside(e: PointerEvent) {
      if (!box.current?.contains(e.target as Node)) toggle(false);
    }
    if (open) document.addEventListener("pointerdown", outside);
    return () => document.removeEventListener("pointerdown", outside);
  }, [open]);
  return (
    <div
      className="alert-bell"
      ref={box}
      onKeyDown={(e) => {
        if (e.key === "Escape") {
          toggle(false);
          box.current?.querySelector("button")?.focus();
        }
      }}
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) toggle(false);
      }}
    >
      <button
        type="button"
        aria-expanded={open}
        aria-label={
          "Notifications" + (data ? ", " + data.unread + " unread" : "")
        }
        onClick={() => {
          if (!open) window.dispatchEvent(new Event(updated));
          toggle(!open);
        }}
      >
        <Bell />
        {!!data?.unread && <b>{data.unread > 99 ? "99+" : data.unread}</b>}
      </button>
      {open && (
        <div className="panel alert-menu">
          <strong>Unread notifications</strong>
          {error ? (
            <p role="alert">Couldn’t refresh alerts.</p>
          ) : !data ? (
            <p role="status">Checking…</p>
          ) : !data.unread ? (
            <p>You’re all caught up.</p>
          ) : (
            data.items.map((n) => (
              <Link key={n.id} to={n.link} onClick={() => toggle(false)}>
                <Icon item={n} />
                <span>
                  {n.title}
                  <small>{time.format(new Date(n.created))} IST</small>
                </span>
              </Link>
            ))
          )}
          <Link to={center} onClick={() => toggle(false)}>
            View all notifications <ArrowRight size={16} />
          </Link>
        </div>
      )}
    </div>
  );
}

const initial = { status: "all", kind: "all", search: "", page: 1 };
export function NotificationCenter() {
  const [data, set] = useState<Inbox>(),
    [filters, filter] = useState(initial),
    [query, type] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [note, say] = useState("");
  const [prefs, edit] = useState<Settings>();
  const pending = useRef(false);
  async function run(
    action = "list",
    values: Record<string, unknown> = {},
    next = filters,
  ) {
    if (pending.current) return;
    pending.current = true;
    wait(true);
    fail("");
    say("");
    try {
      let message = "";
      if (action === "check") {
        const { created } = await call("notifications/check", {});
        message = created ? created + " new alerts added." : "No new alerts.";
      }
      const result: Inbox = await call("notifications", {
        ...next,
        ...values,
        action: action === "check" ? "list" : action,
      });
      set(result);
      filter({ ...next, page: result.page });
      if (action === "preferences") {
        edit(undefined);
        message = "Preferences saved.";
      }
      say(message);
      window.dispatchEvent(new Event(updated));
    } catch (e) {
      fail(e instanceof Error ? e.message : "Unable to open notifications.");
    } finally {
      pending.current = false;
      wait(false);
    }
  }
  useEffect(() => {
    run();
  }, []);
  const change = (patch: Partial<typeof filters>) =>
    run("list", {}, { ...filters, page: 1, ...patch });
  return (
    <div className="inbox" aria-busy={busy}>
      <div className="notice-tools">
        <h2>Notifications</h2>
        <button disabled={busy} onClick={() => run("check")}>
          <RefreshCw />
          Check now
        </button>
        <button
          disabled={busy || !data}
          aria-expanded={!!prefs}
          onClick={() => edit(prefs ? undefined : data?.settings)}
        >
          <SlidersHorizontal />
          Preferences
        </button>
      </div>
      {busy && <small role="status">Updating notifications…</small>}
      {error && (
        <div role="alert">
          {error} <button onClick={() => run()}>Reload</button>
        </div>
      )}
      {note && <p role="status">{note}</p>}
      {prefs && (
        <form
          className="panel alert-prefs"
          onSubmit={(e) => {
            e.preventDefault();
            run("preferences", { settings: prefs });
          }}
        >
          <h3>In-app alerts</h3>
          <p>
            Choose which new updates appear here. Security alerts are always
            enabled.
          </p>
          <div>
            {kinds.map((k) => (
              <label key={k}>
                <input
                  type="checkbox"
                  disabled={busy || k === "security"}
                  checked={k === "security" || prefs[k]}
                  onChange={(e) => edit({ ...prefs, [k]: e.target.checked })}
                />
                {types[k][0]}
              </label>
            ))}
          </div>
          <div>
            <label>
              Budget threshold
              <select
                disabled={busy || !prefs.budget}
                value={prefs.threshold}
                onChange={(e) =>
                  edit({ ...prefs, threshold: Number(e.target.value) })
                }
              >
                {[70, 80, 90].map((v) => (
                  <option value={v} key={v}>
                    {v}%
                  </option>
                ))}
              </select>
            </label>
            <label>
              Remind me
              <select
                disabled={busy || !prefs.payment}
                value={prefs.days}
                onChange={(e) =>
                  edit({ ...prefs, days: Number(e.target.value) })
                }
              >
                {[1, 3, 7].map((v) => (
                  <option value={v} key={v}>
                    {v} day{v === 1 ? "" : "s"} before
                  </option>
                ))}
              </select>
            </label>
          </div>
          <p>
            Enable reminders on individual bills in Recurring expenses.
            Scheduled checks also run when you choose Check now.
          </p>
          <button className="btn" disabled={busy}>
            Save preferences
          </button>
        </form>
      )}
      {data && (
        <div className="panel alert-list">
          <div className="notice-tools">
            {["all", "unread", "read"].map((status) => (
              <button
                key={status}
                disabled={busy}
                aria-pressed={filters.status === status}
                onClick={() => change({ status })}
              >
                {status[0].toUpperCase() + status.slice(1)}
                {status === "unread" ? " (" + data.unread + ")" : ""}
              </button>
            ))}
            <button disabled={busy || !data.unread} onClick={() => run("all")}>
              <CheckCheck />
              Mark all read
            </button>
          </div>
          <form
            className="notice-tools"
            onSubmit={(e) => {
              e.preventDefault();
              change({ search: query.trim() });
            }}
          >
            <input
              type="search"
              placeholder="Search notifications"
              aria-label="Search notifications"
              maxLength={100}
              value={query}
              onChange={(e) => type(e.target.value)}
            />
            <button aria-label="Search" disabled={busy}>
              <Search />
            </button>
            <select
              aria-label="Notification type"
              disabled={busy}
              value={filters.kind}
              onChange={(e) => change({ kind: e.target.value })}
            >
              <option value="all">All types</option>
              {kinds.map((k) => (
                <option key={k} value={k}>
                  {types[k][0]}
                </option>
              ))}
            </select>
          </form>
          {data.items.map((n) => (
            <article key={n.id} className={n.read ? "" : "fresh"}>
              <Icon item={n} />
              <div>
                <small>
                  {n.read ? "Read" : "Unread"} · {n.severity} ·{" "}
                  <time dateTime={n.created}>
                    {time.format(new Date(n.created))} IST
                  </time>
                </small>
                <h3>{n.title}</h3>
                <p>{n.message}</p>
                <div className="notice-tools">
                  <Link to={n.link}>
                    {types[n.kind][2]} <ArrowRight size={15} />
                  </Link>
                  <button
                    disabled={busy}
                    onClick={() =>
                      run(n.read ? "unread" : "read", { id: n.id })
                    }
                  >
                    {n.read ? <Mail /> : <MailOpen />}Mark{" "}
                    {n.read ? "unread" : "read"}
                  </button>
                  <button
                    disabled={busy}
                    aria-label={"Delete " + n.title}
                    onClick={() => {
                      if (
                        window.confirm("Permanently delete this notification?")
                      )
                        run("delete", { id: n.id, confirm: true });
                    }}
                  >
                    <Trash2 />
                  </button>
                </div>
              </div>
            </article>
          ))}
          {!data.total && (
            <div className="alert-empty">
              <Bell />
              <h3>
                {filters.kind === "all" &&
                !filters.search &&
                filters.status === "all"
                  ? "No notifications yet"
                  : "No matching notifications"}
              </h3>
              <p>Try Check now or review your filters and preferences.</p>
            </div>
          )}
          {data.total > 10 && (
            <div className="notice-tools">
              <button
                disabled={busy || data.page === 1}
                onClick={() => change({ page: data.page - 1 })}
              >
                Previous
              </button>
              Page {data.page} of {Math.ceil(data.total / 10)}
              <button
                disabled={busy || data.page * 10 >= data.total}
                onClick={() => change({ page: data.page + 1 })}
              >
                Next
              </button>
            </div>
          )}
        </div>
      )}
    </div>
  );
}
