import { useEffect, useState } from "react";

const KEY = "pp_theme";

function savedTheme() {
  try {
    return localStorage.getItem(KEY);
  } catch {
    return null;
  }
}

export default function ThemeToggle() {
  // index.html has already set the theme by the time this runs.
  const [theme, setTheme] = useState(() => document.documentElement.dataset.theme || "light");

  useEffect(() => {
    document.documentElement.dataset.theme = theme;
  }, [theme]);

  // Follow the device until someone picks a theme, and keep open tabs in step.
  useEffect(() => {
    const device = window.matchMedia("(prefers-color-scheme: dark)");
    const sync = () => {
      const saved = savedTheme();
      const dark = saved === "dark" || (saved !== "light" && device.matches);
      setTheme(dark ? "dark" : "light");
    };
    const onStorage = (e) => {
      if (e.key === KEY || e.key === null) sync();
    };
    device.addEventListener("change", sync);
    window.addEventListener("storage", onStorage);
    return () => {
      device.removeEventListener("change", sync);
      window.removeEventListener("storage", onStorage);
    };
  }, []);

  const next = theme === "dark" ? "light" : "dark";

  function handleClick() {
    try {
      localStorage.setItem(KEY, next);
    } catch {
      // Storage is blocked: the choice lasts until the page is closed.
    }
    setTheme(next);
  }

  const label = `Switch to ${next} mode`;
  return (
    <button
      type="button"
      className="theme-toggle"
      onClick={handleClick}
      aria-label={label}
      title={label}
    >
      <svg viewBox="0 0 24 24" aria-hidden="true">
        {next === "dark" ? (
          <path d="M20 14.5A8.5 8.5 0 0 1 9.5 4a8.5 8.5 0 1 0 10.5 10.5Z" />
        ) : (
          <>
            <circle cx="12" cy="12" r="4" />
            <path d="M12 2.5v2M12 19.5v2M2.5 12h2M19.5 12h2M5.3 5.3l1.4 1.4M17.3 17.3l1.4 1.4M5.3 18.7l1.4-1.4M17.3 6.7l1.4-1.4" />
          </>
        )}
      </svg>
    </button>
  );
}
