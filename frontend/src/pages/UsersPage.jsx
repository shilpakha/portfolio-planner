import { useCallback, useEffect, useState } from "react";
import { requestJson } from "../api/client";

const ROLES = { client: "Client", advisor: "Advisor", manager: "Manager" };

function count(number, word) {
  return `${number} ${word}${number === 1 ? "" : "s"}`;
}

function UserRow({ user, advisors, busy, onSave, onDelete }) {
  const [role, setRole] = useState(user.role);
  const [advisor, setAdvisor] = useState(user.advisor ?? "");
  const [deleting, setDeleting] = useState(false);
  const [typed, setTyped] = useState("");

  const isAdmin = user.role === "admin";
  const changed = role !== user.role || (role === "client" && advisor !== (user.advisor ?? ""));
  const records = `${count(user.holdings, "holding")}, ${count(user.goals, "goal")}, ${count(user.plans, "plan")}`;

  return (
    <li className="user-row">
      <div className="user-main">
        <div className="user-who">
          <div className="item-title">{user.username}</div>
          <div className="item-sub">{user.email || "No email"}</div>
          <div className="item-sub">
            Joined {new Date(user.joined).toLocaleDateString(undefined, { dateStyle: "medium" })} ·{" "}
            {records}
          </div>
        </div>
        {isAdmin ? (
          <span className="badge badge--active">Admin</span>
        ) : (
          <div className="user-controls">
            <label>
              Role
              <select
                className="field-input"
                aria-label={`Role for ${user.username}`}
                value={role}
                onChange={(e) => setRole(e.target.value)}
              >
                {Object.entries(ROLES).map(([value, label]) => (
                  <option key={value} value={value}>
                    {label}
                  </option>
                ))}
              </select>
            </label>
            {role === "client" && (
              <label>
                Advisor
                <select
                  className="field-input"
                  aria-label={`Advisor for ${user.username}`}
                  value={advisor}
                  onChange={(e) => setAdvisor(e.target.value ? Number(e.target.value) : "")}
                >
                  <option value="">None</option>
                  {advisors
                    .filter((a) => a.id !== user.id)
                    .map((a) => (
                      <option key={a.id} value={a.id}>
                        {a.username}
                      </option>
                    ))}
                </select>
              </label>
            )}
            <button
              type="button"
              className="btn-primary"
              disabled={!changed || busy}
              onClick={() => onSave(user, { role, advisor: advisor || null })}
            >
              Save
            </button>
            <button
              type="button"
              className="btn-secondary"
              aria-expanded={deleting}
              onClick={() => {
                setDeleting(!deleting);
                setTyped("");
              }}
            >
              {deleting ? "Cancel" : "Delete"}
            </button>
          </div>
        )}
      </div>
      {changed && role !== user.role && role !== "client" && (
        <p className="user-note">
          {role === "manager"
            ? `${user.username} will see and change every client's records.`
            : `${user.username} will see and change the records of clients you assign to them.`}
        </p>
      )}
      {changed && user.role === "advisor" && (
        <p className="user-note">Clients assigned to {user.username} will have no advisor.</p>
      )}
      {deleting && (
        <form
          className="user-delete"
          onSubmit={(e) => {
            e.preventDefault();
            onDelete(user);
          }}
        >
          <p>
            This permanently deletes <strong>{user.username}</strong> and their {records}. It
            can&apos;t be undone.
          </p>
          <label htmlFor={`delete-${user.id}`}>Type {user.username} to confirm</label>
          <div className="user-delete-row">
            <input
              id={`delete-${user.id}`}
              className="field-input"
              autoComplete="off"
              autoCapitalize="none"
              spellCheck={false}
              value={typed}
              onChange={(e) => setTyped(e.target.value)}
            />
            <button
              type="submit"
              className="btn-danger"
              disabled={typed !== user.username || busy}
            >
              Delete permanently
            </button>
          </div>
        </form>
      )}
    </li>
  );
}

function InviteCard({ authHeader, onBanner }) {
  const [code, setCode] = useState(undefined);
  const [busy, setBusy] = useState(false);

  const send = useCallback(
    (method) =>
      requestJson(method, "/api/invite-code/", authHeader)
        .then((data) => {
          setCode(data.code);
          return true;
        })
        .catch((err) => {
          onBanner({ type: "error", message: err.message });
          return false;
        }),
    [authHeader, onBanner]
  );

  useEffect(() => {
    send("GET");
  }, [send]);

  async function change(method, message) {
    setBusy(true);
    onBanner({ type: "", message: "" });
    if (await send(method)) onBanner({ type: "success", message });
    setBusy(false);
  }

  const link = `${window.location.origin}/register#${code}`;

  async function copy() {
    try {
      await navigator.clipboard.writeText(link);
      onBanner({ type: "success", message: "Invite link copied." });
    } catch {
      onBanner({ type: "error", message: "Couldn't copy. Select the link and copy it instead." });
    }
  }

  return (
    <section className="card users-card invite-card">
      <h2 className="card-title">Invite code</h2>
      {code === undefined ? (
        <p className="muted-text">Loading...</p>
      ) : code ? (
        <>
          <p className="card-sub">
            Anyone with this code or link can register as a client. Making a new code stops the old
            one working. People who already registered aren&apos;t affected.
          </p>
          <p className="invite-code">{code}</p>
          <p className="invite-link">{link}</p>
          <div className="user-delete-row">
            <button type="button" className="btn-primary" onClick={copy}>
              Copy link
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busy}
              onClick={() => change("POST", "New invite code made. The old one no longer works.")}
            >
              Make a new code
            </button>
            <button
              type="button"
              className="btn-secondary"
              disabled={busy}
              onClick={() => change("DELETE", "Registration is closed.")}
            >
              Close registration
            </button>
          </div>
        </>
      ) : (
        <>
          <p className="card-sub">
            Registration is closed. Make a code to let people you invite register.
          </p>
          <div className="user-delete-row">
            <button
              type="button"
              className="btn-primary"
              disabled={busy}
              onClick={() => change("POST", "Invite code made.")}
            >
              Make an invite code
            </button>
          </div>
        </>
      )}
    </section>
  );
}

export default function UsersPage({ authHeader, onBanner }) {
  const [users, setUsers] = useState(null);
  const [search, setSearch] = useState("");
  const [busy, setBusy] = useState(false);

  const load = useCallback(
    () =>
      requestJson("GET", "/api/users/", authHeader)
        .then(setUsers)
        .catch((err) => onBanner({ type: "error", message: err.message })),
    [authHeader, onBanner]
  );

  useEffect(() => {
    load();
  }, [load]);

  async function run(action, message) {
    setBusy(true);
    onBanner({ type: "", message: "" });
    try {
      await action();
      onBanner({ type: "success", message });
    } catch (err) {
      onBanner({ type: "error", message: err.message });
    }
    // Reload either way, because one change can affect other people's rows.
    await load();
    setBusy(false);
  }

  const save = (user, change) =>
    run(
      () => requestJson("PATCH", `/api/users/${user.id}/`, authHeader, change),
      `Saved the changes for ${user.username}.`
    );

  const remove = (user) =>
    run(
      () =>
        requestJson("DELETE", `/api/users/${user.id}/`, authHeader, { username: user.username }),
      `Deleted ${user.username}.`
    );

  const wanted = search.trim().toLowerCase();
  const shown = (users || []).filter((u) =>
    `${u.username} ${u.email}`.toLowerCase().includes(wanted)
  );
  const advisors = (users || []).filter((u) => u.role === "advisor");

  return (
    <>
      <InviteCard authHeader={authHeader} onBanner={onBanner} />
      <section className="card users-card">
        <div className="card-header">
          <div>
            <h2 className="card-title">Users</h2>
            <p className="card-sub">
              Everyone who has registered. Advisors see the clients you assign to them. Managers see
              every client.
            </p>
          </div>
          {users && <span className="badge">{users.length}</span>}
        </div>
        <input
          type="search"
          className="field-input user-search"
          placeholder="Search by username or email"
          aria-label="Search users"
          value={search}
          onChange={(e) => setSearch(e.target.value)}
        />
        {!users ? (
          <p className="muted-text">Loading users...</p>
        ) : shown.length === 0 ? (
          <p className="muted-text">No users match.</p>
        ) : (
          <ul className="user-list">
            {shown.map((u) => (
              <UserRow
                key={`${u.id}-${u.role}-${u.advisor}`}
                user={u}
                advisors={advisors}
                busy={busy}
                onSave={save}
                onDelete={remove}
              />
            ))}
          </ul>
        )}
      </section>
    </>
  );
}
