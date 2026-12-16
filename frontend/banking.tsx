import { useEffect, useState, type FormEvent } from "react";
import { Link, NavLink, useLocation, useNavigate } from "react-router-dom";
import {
  Landmark,
  Plus,
  UploadCloud,
  ArrowUpRight,
  ShieldCheck,
  Pencil,
  CheckCircle2,
  FileText,
} from "lucide-react";
import { call } from "./api";
import "./banking.css";

type Account = {
  id: number;
  alias: string;
  bank: string;
  kind: string;
  last_four: string;
};
type Entry = {
  id: number;
  account: number;
  created: string;
  count: number;
  format: string;
  warnings: string[];
};
type Posting = {
  category: string;
  statement: number;
  account: number;
  line: number;
  date: string;
  description: string;
  reference: string;
  amount: string;
  balance: string | null;
};
type Mapping = Record<string, number>;
type Edit = { values?: Record<string, string>; choice?: string };
type Options = {
  mapping: Mapping;
  header: number;
  opening: string;
  closing: string;
  reverse: boolean;
  edits: Record<string, Edit>;
};
type Table = {
  ticket: string;
  headers: string[][];
  mapping: Mapping;
  header: number;
  profile: string;
};
type Row = {
  line: number;
  values: Record<string, string>;
  amount: string | null;
  date: string | null;
  errors: string[];
  existing: number;
  similar: boolean;
  matches: string[];
};
type Report = {
  rows: Row[];
  revision: string;
  count: number;
  ready: boolean;
  warnings: string[];
  checks: number;
  opening: string;
  closing: string;
};
const base = "/dashboard/banking";
const labels: Record<string, string> = {
  date: "Date",
  description: "Description",
  debit: "Debit",
  credit: "Credit",
  balance: "Balance",
  reference: "Reference",
  amount: "Signed amount",
  direction: "Dr / Cr",
};
const api = (path: string, body?: unknown, method?: string) =>
  call("banking/" + path, body, method);
const name = (a: Account) =>
  a.alias + " · " + a.bank + (a.last_four ? " •••• " + a.last_four : "");
function rupees(value: string) {
  const [whole, fraction] = value.split(".");
  return (
    (value.startsWith("-") ? "−" : "+") +
    "₹" +
    BigInt(whole.replace("-", "")).toLocaleString("en-IN") +
    "." +
    fraction
  );
}

export function Banking({ ledger = false }: { ledger?: boolean }) {
  const { pathname, search, state } = useLocation();
  const page = ledger
    ? "postings"
    : pathname.slice(base.length + 1) || "accounts";
  const [accounts, set] = useState<Account[]>([]),
    [history, log] = useState<Entry[]>([]),
    [posts, record] = useState<Posting[]>([]);
  const [loaded, finish] = useState(""),
    loading = loaded !== page,
    [error, say] = useState(""),
    [editing, edit] = useState<Partial<Account> | null>(null),
    [busy, lock] = useState(false);
  useEffect(() => {
    let live = true;
    finish("");
    say("");
    edit(null);
    Promise.all([
      api("accounts"),
      page === "accounts" || page === "upload"
        ? []
        : api(page === "history" ? "history" : "postings"),
    ])
      .then(([list, items]) => {
        if (live) {
          set(list);
          if (ledger) record(items);
          else log(items);
        }
      })
      .catch((e) => live && say(e.message))
      .finally(() => live && finish(page));
    return () => {
      live = false;
    };
  }, [page, ledger]);
  async function save(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    lock(true);
    say("");
    try {
      const id = editing?.id;
      const result = await api(
        id ? "accounts/" + id : "accounts",
        Object.fromEntries(new FormData(e.currentTarget)),
        id ? "PATCH" : "POST",
      );
      set(
        id
          ? accounts.map((a) => (a.id === id ? result : a))
          : [...accounts, result],
      );
      edit(null);
    } catch (e) {
      say((e as Error).message);
    } finally {
      lock(false);
    }
  }
  const find = (id: number) => accounts.find((a) => a.id === id)?.alias;
  return (
    <div className="banking">
      <div className="row">
        <h2>{ledger ? "Transactions" : "Banking"}</h2>
        {page === "accounts" && accounts.length > 0 && !editing && (
          <button className="btn" onClick={() => edit({})}>
            <Plus />
            Add account
          </button>
        )}
      </div>
      <div className="switcher">
        {[
          ["", "Accounts"],
          ["/upload", "Import statement"],
          ["/history", "Import history"],
        ].map(([path, title]) => (
          <NavLink key={title} end to={base + path}>
            {title}
          </NavLink>
        ))}
      </div>
      {error && <p role="alert">{error}</p>}
      {loading ? (
        <p role="status">Loading accounts…</p>
      ) : page === "accounts" ? (
        <>
          {(editing || !accounts.length) && (
            <form key={editing?.id} className="panel editor" onSubmit={save}>
              <div className="row">
                <i>
                  <Landmark />
                </i>
                <strong>
                  {editing?.id
                    ? "Edit account"
                    : accounts.length
                      ? "Add an account"
                      : "Add your first bank account"}
                </strong>
              </div>
              <p>
                Give your account a familiar name. Only the last four digits are
                needed for identification.
              </p>
              <div className="fields">
                <label>
                  Bank name
                  <input
                    required
                    name="bank"
                    maxLength={80}
                    defaultValue={editing?.bank}
                    list="banks"
                    placeholder="Choose or type a bank"
                  />
                </label>
                <datalist id="banks">
                  {["SBI", "HDFC", "ICICI", "Axis", "Kotak", "Canara"].map(
                    (b) => (
                      <option key={b}>{b}</option>
                    ),
                  )}
                </datalist>
                <label>
                  Alias
                  <input
                    required
                    name="alias"
                    defaultValue={editing?.alias}
                    maxLength={80}
                    placeholder="Everyday account"
                  />
                </label>
                <label>
                  Account type
                  <select name="kind" defaultValue={editing?.kind}>
                    <option value="savings">Savings</option>
                    <option value="current">Current</option>
                    <option value="other">Other</option>
                  </select>
                </label>
                <label>
                  Last four digits · optional
                  <input
                    autoComplete="off"
                    name="last_four"
                    inputMode="numeric"
                    pattern="[0-9]{4}"
                    maxLength={4}
                    defaultValue={editing?.last_four}
                    placeholder="••••"
                  />
                </label>
              </div>
              <div className="row">
                <button className="btn" disabled={busy}>
                  {busy ? "Saving…" : "Save account"}
                </button>
                {accounts.length > 0 && (
                  <button type="button" onClick={() => edit(null)}>
                    Cancel
                  </button>
                )}
              </div>
            </form>
          )}
          <div className="vault">
            {accounts.map((a) => (
              <article className="panel" key={a.id}>
                <div className="row">
                  <i>
                    <Landmark />
                  </i>
                  <button
                    aria-label={"Edit " + a.alias}
                    onClick={() => edit(a)}
                  >
                    <Pencil />
                  </button>
                </div>
                <h3>{a.alias}</h3>
                <p>
                  {a.bank} · {a.kind} {a.last_four && " •••• " + a.last_four}
                </p>
                <Link to={base + "/upload?account=" + a.id}>
                  Import statement <ArrowUpRight size={16} />
                </Link>
              </article>
            ))}
          </div>
        </>
      ) : page === "upload" ? (
        accounts.length ? (
          <Upload
            accounts={accounts}
            initial={Number(new URLSearchParams(search).get("account"))}
          />
        ) : (
          <Link to={base}>Add an account to start importing →</Link>
        )
      ) : page === "history" ? (
        <>
          {state?.message && (
            <p className="tag" role="status">
              {state.message}
            </p>
          )}
          {!history.length && !error && <p>No confirmed imports yet.</p>}
          {history.map((item) => (
            <article className="panel item" key={item.id}>
              <i>
                <FileText />
              </i>
              <div>
                <strong>
                  {find(item.account)} · {item.format.toUpperCase()}
                </strong>
                <p>
                  #{item.id} ·{" "}
                  {new Date(item.created).toLocaleString("en-IN", {
                    timeZone: "Asia/Kolkata",
                  })}{" "}
                  IST
                </p>
                {item.warnings.map((w) => (
                  <small key={w}>{w} · acknowledged </small>
                ))}
              </div>
              <b>{item.count} posted</b>
            </article>
          ))}
          <Link to="/dashboard/transactions">View transactions →</Link>
        </>
      ) : (
        <>
          <p>
            {posts.length
              ? "Latest 100 postings · INR"
              : "No transactions to display."}
          </p>
          {posts.map((p) => (
            <article key={p.statement + "-" + p.line} className="panel item">
              <div>
                <strong>{p.description}</strong>
                <p>
                  {p.date} · {find(p.account)} · Import #{p.statement}, line{" "}
                  {p.line} {p.reference} ·{" "}
                  <Link
                    to={"/dashboard/categories?month=" + p.date.slice(0, 7)}
                  >
                    {p.category}
                  </Link>
                </p>
              </div>
              <b>{rupees(p.amount)}</b>
            </article>
          ))}
        </>
      )}
    </div>
  );
}

function Upload({
  accounts,
  initial,
}: {
  accounts: Account[];
  initial: number;
}) {
  const [id, select] = useState(
    accounts.some((a) => a.id === initial) ? initial : accounts[0].id,
  );
  const [file, pick] = useState<File>(),
    [table, load] = useState<Table>(),
    [report, show] = useState<Report>();
  const [options, set] = useState<Options>({
    header: 0,
    mapping: {},
    opening: "",
    closing: "",
    reverse: false,
    edits: {},
  });
  const [busy, lock] = useState(""),
    [error, say] = useState(""),
    [dirty, mark] = useState(false),
    [ack, accept] = useState(false);
  const nav = useNavigate();
  const [offset, move] = useState(0);
  const pageSize = 20;
  function jump(index: number) {
    move(index);
    requestAnimationFrame(() =>
      document.getElementById("review-title")?.scrollIntoView(),
    );
  }
  const path = "accounts/" + id + "/";
  function update(changes: Partial<Options>, reset = false) {
    set({ ...options, ...changes, ...(reset ? { edits: {} } : {}) });
    mark(true);
    accept(false);
    say("");
    if (reset) show(undefined);
  }
  function edit(line: number, change: Edit) {
    update({
      edits: {
        ...options.edits,
        [line]: { ...options.edits[line], choice: "auto", ...change },
      },
    });
  }
  async function run(label: string, fn: () => Promise<void>) {
    lock(label);
    say("");
    try {
      await fn();
    } catch (e) {
      say((e as Error).message);
    } finally {
      lock("");
    }
  }
  function upload(e: FormEvent<HTMLFormElement>) {
    e.preventDefault();
    if (!file) return;
    const body = new FormData(e.currentTarget);
    body.set("file", file);
    e.currentTarget.reset();
    run("Reading statement…", async () => {
      const data = await api(path + "extract", body);
      if (data.imported) {
        nav(base + "/history", {
          state: {
            message:
              "Already imported as #" + data.imported.id + ". No new postings.",
          },
        });
        return;
      }
      load(data);
      pick(undefined);
      set({
        mapping: data.mapping,
        header: data.header,
        opening: "",
        closing: "",
        reverse: false,
        edits: {},
      });
    });
  }
  function review() {
    run("Checking rows…", async () => {
      const result = await api(path + "review", {
        ticket: table?.ticket,
        options,
      });
      show(result);
      const unresolved = result.rows.findIndex((r: Row) => {
        const choice = options.edits[r.line]?.choice;
        return (
          choice !== "exclude" &&
          (r.errors.length ||
            ((r.existing || r.similar) &&
              choice !== "keep" &&
              choice !== "skip"))
        );
      });
      jump(unresolved < 0 ? 0 : Math.floor(unresolved / pageSize) * pageSize);
      mark(false);
      accept(false);
    });
  }
  function confirm() {
    run("Saving transactions…", async () => {
      mark(true);
      const result = await api(path + "confirm", {
        ticket: table?.ticket,
        options,
        revision: report?.revision,
        acknowledge: ack,
      });
      nav(base + "/history", {
        replace: true,
        state: {
          message:
            "Import #" +
            result.id +
            " · " +
            result.count +
            " transactions recorded.",
        },
      });
    });
  }
  const status = <div aria-live="polite">{busy || error}</div>;
  return (
    <fieldset disabled={!!busy} className="flow">
      {!table ? (
        <form className="panel editor" onSubmit={upload}>
          <label>
            Destination account
            <select value={id} onChange={(e) => select(+e.target.value)}>
              {accounts.map((a) => (
                <option key={a.id} value={a.id}>
                  {name(a)}
                </option>
              ))}
            </select>
          </label>
          <label
            className="drop"
            onDragOver={(e) => e.preventDefault()}
            onDrop={(e) => {
              e.preventDefault();
              pick(e.dataTransfer.files[0]);
            }}
          >
            <UploadCloud size={36} />
            <strong>{file?.name || "Drop your statement here"}</strong>
            <span>PDF, CSV or XLSX · up to 2 MiB</span>
            <span className="btn outline">Browse files</span>
            <input
              aria-label="Statement file"
              type="file"
              accept=".csv,.xlsx,.pdf"
              onChange={(e) => pick(e.target.files?.[0])}
            />
          </label>
          {file?.name.toLowerCase().endsWith(".pdf") && (
            <label>
              PDF password · only if protected
              <input
                type="password"
                name="password"
                autoComplete="off"
                maxLength={256}
              />
            </label>
          )}
          <small>
            <ShieldCheck size={16} /> Files are processed locally on the server.
            Nothing posts until you confirm.
          </small>
          {status}
          <button className="btn" disabled={!file}>
            Read statement
          </button>
        </form>
      ) : (
        <>
          <div className="panel editor">
            <div className="row">
              <strong>Map columns · {table.profile.toUpperCase()}</strong>
              <button
                onClick={() => {
                  load(undefined);
                  show(undefined);
                  say("");
                }}
              >
                Start over
              </button>
            </div>
            <p>
              {name(accounts.find((a) => a.id === id)!)} · Select the header
              row. Dates use day first or ISO. Remapping clears corrections.
            </p>
            <label>
              Header row
              <select
                value={options.header}
                onChange={(e) =>
                  update({ header: +e.target.value, mapping: {} }, true)
                }
              >
                {table.headers.map((h, i) => (
                  <option key={i} value={i}>
                    {i + 1} · {h.join(" / ").slice(0, 100)}
                  </option>
                ))}
              </select>
            </label>
            <div className="maps">
              {Object.entries(labels).map(([k, v]) => (
                <label key={k}>
                  {v}
                  <select
                    value={options.mapping[k] ?? ""}
                    onChange={(e) => {
                      const mapping = { ...options.mapping };
                      if (e.target.value === "") delete mapping[k];
                      else mapping[k] = +e.target.value;
                      update({ mapping }, true);
                    }}
                  >
                    <option value="">Unmapped</option>
                    {table.headers[options.header].map((h, i) => (
                      <option key={i} value={i}>
                        {i + 1} · {h}
                      </option>
                    ))}
                  </select>
                </label>
              ))}
            </div>
            <div className="fields">
              {(["opening", "closing"] as const).map((k) => (
                <label key={k}>
                  {k === "opening" ? "Opening" : "Closing"} balance
                  <input
                    placeholder="Optional"
                    value={options[k]}
                    onChange={(e) => update({ [k]: e.target.value })}
                  />
                </label>
              ))}
            </div>
            <label className="tick">
              <input
                type="checkbox"
                checked={options.reverse}
                onChange={(e) => update({ reverse: e.target.checked })}
              />
              Newest transactions first
            </label>
            <button className="btn outline" onClick={review}>
              Preview transactions
            </button>
          </div>
          {report && (
            <>
              <div className="row">
                <h3 id="review-title">Review {report.rows.length} rows</h3>
                <span className="tag">
                  {dirty ? "Recheck needed" : report.checks + " balance checks"}
                </span>
              </div>
              <p>
                Compare each row with the statement. Keep genuine repeats
                individually. Skip an existing posting to retain its balance
                check. Excluding a row breaks the running balance check.
              </p>
              {report.rows.length > pageSize && (
                <div className="row">
                  <button
                    disabled={!offset}
                    onClick={() => jump(offset - pageSize)}
                  >
                    Previous
                  </button>
                  <span>
                    {offset + 1}–
                    {Math.min(offset + pageSize, report.rows.length)} of{" "}
                    {report.rows.length}
                  </span>
                  <button
                    disabled={offset + pageSize >= report.rows.length}
                    onClick={() => jump(offset + pageSize)}
                  >
                    Next
                  </button>
                </div>
              )}
              {report.rows.slice(offset, offset + pageSize).map((r) => {
                const action = options.edits[r.line] || {};
                return (
                  <div className="panel editor record" key={r.line}>
                    <div className="row">
                      <strong>
                        Line {r.line} · {r.date || "Check date"}
                      </strong>
                      <b>{r.amount ? rupees(r.amount) : "Check amount"}</b>
                    </div>
                    <div className="maps">
                      {Object.entries(r.values).map(([k, v]) => (
                        <label key={k}>
                          {labels[k]}
                          <textarea
                            rows={k === "description" ? 2 : 1}
                            value={action.values?.[k] ?? v}
                            onChange={(e) =>
                              edit(r.line, {
                                values: {
                                  ...action.values,
                                  [k]: e.target.value,
                                },
                              })
                            }
                          />
                        </label>
                      ))}
                    </div>
                    {!!r.errors.length && <small>{r.errors.join(". ")}</small>}
                    {(r.existing > 0 || r.similar) && (
                      <div className="notice">
                        Same date and amount · {r.existing} already posted
                        {r.similar ? " · repeated in this file" : ""}
                        {r.matches?.map((m, i) => (
                          <p key={i}>{m}</p>
                        ))}
                      </div>
                    )}
                    <label>
                      Line {r.line} decision
                      <select
                        value={action.choice || "auto"}
                        onChange={(e) =>
                          edit(r.line, { choice: e.target.value })
                        }
                      >
                        <option value="auto">
                          {r.existing || r.similar
                            ? "Choose a decision"
                            : "Import if valid"}
                        </option>
                        <option value="keep">
                          Keep as separate transaction
                        </option>
                        {!!r.existing && (
                          <option value="skip">Skip already posted</option>
                        )}
                        <option value="exclude">Exclude row</option>
                      </select>
                    </label>
                  </div>
                );
              })}
              <div className="panel editor">
                {!dirty && (
                  <>
                    <strong>
                      {report.count} selected ·{" "}
                      {report.ready
                        ? "Ready for confirmation"
                        : "Resolve issues or select rows"}
                    </strong>
                    <small>
                      Opening {report.opening || "unknown"} · Closing{" "}
                      {report.closing || "unknown"} ·{" "}
                      {report.checks
                        ? report.checks + " comparisons"
                        : "Insufficient balances to reconcile"}
                    </small>
                    {!!report.warnings.length && (
                      <label className="tick">
                        <input
                          type="checkbox"
                          checked={ack}
                          onChange={(e) => accept(e.target.checked)}
                        />
                        I reviewed these warnings — {report.warnings.join(", ")}
                      </label>
                    )}
                  </>
                )}
                {offset + pageSize < report.rows.length && (
                  <button onClick={() => jump(offset + pageSize)}>
                    Next rows
                  </button>
                )}
                {dirty || !report.ready ? (
                  <button className="btn" onClick={review}>
                    Recheck rows
                  </button>
                ) : (
                  <button
                    className="btn"
                    disabled={
                      offset + pageSize < report.rows.length ||
                      (!!report.warnings.length && !ack)
                    }
                    onClick={confirm}
                  >
                    <CheckCircle2 />
                    Confirm import
                  </button>
                )}
              </div>
            </>
          )}
          {status}
        </>
      )}
    </fieldset>
  );
}
