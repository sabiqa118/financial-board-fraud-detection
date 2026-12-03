// Display helpers shared by server and client components.

const CATEGORY_LABELS: Record<string, string> = {
  entertainment: "Entertainment",
  food_dining: "Food & dining",
  gas_transport: "Gas & transport",
  grocery_net: "Groceries (online)",
  grocery_pos: "Groceries (in store)",
  health_fitness: "Health & fitness",
  home: "Home",
  kids_pets: "Kids & pets",
  misc_net: "Other (online)",
  misc_pos: "Other (in store)",
  personal_care: "Personal care",
  shopping_net: "Shopping (online)",
  shopping_pos: "Shopping (in store)",
  travel: "Travel",
};

export const categoryLabel = (category: string) => CATEGORY_LABELS[category] ?? category;

// Every merchant in the Kaggle data starts with "fraud_", which is just how the
// generator names them. Strip it so normal purchases don't look like fraud.
export const merchantLabel = (merchant: string) => merchant.replace(/^fraud_/, "");

const money = new Intl.NumberFormat("en-US", { style: "currency", currency: "USD" });
export const formatMoney = (value: number) => money.format(value);

// Timestamps from the API have no time zone; show them exactly as stored.
const dateTime = new Intl.DateTimeFormat("en-GB", {
  day: "2-digit",
  month: "short",
  year: "numeric",
  hour: "2-digit",
  minute: "2-digit",
  timeZone: "UTC",
});
const monthYear = new Intl.DateTimeFormat("en-GB", { month: "short", year: "2-digit", timeZone: "UTC" });

const asUtc = (value: string) => new Date(/[zZ]|[+-]\d\d:\d\d$/.test(value) ? value : `${value}Z`);

export const formatDateTime = (value: string) => dateTime.format(asUtc(value));
export const formatMonth = (yyyyMm: string) => monthYear.format(asUtc(`${yyyyMm}-01T00:00:00`));

export const formatPercent = (value: number, digits = 1) => `${(value * 100).toFixed(digits)}%`;