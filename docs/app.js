"use strict";

// Every figure shown on the page is read from the files in data/.

const MONTHS = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sept", "Oct", "Nov", "Dec"];
const SVG_NS = "http://www.w3.org/2000/svg";

const pounds = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP" });
const shortPounds = new Intl.NumberFormat("en-GB", { style: "currency", currency: "GBP", notation: "compact" });
const count = new Intl.NumberFormat("en-GB");
const percent = (value, digits = 1) => `${(value * 100).toFixed(digits)}%`;

const monthName = (text) => {
  const [year, month] = text.split("-");
  return `${MONTHS[Number(month) - 1]} ${year}`;
};
const dayName = (text) => {
  const [year, month, day] = text.split("-");
  return `${MONTHS[Number(month) - 1]} ${Number(day)}, ${year}`;
};

// The exports have no quoted fields or embedded commas.
function parseCsv(text) {
  const [header, ...rows] = text.trim().split(/\r?\n/).map((line) => line.split(","));
  return rows.map((row) => Object.fromEntries(header.map((name, i) => [name, row[i]])));
}

async function load(name) {
  const response = await fetch(`data/${name}`);
  if (!response.ok) throw new Error(`Could not load data/${name} (${response.status})`);
  return name.endsWith(".json") ? response.json() : parseCsv(await response.text());
}

function element(tag, attributes = {}, text) {
  const node = document.createElement(tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

function svg(tag, attributes = {}, text) {
  const node = document.createElementNS(SVG_NS, tag);
  for (const [key, value] of Object.entries(attributes)) node.setAttribute(key, value);
  if (text !== undefined) node.textContent = text;
  return node;
}

// One tab stop for a group of items. Arrow keys, Home and End move within it.
function rove(container, items, move) {
  items.forEach((item, i) => item.setAttribute("tabindex", i === 0 ? "0" : "-1"));
  const select = (item) => {
    items.forEach((other) => other.setAttribute("tabindex", "-1"));
    item.setAttribute("tabindex", "0");
  };
  items.forEach((item) => item.addEventListener("focus", () => select(item)));
  container.onkeydown = (event) => {
    const current = items.indexOf(document.activeElement);
    if (current < 0) return;
    const next = move(event.key, current);
    if (next === undefined) return;
    event.preventDefault();
    if (items[next]) items[next].focus();
  };
}

/* Revenue */

function describeMonth(row) {
  const partial = row.is_partial_month === "True" ? " (partial month)" : "";
  return `${monthName(row.month)}${partial}: net ${pounds.format(row.net_revenue)}, ` +
    `gross ${pounds.format(row.gross_revenue)}, cancellations ${pounds.format(row.cancellations)}, ` +
    `${count.format(row.orders)} orders`;
}

function drawRevenue(rows) {
  const holder = document.getElementById("revenue-chart");
  const detail = document.getElementById("revenue-detail");
  const width = holder.clientWidth;
  const height = 300;
  const left = 52;
  const top = 22;
  const bottom = 26;
  const plotHeight = height - top - bottom;

  const highest = Math.max(...rows.map((row) => Number(row.net_revenue)));
  const rough = highest / 4;
  const power = 10 ** Math.floor(Math.log10(rough));
  const step = [1, 2, 2.5, 5, 10].find((m) => m * power >= rough) * power;
  const limit = Math.ceil(highest / step) * step;
  const y = (value) => top + plotHeight * (1 - value / limit);

  const chart = svg("svg", {
    viewBox: `0 0 ${width} ${height}`, height, role: "group",
    "aria-label": "Bar chart of net revenue by month",
  });
  const pattern = svg("pattern", {
    id: "stripes", width: 6, height: 6, patternUnits: "userSpaceOnUse", patternTransform: "rotate(45)",
  });
  pattern.append(svg("line", { x1: 0, y1: 0, x2: 0, y2: 6, class: "stripe" }));
  chart.append(pattern);

  for (let value = 0; value <= limit; value += step) {
    chart.append(svg("line", { x1: left, x2: width, y1: y(value), y2: y(value), class: "grid" }));
    chart.append(svg("text", { x: left - 6, y: y(value) + 4, "text-anchor": "end" }, shortPounds.format(value)));
  }

  const slot = (width - left) / rows.length;
  const labelEvery = Math.ceil(64 / slot);
  const bars = rows.map((row, i) => {
    const x = left + i * slot;
    const value = Number(row.net_revenue);
    const partial = row.is_partial_month === "True";
    const group = svg("g", { role: "img", "aria-label": describeMonth(row) });
    const barWidth = Math.max(slot - 2, 1);
    const radius = Math.min(4, barWidth / 2);
    const barTop = y(value);
    const shape = `M${x + 1},${y(0)}V${barTop + radius}q0,${-radius} ${radius},${-radius}` +
      `h${barWidth - 2 * radius}q${radius},0 ${radius},${radius}V${y(0)}Z`;
    const bar = svg("path", { d: shape, class: partial ? "partial" : "bar" });
    if (partial) bar.setAttribute("fill", "url(#stripes)");
    group.append(bar, svg("rect", { x, y: top, width: slot, height: plotHeight, class: "hit" }));
    if (partial) {
      // Above the plot, so it cannot collide with a taller neighbouring bar.
      group.append(svg("text", { x: width, y: top - 9, "text-anchor": "end" }, "Striped: partial month"));
    }
    const show = () => { detail.textContent = describeMonth(row); };
    group.addEventListener("focus", show);
    group.addEventListener("pointerenter", show);
    group.addEventListener("click", show);
    chart.append(group);
    if (i % labelEvery === 0) {
      chart.append(svg("text", { x, y: height - 8 }, monthName(row.month)));
    }
    return group;
  });

  holder.replaceChildren(chart);
  rove(holder, bars, (key, i) => ({
    ArrowLeft: i - 1, ArrowRight: i + 1, Home: 0, End: bars.length - 1,
  })[key]);
}

function revenueTable(rows) {
  const table = document.getElementById("revenue-table");
  const head = table.createTHead().insertRow();
  for (const name of ["Month", "Gross", "Cancellations", "Net", "Orders"]) {
    head.append(element("th", { scope: "col" }, name));
  }
  const body = table.createTBody();
  for (const row of rows) {
    const line = body.insertRow();
    const note = row.is_partial_month === "True" ? " (partial)" : "";
    line.append(element("th", { scope: "row" }, monthName(row.month) + note));
    for (const value of [
      pounds.format(row.gross_revenue), pounds.format(row.cancellations),
      pounds.format(row.net_revenue), count.format(row.orders),
    ]) line.insertCell().textContent = value;
  }
}

/* Retention */

function retentionTable(rows) {
  const table = document.getElementById("retention-table");
  const detail = document.getElementById("retention-detail");
  const cohorts = [...new Set(rows.map((row) => row.cohort_month))];
  const lastMonth = Math.max(...rows.map((row) => Number(row.month_number)));
  const byKey = new Map(rows.map((row) => [`${row.cohort_month}|${row.month_number}`, row]));

  const head = table.createTHead().insertRow();
  head.append(element("th", { scope: "col" }, "Cohort"), element("th", { scope: "col" }, "Customers"));
  for (let n = 0; n <= lastMonth; n += 1) head.append(element("th", { scope: "col" }, `M${n}`));

  const body = table.createTBody();
  const cells = [];
  const places = [];
  cohorts.forEach((cohort, r) => {
    const line = body.insertRow();
    line.append(element("th", { scope: "row" }, monthName(cohort)));
    line.insertCell().textContent = count.format(byKey.get(`${cohort}|0`).cohort_size);
    for (let n = 0; n <= lastMonth; n += 1) {
      const cell = line.insertCell();
      const row = byKey.get(`${cohort}|${n}`);
      if (!row) continue;
      const rate = Number(row.retention_rate);
      const partial = row.is_partial_month === "True";
      // Colour steps: under 10%, 20%, 30%, 40%, under 100%, and 100%.
      cell.dataset.level = rate >= 1 ? 5 : Math.min(Math.floor(rate * 10), 4);
      cell.textContent = percent(rate, 0) + (partial ? "*" : "");
      const text = `${monthName(cohort)} cohort, month ${n}: ${count.format(row.active_customers)} of ` +
        `${count.format(row.cohort_size)} customers bought (${percent(rate)})${partial ? ", partial month" : ""}`;
      const show = () => { detail.textContent = text; };
      cell.addEventListener("focus", show);
      cell.addEventListener("pointerenter", show);
      cell.addEventListener("click", show);
      cell.title = text;
      cells.push(cell);
      places.push([r, n]);
    }
  });

  const find = (r, n) => places.findIndex(([row, month]) => row === r && month === n);
  rove(table, cells, (key, i) => {
    const [r, n] = places[i];
    const target = { ArrowLeft: [r, n - 1], ArrowRight: [r, n + 1], ArrowUp: [r - 1, n], ArrowDown: [r + 1, n] }[key];
    if (target) return find(...target);
    return undefined;
  });
}

/* Model */

function panel(title, note, entries, format) {
  const box = element("div", { class: "panel" });
  box.append(element("h3", {}, title), element("p", { class: "note" }, note));
  const list = element("ul");
  for (const [label, value, kind] of entries) {
    const item = element("li");
    const row = element("div", { class: "row" });
    row.append(element("span", {}, label), element("strong", {}, format(value)));
    const track = element("div", { class: "track", "aria-hidden": "true" });
    const fill = element("div", { class: `fill ${kind}` });
    fill.style.width = `${value * 100}%`; // all three measures run from 0 to 1
    track.append(fill);
    item.append(row, track);
    list.append(item);
  }
  box.append(list);
  return box;
}

function modelSection(m) {
  document.getElementById("model-note").textContent =
    `Churned means no purchase in the next ${m.churn_days} days. Features use the ${m.feature_days} days ` +
    `before each cutoff. Trained on ${m.train_cutoffs.map(dayName).join("; ")} and tested once, on ` +
    `${count.format(m.test_rows)} customers at ${dayName(m.test_cutoff)}. All bars start at zero.`;

  const model = m.logistic_regression;
  const base = m.recency_baseline;
  const share = percent(m.at_risk_share, 0);
  document.getElementById("model-panels").replaceChildren(
    panel(
      `Churn rate in the top ${share}`,
      `${count.format(m.at_risk_count)} customers picked by each method. Higher is better.`,
      [
        ["Logistic regression", m.churn_rate_at_risk_model, "model"],
        ["Recency only", m.churn_rate_at_risk_recency_baseline, "baseline"],
        ["All customers", m.churn_rate_all_customers, "everyone"],
      ],
      percent,
    ),
    panel(
      "AUC", "How well customers are ranked by risk. Higher is better.",
      [["Logistic regression", model.auc, "model"], ["Recency only", base.auc, "baseline"]],
      (v) => v.toFixed(3),
    ),
    panel(
      "Average precision", "Precision across the ranking. Higher is better.",
      [["Logistic regression", model.average_precision, "model"], ["Recency only", base.average_precision, "baseline"]],
      (v) => v.toFixed(3),
    ),
  );
}

/* At risk table */

const COLUMNS = [
  ["rank", "Rank", (v) => v],
  ["customer_id", "Customer", (v) => v],
  ["churn_probability", "Churn score", (v) => Number(v).toFixed(3)],
  ["gross_spend", "Gross spend", (v) => pounds.format(v)],
  ["cancellations", "Cancellations", (v) => pounds.format(v)],
  ["net_spend", "Net spend", (v) => pounds.format(v)],
  ["recency_days", "Days since purchase", (v) => count.format(v)],
  ["frequency", "Orders", (v) => count.format(v)],
  ["actually_churned", "Actually left?", (v) => (v === "1" ? "Yes" : "No")],
];

function atRiskSection(rows, m) {
  const date = dayName(m.test_cutoff);
  document.getElementById("at-risk-h").textContent = `Backtest as of ${date}`;
  const left = rows.filter((row) => row.actually_churned === "1").length;
  document.getElementById("at-risk-note").textContent =
    `The ${rows.length} highest net spenders among the top ${percent(m.at_risk_share, 0)} by churn score. ` +
    `This is not a list of who is at risk today. ${left} of these ${rows.length} actually left, ` +
    `meaning no purchase in the ${m.churn_days} days after ${date}. Spend and orders cover the ` +
    `${m.feature_days} days before it.`;

  const table = document.getElementById("at-risk-table");
  const head = table.createTHead().insertRow();
  const body = table.createTBody();
  let sorted = { key: "rank", direction: 1 };

  const render = () => {
    const ordered = [...rows].sort((a, b) =>
      sorted.direction * (Number(a[sorted.key]) - Number(b[sorted.key])) || Number(a.rank) - Number(b.rank));
    body.replaceChildren();
    for (const row of ordered) {
      const line = body.insertRow();
      for (const [key, , format] of COLUMNS) line.insertCell().textContent = format(row[key]);
    }
    [...head.cells].forEach((cell, i) => {
      if (COLUMNS[i][0] === sorted.key) {
        cell.setAttribute("aria-sort", sorted.direction > 0 ? "ascending" : "descending");
      } else {
        cell.removeAttribute("aria-sort");
      }
    });
  };

  for (const [key, label] of COLUMNS) {
    const cell = element("th", { scope: "col" });
    const button = element("button", { type: "button" }, label);
    button.addEventListener("click", () => {
      sorted = { key, direction: sorted.key === key ? -sorted.direction : 1 };
      render();
      document.getElementById("sort-status").textContent =
        `Sorted by ${label}, ${sorted.direction > 0 ? "ascending" : "descending"}`;
    });
    cell.append(button);
    head.append(cell);
  }
  render();
}

async function main() {
  const [monthly, cohorts, atRisk, metrics] = await Promise.all(
    ["monthly_revenue.csv", "cohort_retention.csv", "at_risk_customers.csv", "metrics.json"].map(load),
  );
  drawRevenue(monthly);
  revenueTable(monthly);
  retentionTable(cohorts);
  modelSection(metrics);
  atRiskSection(atRisk, metrics);

  let width = window.innerWidth;
  window.addEventListener("resize", () => {
    if (window.innerWidth !== width) {
      width = window.innerWidth;
      drawRevenue(monthly);
    }
  });
}

main().catch((error) => {
  const box = document.getElementById("error");
  box.textContent = `The data could not be shown: ${error.message}`;
  box.hidden = false;
  console.error(error);
});
