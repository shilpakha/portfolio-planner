import { useEffect, useId, useRef, useState } from "react";
import { requestJson } from "../api/client";

const WORDS = {
  equity: { label: "Company or ETF", hint: "Search by company name or NSE symbol", many: "companies and ETFs" },
  mutual_fund: { label: "Mutual fund", hint: "Search by fund name or AMFI code", many: "mutual funds" },
};

function Avatar({ name }) {
  const letters = name
    .split(/\s+/)
    .filter((word) => /^[a-z0-9]/i.test(word))
    .slice(0, 2)
    .map((word) => word[0].toUpperCase())
    .join("");
  // The same name always gets the same colour.
  const hue = [...name].reduce((sum, letter) => (sum * 31 + letter.charCodeAt(0)) % 360, 7);
  return (
    <span className="picker-avatar" style={{ "--hue": hue }} aria-hidden="true">
      {letters || "?"}
    </span>
  );
}

// Makes the part of the name that was typed stand out.
function Marked({ text, query }) {
  const start = query ? text.toLowerCase().indexOf(query.toLowerCase()) : -1;
  if (start < 0) return text;
  const end = start + query.length;
  return (
    <>
      {text.slice(0, start)}
      <mark>{text.slice(start, end)}</mark>
      {text.slice(end)}
    </>
  );
}

// A searchable list of companies, ETFs or funds. `value` is the chosen { symbol, name, type }.
export default function SecurityPicker({ kind, value, onChange, authHeader }) {
  const id = useId();
  const input = useRef(null);
  const change = useRef(null);
  const list = useRef(null);
  const focusNext = useRef(false);
  const [text, setText] = useState("");
  const [open, setOpen] = useState(false);
  const [active, setActive] = useState(0);
  const [found, setFound] = useState({ query: null, results: [], total: 0, error: "" });

  const words = WORDS[kind];
  const query = text.trim();
  const loading = found.query !== query;
  const typed = query.toUpperCase();
  const options = [...found.results];
  // Anything missing from the list can still be added.
  if (!loading && query && query.length <= 32 && !options.some((o) => o.symbol === typed)) {
    options.push({ symbol: typed, name: typed, type: "Own" });
  }

  useEffect(() => {
    if (!open) return undefined;
    let current = true;
    const timer = setTimeout(
      async () => {
        let next;
        try {
          const params = new URLSearchParams({ asset_class: kind, q: query });
          const data = await requestJson("GET", `/api/portfolio/securities/?${params}`, authHeader);
          next = { query, results: data.results, total: data.total, error: "" };
        } catch (err) {
          next = { query, results: [], total: 0, error: err.message };
        }
        if (current) {
          setFound(next);
          setActive(0);
        }
      },
      query ? 180 : 0
    );
    return () => {
      current = false;
      clearTimeout(timer);
    };
  }, [authHeader, kind, open, query]);

  useEffect(() => {
    list.current?.querySelector('[aria-selected="true"]')?.scrollIntoView({ block: "nearest" });
  }, [active]);

  useEffect(() => {
    if (focusNext.current) {
      focusNext.current = false;
      (value ? change : input).current?.focus();
    }
  }, [value]);

  // Text that was typed but never chosen shouldn't be saved.
  useEffect(() => {
    input.current?.setCustomValidity(value ? "" : "Choose one from the list.");
  }, [value]);

  function choose(option) {
    focusNext.current = true;
    onChange(option);
    setText("");
    setOpen(false);
  }

  function handleKey(e) {
    if (e.key === "ArrowDown" || e.key === "ArrowUp") {
      e.preventDefault();
      if (!open) setOpen(true);
      else if (options.length) {
        const step = e.key === "ArrowDown" ? 1 : -1;
        setActive((active + step + options.length) % options.length);
      }
    } else if (e.key === "Enter" && open) {
      e.preventDefault();
      if (!loading && options[active]) choose(options[active]);
    } else if (e.key === "Escape" && open) {
      e.preventDefault();
      setOpen(false);
    }
  }

  if (value) {
    return (
      <div className="picker">
        <span className="picker-label">{words.label}</span>
        <div className="picker-chosen">
          <Avatar name={value.name} />
          <span className="picker-text">
            <span className="picker-name">{value.name}</span>
            <span className="picker-meta">
              {value.symbol} · {value.type === "Own" ? "Not in the list" : value.type}
            </span>
          </span>
          <button
            ref={change}
            type="button"
            className="btn-secondary"
            onClick={() => {
              focusNext.current = true;
              onChange(null);
            }}
          >
            Change
          </button>
        </div>
      </div>
    );
  }

  return (
    <div
      className="picker"
      onBlur={(e) => {
        if (!e.currentTarget.contains(e.relatedTarget)) setOpen(false);
      }}
    >
      <label className="picker-label" htmlFor={`${id}-input`}>
        {words.label}
      </label>
      <div className="picker-box">
        <svg viewBox="0 0 20 20" className="picker-icon" aria-hidden="true">
          <circle cx="9" cy="9" r="5.5" />
          <path d="m13.2 13.2 3.8 3.8" />
        </svg>
        <input
          ref={input}
          id={`${id}-input`}
          className="picker-input"
          role="combobox"
          aria-expanded={open}
          aria-controls={`${id}-list`}
          aria-autocomplete="list"
          aria-activedescendant={open && options[active] ? `${id}-${active}` : undefined}
          autoComplete="off"
          spellCheck="false"
          maxLength={80}
          placeholder={words.hint}
          value={text}
          onChange={(e) => {
            setText(e.target.value);
            setOpen(true);
          }}
          onFocus={() => setOpen(true)}
          onClick={() => setOpen(true)}
          onKeyDown={handleKey}
        />
        <svg viewBox="0 0 20 20" className="picker-icon picker-chevron" aria-hidden="true">
          <path d="m5.5 8 4.5 4.5L14.5 8" />
        </svg>
      </div>
      {open && (
        <div className="picker-popup">
          {!query && kind === "equity" && !found.error && (
            <p className="picker-heading">Some large companies</p>
          )}
          <ul
            ref={list}
            id={`${id}-list`}
            role="listbox"
            aria-label={words.label}
            aria-busy={loading}
            className="picker-list"
          >
            {options.map((option, index) => (
              <li
                key={`${option.type}-${option.symbol}`}
                id={`${id}-${index}`}
                role="option"
                aria-selected={index === active}
                className="picker-option"
                onMouseMove={() => index !== active && setActive(index)}
                // Keeps the focus in the search box, so the list isn't closed before the click.
                onMouseDown={(e) => e.preventDefault()}
                onClick={() => choose(option)}
              >
                <Avatar name={option.name} />
                <span className="picker-text">
                  <span className="picker-name">
                    {option.type === "Own" ? (
                      `Use “${option.symbol}” as typed`
                    ) : (
                      <Marked text={option.name} query={query} />
                    )}
                  </span>
                  <span className="picker-meta">
                    {option.type === "Own" ? "If it isn't in the list" : option.symbol}
                  </span>
                </span>
                {option.type !== "Own" && <span className="picker-type">{option.type}</span>}
              </li>
            ))}
          </ul>
          <p className="picker-foot" role="status">
            {loading
              ? "Searching..."
              : found.error
                ? `${found.error} You can still type a symbol.`
                : query && found.results.length === 0
                  ? `No ${words.many} match “${query}”.`
                  : `Search ${found.total.toLocaleString("en-IN")} ${words.many}`}
          </p>
        </div>
      )}
    </div>
  );
}
