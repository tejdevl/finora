import { Link } from "react-router-dom";
import {
  ArrowRight,
  ChartPie,
  CirclePlus,
  Files,
  Landmark,
  LayoutDashboard,
  Repeat,
  ScanLine,
  Sparkles,
  Tags,
  Target,
  Wallet,
} from "lucide-react";
import "./features.css";

const tools = [
  [
    Landmark,
    "Bank account management",
    "Give each account a nickname and identify it by its last four digits. Choose the right account for each import, then review one account or all of them together.",
    "Everyday savings",
    "•••• 4821",
  ],
  [
    ScanLine,
    "Bank statement analysis",
    "Upload a text PDF, CSV or XLSX file. Check column matches, correct rows and review possible duplicates before you confirm an import.",
    "April.csv",
    "32 rows to review",
  ],
  [
    Tags,
    "Automatic transaction categorization",
    "Finora checks merchant names and payment direction. Correct a category once or add a personal rule for future matches. Manual choices survive reanalysis.",
    "Corner Market",
    "Groceries",
  ],
  [
    Sparkles,
    "Salary detection and confirmation",
    "See why a deposit looks like pay, based on its sender, timing and amount. Confirm it for the month, choose another deposit, enter pay yourself or skip it.",
    "30 Apr · ₹65,000",
    "Possible salary",
  ],
  [
    CirclePlus,
    "Additional income management",
    "Link freelance fees, rent or gifts to deposits. Record money received elsewhere separately so it counts toward income without changing your bank balance.",
    "Freelance design",
    "+ ₹8,500",
  ],
  [
    ChartPie,
    "Monthly spending insights",
    "Compare expenses with last month and see which categories drove spending. Review uncertain entries and gaps in statement coverage before relying on the totals.",
    "March → April",
    "₹27,000 → ₹24,000",
  ],
  [
    Target,
    "Savings goals",
    "Set a deadline and track contributions and withdrawals. Compare the monthly amount needed with your surplus without moving money.",
    "Emergency fund",
    "75% saved",
  ],
  [
    Repeat,
    "Recurring expenses",
    "Review suggested subscriptions, compare monthly commitments with income and budgets, and see upcoming bills without scheduling transfers.",
    "Broadband",
    "Due in 3 days",
  ],
] as const;

const upcoming = [
  [
    Files,
    "Advanced financial reports",
    "Explore longer-term trends in income and expenses across accounts.",
  ],
] as const;

function SpendingPreview() {
  return (
    <figure className="spend-preview">
      <figcaption className="row">
        April spending <span>Illustrative data</span>
      </figcaption>
      <div className="spend-detail">
        <div className="spend-wheel">
          <strong>₹24,000</strong>
        </div>
        <ul>
          {[
            ["Rent", "₹12,000"],
            ["Groceries", "₹6,000"],
            ["Travel", "₹3,600"],
            ["Food", "₹2,400"],
          ].map(([name, amount]) => (
            <li key={name}>
              {name}
              <b>{amount}</b>
            </li>
          ))}
        </ul>
      </div>
      <div className="row spend-foot">
        <span>Monthly budget</span>
        <b>₹6,000 left of ₹30,000</b>
      </div>
    </figure>
  );
}

export function Features() {
  return (
    <main className="catalog">
      <div className="wash">
        <section className="wrap hero">
          <div>
            <span className="tag">
              <LayoutDashboard size={16} /> Finora features
            </span>
            <h1>
              Your finances,
              <br />
              <em>month by month.</em>
            </h1>
            <p>
              Turn bank statements into a monthly plan. Review what came in, see
              where it went and decide how much to spend next.
            </p>
            <div className="actions">
              <Link className="btn" to="/register">
                Get Started <ArrowRight />
              </Link>
              <Link className="btn outline" to="/dashboard">
                <LayoutDashboard /> Dashboard
              </Link>
            </div>
          </div>
          <SpendingPreview />
        </section>
      </div>
      <section className="wrap tool-section">
        <div className="row">
          <h2>Available now</h2>
          <small>All previews use illustrative data</small>
        </div>
        <div className="tool-grid">
          {tools.map(([Icon, title, copy, label, value]) => (
            <article key={title} className="panel">
              <i>
                <Icon />
              </i>
              <h3>{title}</h3>
              <p>{copy}</p>
              <div className="row tool-example">
                <span>{label}</span>
                <b>{value}</b>
              </div>
            </article>
          ))}
          <article className="panel budget-feature">
            <div>
              <i>
                <Wallet />
              </i>
              <h3>Smart budget management</h3>
              <p>
                Set an overall limit or individual category limits. Adapt
                suggestions based on past spending and confirmed income, then
                save only the ones you want. Repeat a plan monthly and adjust a
                single month when plans change.
              </p>
            </div>
            <div className="budget-example">
              <div className="row">
                <b>April budget</b>
                <em>80% used</em>
              </div>
              <progress
                value="80"
                max="100"
                aria-label="Illustrative budget usage"
              />
              <div className="row">
                <span>₹24,000 spent</span>
                <span>₹30,000 limit</span>
              </div>
            </div>
          </article>
        </div>
      </section>
      <section className="wrap tool-section upcoming">
        <h2>Coming Soon</h2>
        <div className="tool-grid">
          {upcoming.map(([Icon, title, copy]) => (
            <article key={title} className="panel">
              <div className="row">
                <i>
                  <Icon />
                </i>
                <small>Coming Soon</small>
              </div>
              <h3>{title}</h3>
              <p>{copy}</p>
            </article>
          ))}
        </div>
      </section>
    </main>
  );
}
