import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  useLocation,
  Link,
  NavLink,
  Routes,
  Route,
} from "react-router-dom";
import { lazy, useLayoutEffect, Suspense, useState, useEffect } from "react";
import {
  Moon,
  Sun,
  ArrowUpRight,
  ArrowRight,
  ChartNoAxesCombined,
  Wallet,
  Target,
  FileText,
  LayoutDashboard,
  Landmark,
  ArrowLeftRight,
  ChartPie,
  Repeat,
  Files,
  Bell,
  ArrowDownLeft,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import mark from "./mark.svg";
import { getHealth } from "./api";
import "@fontsource-variable/manrope";
import "./style.css";
import { Features } from "./features";

import {
  Auth,
  Session,
  useSession,
  Private,
  Profile,
  SignOut,
} from "./account";
import { Recurring } from "./recurring";
import { Goals } from "./goals";
import { Budgets } from "./budgets";
import { Banking } from "./banking";
import { call } from "./api";
const ReportsPage = lazy(() => import("./reports"));
const InsightsPage = lazy(() =>
  import("./insights").then((m) => ({ default: m.Insights })),
);
function Insights(props: { categories?: boolean }) {
  return (
    <Suspense fallback={<p role="status">Loading analysis…</p>}>
      <InsightsPage {...props} />
    </Suspense>
  );
}

const sections = [
  ["Overview", LayoutDashboard],
  ["Banking", Landmark],
  ["Transactions", ArrowLeftRight],
  ["Income Analysis", Sparkles],
  ["Categories", ChartNoAxesCombined],
  ["Budgets", ChartPie],
  ["Savings Goals", Target],
  ["Recurring Expenses", Repeat],
  ["Reports", Files],
  ["Notifications", Bell],
] as const;
const features = [
  [
    "Statement analysis",
    "Turn bank statements into organized transactions and review each entry before importing.",
    FileText,
    "banking",
  ],
  [
    "Spending insights",
    "See where your money goes with category breakdowns and monthly trends.",
    ChartNoAxesCombined,
    "income",
  ],
  [
    "Smart budgets",
    "Set category limits and follow your spending through the month.",
    Wallet,
    "budgets",
  ],
  [
    "Savings goals",
    "Track progress toward the things that matter to you.",
    Target,
    "goals",
  ],
  [
    "Recurring expenses",
    "Review recurring debits and see which regular bills are coming up.",
    Repeat,
    "recurring",
  ],
  [
    "Financial reports",
    "Compare periods, explore spending trends and download your report.",
    Files,
    "reports",
  ],
] as const;

function NavigationEffects() {
  const { pathname } = useLocation();
  useLayoutEffect(() => {
    const previous = history.scrollRestoration;
    history.scrollRestoration = "manual";
    return () => {
      history.scrollRestoration = previous;
    };
  }, []);
  useLayoutEffect(() => {
    window.scrollTo({ top: 0, left: 0, behavior: "instant" });
    document.title = pathname.startsWith("/features")
      ? "Features · Finora"
      : "Finora · Personal finance";
    if (!matchMedia("(prefers-reduced-motion: reduce)").matches) {
      document
        .querySelector("main")
        ?.animate([{ opacity: 0.45 }, { opacity: 1 }], {
          duration: 200,
          easing: "ease-out",
        });
    }
  }, [pathname]);
  return null;
}

function Header() {
  const { pathname } = useLocation();
  const accountPages: Record<string, string> = {
    "/login": "Sign in",
    "/register": "Register",
    "/forgot": "Reset password",
    "/reset": "Reset password",
    "/settings": "Security",
    "/profile": "Profile",
    "/onboarding": "Setup",
  };
  const current = pathname.replace(/\/$/, "");
  const { user, set: setUser } = useSession();
  const accountPath = accountPages[current]
    ? current
    : user
      ? "/profile"
      : "/login";
  useEffect(() => {
    if (user)
      set(
        user.theme === "system"
          ? matchMedia("(prefers-color-scheme: dark)").matches
          : user.theme === "dark",
      );
  }, [user?.theme]);
  const [dark, set] = useState(
    () =>
      localStorage.theme === "dark" ||
      (!localStorage.theme &&
        matchMedia("(prefers-color-scheme: dark)").matches),
  );
  useEffect(() => {
    document.documentElement.dataset.theme = dark ? "dark" : "light";
    localStorage.theme = dark ? "dark" : "light";
  }, [dark]);
  return (
    <header>
      <div className="wrap bar">
        <Link className="logo" to="/">
          <img src={mark} alt="" />
          Finora
        </Link>
        <nav aria-label="Primary">
          <NavLink to="/">Home</NavLink>
          <NavLink to="/features">Features</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
        </nav>
        <button
          aria-label="Toggle color theme"
          onClick={async () => {
            set(!dark);
            if (user)
              try {
                setUser(
                  await call("me", { theme: dark ? "light" : "dark" }, "PATCH"),
                );
              } catch {
                set(dark);
              }
          }}
        >
          {dark ? <Sun /> : <Moon />}
        </button>
        <NavLink className="btn" to={accountPath}>
          {accountPages[accountPath]} <ArrowUpRight />
        </NavLink>
      </div>
    </header>
  );
}

function Preview() {
  return (
    <div className="art" aria-label="Illustrative financial data">
      <div className="orbit" />
      <div className="bank">
        <div className="row">
          <span>Total balance</span>
          <ChartNoAxesCombined />
        </div>
        <strong>₹1,24,500</strong>
        <span className="growth">↗ 12.4%</span>
        <svg
          viewBox="0 0 400 130"
          preserveAspectRatio="none"
          aria-hidden="true"
        >
          <defs>
            <linearGradient id="fill" x2="0" y2="1">
              <stop stopColor="#6fffc6" stopOpacity=".45" />
              <stop offset="1" stopColor="#6fffc6" stopOpacity="0" />
            </linearGradient>
          </defs>
          {[25, 65, 105].map((y) => (
            <path
              key={y}
              d={"M0 " + y + "h400"}
              stroke="#ffffff33"
              strokeDasharray="4 5"
            />
          ))}
          <path
            d="M0 110 C24 108 33 69 55 80 S86 94 111 65 S150 47 172 64 S205 75 230 44 S267 29 284 39 S315 64 345 32 S373 22 397 8 V130 H0Z"
            fill="url(#fill)"
          />
          <path
            d="M0 110 C24 108 33 69 55 80 S86 94 111 65 S150 47 172 64 S205 75 230 44 S267 29 284 39 S315 64 345 32 S373 22 397 8"
            stroke="#85ffca"
            strokeWidth="3.5"
            fill="none"
          />
          <circle
            cx="397"
            cy="8"
            r="5"
            fill="white"
            stroke="#54edb2"
            strokeWidth="3"
          />
        </svg>
        <div className="row">
          {"Jan Feb Mar Apr May Jun".split(" ").map((m) => (
            <small key={m}>{m}</small>
          ))}
        </div>
      </div>
      <div className="float income">
        <i>
          <ArrowDownLeft />
        </i>
        <div>
          Income received<b>+ ₹75,000</b>
        </div>
      </div>
      <div className="float goal">
        <div className="ring">
          <span>75%</span>
        </div>
        <div>
          Budget used
          <b>
            ₹45,000 <small>/ ₹60,000</small>
          </b>
        </div>
      </div>
      <small className="caption">Illustrative data</small>
    </div>
  );
}
function Home() {
  return (
    <main>
      <div className="wash">
        <section className="wrap hero">
          <div>
            <span className="tag">
              <Sparkles size={16} /> Intelligent personal finance
            </span>
            <h1>
              Know your money.
              <br />
              <em>Own your future.</em>
            </h1>
            <p>
              From bank statements to smarter budgets, Finora brings your
              income, spending and savings into one clear view.
            </p>
            <div className="actions">
              <Link className="btn" to="/register">
                Get started <ArrowRight />
              </Link>
              <Link className="btn outline" to="/features">
                View features
              </Link>
            </div>
            <small className="safe">
              <ShieldCheck size={17} /> Illustrative preview · No bank
              connection required
            </small>
          </div>
          <Preview />
        </section>
      </div>
      <section className="wrap features" id="features">
        <div className="row">
          <h2>One place for your finances</h2>
          <Link className="catalog-link" to="/features">
            Explore all features <ArrowRight size={16} />
          </Link>
        </div>
        <div className="grid">
          {features.map(([title, copy, Icon, path]) => (
            <Link className="panel" key={path} to={"/dashboard/" + path}>
              <div className="row">
                <i>
                  <Icon />
                </i>
                <ArrowUpRight size={18} />
              </div>
              <h3>{title}</h3>
              <p>{copy}</p>
            </Link>
          ))}
        </div>
      </section>
    </main>
  );
}
function Dashboard() {
  const { user } = useSession();
  const [status, set] = useState("Checking API");
  useEffect(() => {
    const c = new AbortController();
    getHealth(c.signal)
      .then((r) => set(r.status === "ok" ? "API online" : "API unavailable"))
      .catch(() => {
        if (!c.signal.aborted) set("API offline");
      });
    return () => c.abort();
  }, []);
  return (
    <main className="wrap dashboard">
      <aside>
        {sections.map(([name, Icon], n) => (
          <NavLink
            key={name}
            end={name !== "Banking"}
            to={
              name === "Recurring Expenses"
                ? "/dashboard/recurring"
                : name === "Savings Goals"
                  ? "/dashboard/goals"
                  : name === "Income Analysis"
                    ? "/dashboard/income"
                    : n
                      ? "/dashboard/" + name.toLowerCase()
                      : "/dashboard"
            }
          >
            <Icon size={19} />
            {name}
          </NavLink>
        ))}
        <NavLink to="/profile">Profile</NavLink>
        <NavLink to="/settings">Security</NavLink>
        <SignOut />
        <small>{status}</small>
      </aside>
      <section>
        <span className="tag">{user?.currency} · Personal workspace</span>
        <Routes>
          <Route
            index
            element={
              <>
                <h2>Welcome{user?.name ? " back, " + user.name : ""}</h2>
                <Budgets compact />
                <Goals compact />
                <Recurring compact />
                <article className="panel empty">
                  <i>
                    <Landmark />
                  </i>
                  <h3>Your bank statements</h3>
                  <p>
                    Review statement rows before importing them. Expected income
                    stays in your financial profile.
                  </p>
                  <Link to="/dashboard/banking">Manage bank accounts</Link>
                  <Link to={user?.completed ? "/profile" : "/onboarding"}>
                    {user?.completed
                      ? "Edit financial profile"
                      : "Finish optional setup"}{" "}
                    →
                  </Link>
                </article>
              </>
            }
          />
          <Route path="banking/*" element={<Banking />} />
          <Route path="transactions" element={<Banking ledger />} />
          <Route path="income" element={<Insights />} />
          <Route path="categories" element={<Insights categories />} />
          <Route path="analytics" element={<Insights />} />
          <Route path="intelligence" element={<Insights />} />
          <Route path="budgets" element={<Budgets />} />
          <Route path="goals" element={<Goals />} />
          <Route path="recurring" element={<Recurring />} />
          <Route
            path="reports"
            element={
              <Suspense fallback={<p role="status">Loading reports…</p>}>
                <ReportsPage />
              </Suspense>
            }
          />
          {sections.slice(9).map(([name]) => (
            <Route
              key={name}
              path={name.toLowerCase()}
              element={
                <>
                  <h2>{name}</h2>
                  <article className="panel">
                    Placeholder · {name} is planned for a later phase.
                  </article>
                </>
              }
            />
          ))}
          <Route
            path="*"
            element={<Link to="/dashboard">Return to overview</Link>}
          />
        </Routes>
      </section>
    </main>
  );
}
createRoot(document.getElementById("root")!).render(
  <BrowserRouter>
    <Session>
      <NavigationEffects />
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/features" element={<Features />} />
        {(["register", "login", "forgot", "reset"] as const).map((m) => (
          <Route key={m} path={"/" + m} element={<Auth mode={m} />} />
        ))}
        <Route
          path="/dashboard/*"
          element={
            <Private>
              <Dashboard />
            </Private>
          }
        />
        <Route
          path="/onboarding"
          element={
            <Private>
              <Profile start />
            </Private>
          }
        />
        <Route
          path="/profile"
          element={
            <Private>
              <Profile />
            </Private>
          }
        />
        <Route
          path="/settings"
          element={
            <Private>
              <Auth mode="change" />
            </Private>
          }
        />
        <Route path="*" element={<Link to="/">Return home</Link>} />
      </Routes>
    </Session>
  </BrowserRouter>,
);
