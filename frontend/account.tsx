import {
  createContext,
  useContext,
  useEffect,
  useState,
  type ReactNode,
} from "react";
import { Link, Navigate, useNavigate } from "react-router-dom";
import {
  LockKeyhole,
  UserRound,
  Plus,
  Trash2,
  LogOut,
  Wallet,
  Coins,
  ChartNoAxesCombined,
} from "lucide-react";
import { call, restore } from "./api";
import "./account.css";

import { Contours } from "./finish";

type Source = { name: string; amount: string | null; frequency: string };
type Person = {
  email: string;
  name: string;
  theme: string;
  currency: string;
  occupation: string;
  salary: string | null;
  savings_target: string | null;
  completed: boolean;
  avatar: string;
  sources: Source[];
};
const Context = createContext<{
  user: Person | null;
  set: (p: Person | null) => void;
}>({ user: null, set: () => {} });
export const useSession = () => useContext(Context);
export function Session({ children }: { children: ReactNode }) {
  const [user, set] = useState<Person | null>(null),
    [loading, wait] = useState(true);
  useEffect(() => {
    const expire = () => set(null);
    window.addEventListener("expired", expire);
    restore()
      .then(() => call("me"))
      .then(set)
      .catch(expire)
      .finally(() => wait(false));
    return () => window.removeEventListener("expired", expire);
  }, []);
  return (
    <Context.Provider value={{ user, set }}>
      {loading ? (
        <p role="status" className="wrap">
          Opening Finora…
        </p>
      ) : (
        children
      )}
    </Context.Provider>
  );
}
export function Private({ children }: { children: ReactNode }) {
  return useSession().user ? children : <Navigate replace to="/login" />;
}
function useTask() {
  const [busy, loading] = useState(false),
    [message, say] = useState("");
  async function run(fn: () => Promise<void>) {
    loading(true);
    say("");
    try {
      await fn();
    } catch (e) {
      say((e as Error).message);
    } finally {
      loading(false);
    }
  }
  return {
    run,
    busy,
    say,
    feedback: <p role="status">{busy ? "Please wait…" : message}</p>,
  };
}
export function SignOut() {
  const { set } = useSession(),
    { busy, run, feedback } = useTask(),
    nav = useNavigate();
  return (
    <>
      <button
        className="exit"
        aria-label="Sign out"
        title="Sign out"
        disabled={busy}
        onClick={() =>
          run(async () => {
            await call("logout", {});
            set(null);
            nav("/login", { replace: true });
          })
        }
      >
        <LogOut size={19} />
        <span>Sign out</span>
      </button>
      {feedback}
    </>
  );
}
const pages = {
  login: ["Welcome back", "Sign in"],
  register: ["Create your account", "Register"],
  verify: ["Verify your email", "Confirm email"],
  resend: ["Request verification", "Send verification link"],
  forgot: ["Forgot your password?", "Send reset link"],
  reset: ["Choose a new password", "Reset password"],
  change: ["Account security", "Change password"],
};
export function Auth({ mode }: { mode: keyof typeof pages }) {
  const { user, set } = useSession(),
    nav = useNavigate(),
    { run, busy, feedback, say } = useTask();
  const [title, action] = pages[mode],
    login = mode === "login",
    change = mode === "change",
    verify = mode === "verify",
    emailOnly = mode === "forgot" || mode === "resend",
    reset = mode === "reset";
  const [uid, token] = useState(() => location.hash.slice(1).split("/"))[0];
  useEffect(() => {
    if (reset || verify) history.replaceState(null, "", location.pathname);
  }, [reset, verify]);
  if (user && (login || mode === "register"))
    return (
      <Navigate to={user.completed ? "/dashboard" : "/onboarding"} replace />
    );
  return (
    <main className="auth credentials">
      <div className="welcome-art">
        <Contours />
        <ChartNoAxesCombined size={36} />
        <strong>
          Personal finance,
          <br />
          in one place.
        </strong>
        <p>
          Review your statements, track spending and plan for the months ahead.
        </p>
      </div>
      <form
        className="panel editor"
        onSubmit={(e) => {
          e.preventDefault();
          const form = e.currentTarget;
          const data = Object.fromEntries(new FormData(form));
          run(async () => {
            if (data.confirm !== undefined && data.confirm !== data.password)
              throw Error("Passwords must match.");
            delete data.confirm;
            const result = await call(
              mode,
              reset || verify ? { ...data, uid, token } : data,
            );
            form.reset();
            if (login) {
              const me = await call("me");
              set(me);
              nav(me.completed ? "/dashboard" : "/onboarding", {
                replace: true,
              });
            } else if (change || reset) {
              set(null);
              nav("/login", { replace: true });
            } else say(result.detail);
          });
        }}
      >
        <i>
          <LockKeyhole />
        </i>
        <h2>{title}</h2>
        {!reset && !verify && !change && (
          <label>
            Email address
            <input type="email" name="email" autoComplete="email" required />
          </label>
        )}
        {change && (
          <label>
            Current password
            <input
              type="password"
              name="current"
              required
              autoComplete="current-password"
            />
          </label>
        )}
        {!emailOnly && (
          <label>
            {login || verify ? "Password" : "New password"}
            <input
              name="password"
              type="password"
              required
              minLength={login ? 1 : 12}
              maxLength={256}
              autoComplete={
                login || verify ? "current-password" : "new-password"
              }
            />
          </label>
        )}
        {!login && !emailOnly && !verify && (
          <>
            <small>
              Use 12 or more characters. Avoid common phrases and personal
              details.
            </small>
            <label>
              Confirm password
              <input
                type="password"
                name="confirm"
                required
                autoComplete="new-password"
              />
            </label>
          </>
        )}
        {feedback}
        <button className="btn" disabled={busy}>
          {action}
        </button>
        {login ? (
          <>
            <Link to="/forgot">Forgot password?</Link>
            <Link to="/resend">Resend verification email</Link>
            <Link to="/register">Create an account</Link>
          </>
        ) : (
          <Link to={change ? "/dashboard" : "/login"}>
            {change ? "Back to dashboard" : "Sign in"}
          </Link>
        )}
      </form>
    </main>
  );
}
export function Profile({ start = false }: { start?: boolean }) {
  const { user, set } = useSession(),
    [p, edit] = useState(user!),
    nav = useNavigate(),
    { busy, run, feedback, say } = useTask();
  const update = (patch: Partial<Person>) => edit({ ...p, ...patch });
  function source(i: number, patch: Partial<Source>) {
    update({
      sources: p.sources.map((v, j) => (j === i ? { ...v, ...patch } : v)),
    });
  }
  return (
    <main className="auth">
      <form
        className="panel editor wide"
        onSubmit={(e) => {
          e.preventDefault();
          run(async () => {
            const { email, currency, avatar, ...values } = p;
            const saved = await call(
              "me",
              { ...values, completed: true },
              "PATCH",
            );
            edit(saved);
            set(saved);
            if (start) nav("/dashboard");
            else say("Profile saved.");
          });
        }}
      >
        <div className="row">
          <span className="tag">
            {start ? "Optional setup" : "Your account"}
          </span>
          <Link to="/dashboard">{start ? "Skip for now" : "Dashboard"}</Link>
        </div>
        <h2>{start ? "Make Finora yours" : "Profile & preferences"}</h2>
        <p>
          {p.email} · {p.currency}
        </p>
        {!start && (
          <div className="row">
            {p.avatar ? (
              <img
                className="portrait"
                src={"data:image/jpeg;base64," + p.avatar}
                alt="Profile"
              />
            ) : (
              <i>
                <UserRound />
              </i>
            )}
            <label>
              Profile photo · JPEG or PNG, up to 2 MB
              <input
                type="file"
                accept="image/png,image/jpeg"
                disabled={busy}
                onChange={(e) => {
                  const file = e.target.files?.[0];
                  if (!file) return;
                  run(async () => {
                    if (file.size > 2097152)
                      throw Error("Maximum file size is 2 MB.");
                    const body = new FormData();
                    body.append("avatar", file);
                    const saved = await call("avatar", body);
                    set(saved);
                    update({ avatar: saved.avatar });
                    say("Photo updated.");
                  });
                }}
              />
            </label>
          </div>
        )}
        <div className="fields">
          <label>
            Display name
            <input
              maxLength={150}
              value={p.name}
              onChange={(e) => update({ name: e.target.value })}
            />
          </label>
          <label>
            Theme
            <select
              value={p.theme}
              onChange={(e) => update({ theme: e.target.value })}
            >
              {["system", "light", "dark"].map((v) => (
                <option key={v}>{v}</option>
              ))}
            </select>
          </label>
        </div>
        <h3>
          <Wallet size={19} />
          Financial profile
        </h3>
        <p>
          All fields are optional. Estimates stay separate from actual income
          and never create transactions.
        </p>
        <div className="fields">
          <label>
            Income situation
            <select
              value={p.occupation}
              onChange={(e) => update({ occupation: e.target.value })}
            >
              <option value="">Prefer to skip</option>
              {[
                "salaried",
                "student",
                "freelancer",
                "business",
                "variable",
                "none",
              ].map((v) => (
                <option key={v} value={v}>
                  {v === "none" ? "No income" : v}
                </option>
              ))}
            </select>
          </label>
          {(["salary", "savings_target"] as const).map((k) => (
            <label key={k}>
              {k === "salary"
                ? "Expected monthly salary"
                : "Monthly savings target"}{" "}
              (₹)
              <input
                type="number"
                min="0"
                step=".01"
                value={p[k] ?? ""}
                onChange={(e) => update({ [k]: e.target.value || null })}
              />
            </label>
          ))}
        </div>
        <h3>
          <Coins size={19} />
          Additional expected income
        </h3>
        {p.sources.map((v, i) => (
          <div className="source" key={i}>
            <label>
              Source
              <input
                maxLength={80}
                value={v.name}
                onChange={(e) => source(i, { name: e.target.value })}
              />
            </label>
            <label>
              Amount (₹)
              <input
                type="number"
                step=".01"
                min="0"
                value={v.amount ?? ""}
                onChange={(e) => source(i, { amount: e.target.value || null })}
              />
            </label>
            <label>
              Frequency
              <select
                value={v.frequency}
                onChange={(e) => source(i, { frequency: e.target.value })}
              >
                {["weekly", "monthly", "quarterly", "yearly", "variable"].map(
                  (f) => (
                    <option key={f}>{f}</option>
                  ),
                )}
              </select>
            </label>
            <button
              type="button"
              aria-label={"Remove source " + (i + 1)}
              onClick={() =>
                update({ sources: p.sources.filter((_, j) => j !== i) })
              }
            >
              <Trash2 />
            </button>
          </div>
        ))}
        <button
          type="button"
          className="btn outline"
          disabled={p.sources.length >= 25}
          onClick={() =>
            update({
              sources: [
                ...p.sources,
                { name: "", amount: null, frequency: "variable" },
              ],
            })
          }
        >
          <Plus />
          Add source
        </button>
        {feedback}
        <button disabled={busy} className="btn">
          {start ? "Save and continue" : "Save profile"}
        </button>
        {!start && <Link to="/settings">Account security</Link>}
      </form>
    </main>
  );
}
