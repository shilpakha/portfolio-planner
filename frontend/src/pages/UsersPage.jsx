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
  );
}
