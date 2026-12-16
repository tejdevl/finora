export const money = (value: string) => {
  const [whole, fraction] = value.split(".");
  return (
    (whole.startsWith("-") ? "−" : "") +
    "₹" +
    BigInt(whole.replace("-", "")).toLocaleString("en-IN") +
    "." +
    fraction
  );
};
export const currentMonth = () =>
  new Intl.DateTimeFormat("sv-SE", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
  }).format(new Date());
