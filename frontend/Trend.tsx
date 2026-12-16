import {
  BarChart,
  Bar,
  ResponsiveContainer,
  XAxis,
  YAxis,
  Tooltip,
  Legend,
} from "recharts";
const data = ["Jan", "Feb", "Mar", "Apr", "May", "Jun"].map((month, i) => ({
  month,
  Income: [60, 65, 65, 70, 72, 75][i] * 1000,
  Expenses: [42, 38, 45, 39, 48, 42][i] * 1000,
}));
export default function Trend() {
  return (
    <ResponsiveContainer width="100%" height={230}>
      <BarChart data={data}>
        <XAxis dataKey="month" fontSize={12} stroke="currentColor" />
        <YAxis
          width={48}
          fontSize={11}
          stroke="currentColor"
          tickFormatter={(v) => "₹" + v / 1000 + "k"}
        />
        <Tooltip contentStyle={{ background: "var(--paper)" }} />
        <Legend />
        <Bar dataKey="Income" fill="#00976d" radius={[5, 5, 0, 0]} />
        <Bar dataKey="Expenses" fill="#91adcc" radius={[5, 5, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  );
}
