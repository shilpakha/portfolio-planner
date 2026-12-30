import { formatMoney, formatPercent, tone } from "./format";

const count = (number) => `${number} holding${number === 1 ? "" : "s"}`;

function Figure({ label, value, className }) {
  return (
    <div>
      <dt>{label}</dt>
      <dd className={className}>{value}</dd>
    </div>
  );
}

export default function Summary({ row, showClient }) {
  const notes = [];
  if (row.without_price > 0) {
    notes.push(`${count(row.without_price)} without a market price left out of these totals.`);
  }
  if (row.without_dates > 0) {
    notes.push(`${count(row.without_dates)} without a buy date left out of XIRR.`);
  }
  return (
    <div className="summary">
      {showClient && <h4 className="item-title">{row.client_username}</h4>}
      <dl className="summary-figures">
        <Figure label="Invested" value={`₹${formatMoney(row.invested)}`} />
        <Figure label="Market value" value={`₹${formatMoney(row.market_value)}`} />
        <Figure
          label="Gain"
          value={`₹${formatMoney(row.gain)}${row.gain_percent === null ? "" : ` (${formatPercent(row.gain_percent)})`}`}
          className={tone(row.gain)}
        />
        <Figure label="XIRR" value={formatPercent(row.xirr)} className={tone(row.xirr)} />
      </dl>
      {notes.length > 0 && <p className="item-sub">{notes.join(" ")}</p>}
    </div>
  );
}
