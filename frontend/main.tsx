import { createRoot } from "react-dom/client";
import { BrowserRouter, Link, NavLink, Routes, Route } from "react-router-dom";
import { useState, useEffect, lazy, Suspense } from "react";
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

const Trend = lazy(() => import("./Trend"));
const sections = [
  ["Overview", LayoutDashboard],
  ["Banking", Landmark],
  ["Transactions", ArrowLeftRight],
  ["Intelligence", Sparkles],
  ["Analytics", ChartNoAxesCombined],
  ["Budgets", ChartPie],
  ["Goals", Target],
  ["Recurring", Repeat],
  ["Reports", Files],
  ["Notifications", Bell],
] as const;
const features = [
  [
    "Statement analysis",
    "Turn bank statements into organized transactions and spot income automatically.",
    FileText,
    "banking",
  ],
  [
    "Spending insights",
    "See where your money goes with category breakdowns and monthly trends.",
    ChartNoAxesCombined,
    "analytics",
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
] as const;

function Header() {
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
        <nav>
          <NavLink to="/">Home</NavLink>
          <Link
            to="/#features"
            onClick={() =>
              requestAnimationFrame(() =>
                document.getElementById("features")?.scrollIntoView(),
              )
            }
          >
            Features
          </Link>
          <NavLink to="/dashboard">Dashboard</NavLink>
        </nav>
        <button aria-label="Toggle color theme" onClick={() => set(!dark)}>
          {dark ? <Sun /> : <Moon />}
        </button>
        <Link className="btn" to="/dashboard">
          Open dashboard <ArrowUpRight />
        </Link>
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
          Savings goal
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
              <Link className="btn" to="/dashboard">
                Explore dashboard <ArrowRight />
              </Link>
              <a className="btn outline" href="#features">
                View features
              </a>
            </div>
            <small className="safe">
              <ShieldCheck size={17} /> Demo mode · No bank connection required
            </small>
          </div>
          <Preview />
        </section>
      </div>
      <section className="wrap features" id="features">
        <div className="row">
          <h2>One place for your finances</h2>
          <small>Planned features</small>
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
            end
            to={n ? "/dashboard/" + name.toLowerCase() : "/dashboard"}
          >
            <Icon size={19} />
            {name}
          </NavLink>
        ))}
        <small>{status}</small>
      </aside>
      <section>
        <span className="tag">Demo · Illustrative data</span>
        <Routes>
          <Route
            index
            element={
              <>
                <h2>Financial overview</h2>
                <p>June 2026</p>
                <div className="grid stats">
                  {[
                    ["Income", "₹75,000"],
                    ["Expenses", "₹42,000"],
                    ["Net savings", "₹33,000"],
                  ].map(([label, value]) => (
                    <article key={label} className="panel">
                      {label}
                      <h2>{value}</h2>
                    </article>
                  ))}
                  <article className="panel trend">
                    <h3>Monthly cash flow</h3>
                    <Suspense fallback="Loading chart…">
                      <Trend />
                    </Suspense>
                  </article>
                  <article className="panel">
                    <i>
                      <Target />
                    </i>
                    <h3>Savings goal</h3>
                    <p>Emergency fund</p>
                    <progress value={75} max={100} />
                    <b>₹45,000 of ₹60,000</b>
                  </article>
                </div>
              </>
            }
          />
          {sections.slice(1).map(([name]) => (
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
    <Header />
    <Routes>
      <Route path="/" element={<Home />} />
      <Route path="/dashboard/*" element={<Dashboard />} />
      <Route path="*" element={<Link to="/">Return home</Link>} />
    </Routes>
  </BrowserRouter>,
);
