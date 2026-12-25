import { useCallback, useEffect, useState } from "react";
import { api } from "../api/api";

const COLUMNS = [
  { key: "todo", label: "Todo" },
  { key: "doing", label: "Doing" },
  { key: "done", label: "Done" },
];

export default function TaskBoard({ teamId, members, refreshKey }) {
  const [tasks, setTasks] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [busyTaskId, setBusyTaskId] = useState(null);
  const [error, setError] = useState("");

  const [title, setTitle] = useState("");
  const [assignedTo, setAssignedTo] = useState("");
  const [goal, setGoal] = useState("");
  const [breakingDown, setBreakingDown] = useState(false);

  const loadTasks = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getTasks(teamId);
      setTasks(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [teamId]);

  useEffect(() => {
    loadTasks();
  }, [loadTasks, refreshKey]);

  async function handleCreateTask(e) {
    e.preventDefault();
    if (!title.trim()) return;
    setError("");
    setSubmitting(true);
    try {
      const payload = {
        title: title.trim(),
        assigned_to: assignedTo ? Number(assignedTo) : null,
      };
      const created = await api.createTask(teamId, payload);
      setTasks((prev) => [...prev, created]);
      setTitle("");
      setAssignedTo("");
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleMoveTask(taskId, newStatus) {
    setError("");
    setBusyTaskId(taskId);
    try {
      const updated = await api.updateTask(teamId, taskId, { status: newStatus });
      setTasks((prev) => prev.map((t) => (t.id === taskId ? updated : t)));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyTaskId(null);
    }
  }

  async function handleDeleteTask(taskId) {
    setError("");
    setBusyTaskId(taskId);
    try {
      await api.deleteTask(teamId, taskId);
      setTasks((prev) => prev.filter((t) => t.id !== taskId));
    } catch (err) {
      setError(err.message);
    } finally {
      setBusyTaskId(null);
    }
  }

  async function handleBreakdown(e) {
    e.preventDefault();
    if (goal.trim().length < 5) {
      setError("Please enter a project goal (at least 5 characters).");
      return;
    }
    setError("");
    setBreakingDown(true);
    try {
      await api.breakdownTasks(teamId, goal.trim(), true);
      setGoal("");
      await loadTasks();
    } catch (err) {
      setError(err.message);
    } finally {
      setBreakingDown(false);
    }
  }

  return (
    <div className="card">
      <h2>Live Task Board</h2>
      {error ? <div className="error-banner">{error}</div> : null}

      <form onSubmit={handleBreakdown} className="task-form" style={{ marginBottom: "0.75rem" }}>
        <input
          type="text"
          value={goal}
          onChange={(e) => setGoal(e.target.value)}
          placeholder="AI Task Breakdown: describe your hackathon goal (e.g. Build realtime auth & dashboard)..."
          aria-label="Hackathon project goal"
        />
        <button type="submit" className="btn btn-secondary" disabled={breakingDown}>
          {breakingDown ? "Generating..." : "Auto-Add Tasks"}
        </button>
      </form>

      <form onSubmit={handleCreateTask} className="task-form">
        <input
          type="text"
          value={title}
          onChange={(e) => setTitle(e.target.value)}
          placeholder="New task title..."
          aria-label="New task title"
          required
        />
        <select
          value={assignedTo}
          onChange={(e) => setAssignedTo(e.target.value)}
          aria-label="Assign to member"
        >
          <option value="">Unassigned</option>
          {members.map((m) => (
            <option key={m.id} value={m.id}>
              {m.name}
            </option>
          ))}
        </select>
        <button type="submit" className="btn" disabled={submitting}>
          {submitting ? "Adding..." : "Add Task"}
        </button>
      </form>

      {loading ? (
        <p className="muted">Loading tasks...</p>
      ) : (
        <div className="kanban-grid">
          {COLUMNS.map((col) => {
            const colTasks = tasks.filter((t) => t.status === col.key);
            return (
              <div key={col.key} className="kanban-column">
                <h3>
                  {col.label} ({colTasks.length})
                </h3>
                {colTasks.length === 0 ? (
                  <p className="muted">No tasks</p>
                ) : (
                  <div className="kanban-list">
                    {colTasks.map((task) => {
                      const isBusy = busyTaskId === task.id;
                      return (
                        <div key={task.id} className="task-card">
                          <div style={{ fontWeight: 600 }}>{task.title}</div>
                          <div className="muted" style={{ fontSize: "0.85rem" }}>
                            {task.assignee_name ? `Assigned: ${task.assignee_name}` : "Unassigned"}
                          </div>
                          <div className="task-actions">
                            {COLUMNS.filter((target) => target.key !== task.status).map(
                              (target) => (
                                <button
                                  key={target.key}
                                  type="button"
                                  className="btn btn-secondary btn-sm"
                                  disabled={isBusy}
                                  onClick={() => handleMoveTask(task.id, target.key)}
                                >
                                  Move to {target.label}
                                </button>
                              )
                            )}
                            <button
                              type="button"
                              className="btn btn-secondary btn-sm"
                              disabled={isBusy}
                              onClick={() => handleDeleteTask(task.id)}
                            >
                              Delete
                            </button>
                          </div>
                        </div>
                      );
                    })}
                  </div>
                )}
              </div>
            );
          })}
        </div>
      )}
    </div>
  );
}
