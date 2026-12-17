import { createRoot } from "react-dom/client";
import {
  BrowserRouter,
  useLocation,
  Link,
  NavLink,
  Routes,
  Route,
} from "react-router-dom";
import {
  Fragment,
  lazy,
  useRef,
  useSyncExternalStore,
  useLayoutEffect,
  Suspense,
  useState,
  useEffect,
} from "react";
import {
  PanelLeftClose,
  PanelLeftOpen,
  Menu,
  X,
  UserRound,
  LockKeyhole,
  UploadCloud,
  CalendarDays,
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
import { AlertBell, NotificationCenter } from "./notifications";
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
import { Contours, Reflections } from "./finish";
import "./premium.css";
const Snapshot = lazy(() =>
  import("./insights").then((m) => ({ default: m.Snapshot })),
);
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
  [
    "Smart notifications",
    "Choose budget alerts and payment reminders, then review updates in one inbox.",
    Bell,
    "notifications",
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
    "/verify": "Verify email",
    "/resend": "Verify email",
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
    <header
      className={user && current.startsWith("/dashboard") ? "workbar" : ""}
    >
      <div className="wrap bar">
        {user && current.startsWith("/dashboard") && (
          <>
            <a href="#workspace" className="skip">
              Skip to workspace
            </a>
            <Sidebar />
          </>
        )}
        <Link className="logo" to="/">
          <img src={mark} alt="" />
          Finora
        </Link>
        <nav aria-label="Primary">
          <NavLink to="/">Home</NavLink>
          <NavLink to="/features">Features</NavLink>
          <NavLink to="/dashboard">Dashboard</NavLink>
        </nav>
        {user && <AlertBell key={user.email} />}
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
        <NavLink
          className="btn"
          aria-label={accountPages[accountPath]}
          to={accountPath}
        >
          {accountPath === "/profile" ? <UserRound /> : null}
          <span>{accountPages[accountPath]}</span>
          {accountPath !== "/profile" && <ArrowUpRight />}
        </NavLink>
      </div>
    </header>
  );
}

function Preview() {
  return (
    <div className="art" aria-label="Illustrative financial data">
      <div className="plate" />
      <div className="orbit" />
      <div className="bank">
        <Contours />
        <div className="brand-line">
          <img src={mark} alt="" />
          Finora
        </div>
        <div className="row">
          <span>Total balance</span>
        </div>
        <strong>₹1,24,500</strong>
        <span className="growth">↗ 12.4%</span>
        <svg
          className="spark"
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
        <Contours />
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
const narrow = matchMedia("(max-width: 1000px)");
const subscribe = (update: () => void) => {
  narrow.addEventListener("change", update);
  return () => narrow.removeEventListener("change", update);
};
const groups: Record<number, string> = {
  3: "Analysis",
  5: "Planning",
  8: "Activity",
};
function Sidebar() {
  const mobile = useSyncExternalStore(subscribe, () => narrow.matches);
  const drawer = useRef<HTMLDialogElement>(null);
  const location = useLocation();
  const [compact, collapse] = useState(false);
  useLayoutEffect(() => {
    drawer.current?.close();
  }, [location.key]);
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
  const links = (
    <aside aria-label="Workspace" id="sidebar">
      <div className="rail-top">
        <strong>Workspace</strong>
        {mobile ? (
          <button
            aria-label="Close navigation"
            onClick={() => drawer.current?.close()}
          >
            <X />
          </button>
        ) : (
          <button
            aria-label={compact ? "Expand sidebar" : "Collapse sidebar"}
            aria-expanded={!compact}
            title={compact ? "Expand sidebar" : "Collapse sidebar"}
            onClick={() => collapse(!compact)}
          >
            {compact ? <PanelLeftOpen /> : <PanelLeftClose />}
          </button>
        )}
      </div>
      {sections.map(([name, Icon], n) => (
        <Fragment key={name}>
          {groups[n] && <span className="group">{groups[n]}</span>}
          <NavLink
            aria-label={name}
            title={name}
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
            <span>{name}</span>
          </NavLink>
        </Fragment>
      ))}
      <span className="group">Account</span>
      <NavLink title="Profile" aria-label="Profile" to="/profile">
        <UserRound size={19} />
        <span>Profile</span>
      </NavLink>
      <NavLink title="Security" aria-label="Security" to="/settings">
        <LockKeyhole size={19} />
        <span>Security</span>
      </NavLink>
      <SignOut />
      <small data-online={status === "API online"}>{status}</small>
    </aside>
  );
  return mobile ? (
    <>
      <button
        className="open-drawer"
        aria-label="Open navigation"
        aria-haspopup="dialog"
        onClick={() => drawer.current?.showModal()}
      >
        <Menu />
      </button>
      <dialog
        aria-label="Workspace navigation"
        ref={drawer}
        className="drawer"
        onClick={(e) => {
          if (e.target === e.currentTarget) drawer.current?.close();
        }}
      >
        {links}
      </dialog>
    </>
  ) : (
    <div className={compact ? "rail compact" : "rail"}>{links}</div>
  );
}
function Dashboard() {
  const { user } = useSession();
  return (
    <main id="workspace" tabIndex={-1} className="wrap dashboard">
      <section>
        <Routes>
          <Route
            index
            element={
              <>
                <div className="overview-title row">
                  <div>
                    <span className="month">
                      <CalendarDays size={16} />
                      {new Intl.DateTimeFormat("en-IN", {
                        month: "long",
                        year: "numeric",
                        timeZone: "Asia/Kolkata",
                      }).format(new Date())}{" "}
                      · {user?.currency}
                    </span>
                    <h2>
                      {user?.name
                        ? "Welcome back, " + user.name
                        : "Financial overview"}
                    </h2>
                  </div>
                  <div className="shortcuts">
                    <Link className="btn outline" to="/dashboard/reports">
                      <Files />
                      View reports
                    </Link>
                    <Link className="btn" to="/dashboard/banking/upload">
                      <UploadCloud />
                      Import statement
                    </Link>
                  </div>
                </div>
                <div className="overview-grid">
                  <Suspense
                    fallback={<p role="status">Loading monthly activity...</p>}
                  >
                    <Snapshot key={user?.email} />
                  </Suspense>
                  <Budgets compact />
                  <div className="overview-pair">
                    <Goals compact />
                    <Recurring compact />
                  </div>
                  <article className="panel account-strip">
                    <i>
                      <Landmark />
                    </i>
                    <div>
                      <h3>Your bank statements</h3>
                      <p>
                        Review rows before importing. Expected income stays in
                        your financial profile.
                      </p>
                    </div>
                    <Link to="/dashboard/banking">Manage bank accounts</Link>
                    <Link to={user?.completed ? "/profile" : "/onboarding"}>
                      {user?.completed
                        ? "Edit financial profile"
                        : "Finish optional setup"}
                    </Link>
                  </article>
                </div>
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
          <Route
            path="notifications"
            element={<NotificationCenter key={user?.email} />}
          />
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
      <Reflections />
      <Header />
      <Routes>
        <Route path="/" element={<Home />} />
        <Route path="/features" element={<Features />} />
        {(
          ["register", "login", "forgot", "reset", "verify", "resend"] as const
        ).map((m) => (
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
