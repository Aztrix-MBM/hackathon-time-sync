import { useCallback, useEffect, useState } from "react";
import { api } from "../api/api";

function toTimeInputValue(timeStr) {
  // Backend returns HH:MM:SS; <input type="time"> expects HH:MM
  return timeStr ? timeStr.slice(0, 5) : "";
}

function toApiTime(timeStr) {
  return timeStr.length === 5 ? `${timeStr}:00` : timeStr;
}

function format12Hour(timeStr) {
  if (!timeStr) return "";
  const [hStr, mStr] = timeStr.slice(0, 5).split(":");
  const h = Number(hStr);
  const period = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${mStr} ${period}`;
}

export default function AvailabilityGrid({ teamId, currentUser, refreshKey, onAvailabilityChange }) {
  const [slots, setSlots] = useState([]);
  const [loading, setLoading] = useState(true);
  const [submitting, setSubmitting] = useState(false);
  const [deletingId, setDeletingId] = useState(null);
  const [error, setError] = useState("");

  const [date, setDate] = useState("");
  const [startTime, setStartTime] = useState("09:00");
  const [endTime, setEndTime] = useState("11:00");
  const [repeatDays, setRepeatDays] = useState(1);
  const [weekdaysOnly, setWeekdaysOnly] = useState(false);
  const [editingSlotId, setEditingSlotId] = useState(null);

  const loadSlots = useCallback(async () => {
    setLoading(true);
    setError("");
    try {
      const data = await api.getAvailability(teamId);
      setSlots(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }, [teamId]);

  useEffect(() => {
    loadSlots();
  }, [loadSlots, refreshKey]);

  function resetForm() {
    setEditingSlotId(null);
    setDate("");
    setStartTime("09:00");
    setEndTime("11:00");
    setRepeatDays(1);
    setWeekdaysOnly(false);
  }

  function handleStartEdit(slot) {
    setError("");
    setEditingSlotId(slot.id);
    setDate(slot.date);
    setStartTime(toTimeInputValue(slot.start_time));
    setEndTime(toTimeInputValue(slot.end_time));
  }

  async function handleSubmit(e) {
    e.preventDefault();
    setError("");

    if (!date || !startTime || !endTime) {
      setError("Please select date, start time, and end time.");
      return;
    }

    if (endTime <= startTime) {
      setError("End time must be after start time (same-day IST slots only).");
      return;
    }

    const payload = {
      date,
      start_time: toApiTime(startTime),
      end_time: toApiTime(endTime),
    };

    setSubmitting(true);
    try {
      if (editingSlotId) {
        const updated = await api.updateAvailability(teamId, editingSlotId, payload);
        setSlots((prev) => prev.map((s) => (s.id === editingSlotId ? updated : s)));
      } else if (repeatDays > 1) {
        const createdList = await api.repeatAvailability(teamId, {
          start_date: date,
          days: repeatDays,
          start_time: toApiTime(startTime),
          end_time: toApiTime(endTime),
          weekdays_only: weekdaysOnly,
        });
        setSlots((prev) => [...prev, ...createdList]);
      } else {
        const created = await api.addAvailability(teamId, payload);
        setSlots((prev) => [...prev, created]);
      }
      resetForm();
      if (onAvailabilityChange) {
        onAvailabilityChange();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setSubmitting(false);
    }
  }

  async function handleDelete(slotId) {
    setError("");
    setDeletingId(slotId);
    try {
      await api.deleteAvailability(teamId, slotId);
      setSlots((prev) => prev.filter((s) => s.id !== slotId));
      if (editingSlotId === slotId) {
        resetForm();
      }
      if (onAvailabilityChange) {
        onAvailabilityChange();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setDeletingId(null);
    }
  }

  return (
    <div className="card">
      <h2>Availability (IST)</h2>
      <p className="muted" style={{ marginBottom: "1rem" }}>
        Mark your free time slots (same-day IST only).
      </p>

      {error ? <div className="error-banner">{error}</div> : null}

      <form onSubmit={handleSubmit} style={{ marginBottom: "1.25rem" }}>
        <div className="form-group">
          <label htmlFor="avail-date">Date</label>
          <input
            id="avail-date"
            type="date"
            value={date}
            onChange={(e) => setDate(e.target.value)}
            required
          />
        </div>
        <div className="grid-2">
          <div className="form-group">
            <label htmlFor="avail-start">Start Time</label>
            <input
              id="avail-start"
              type="time"
              value={startTime}
              onChange={(e) => setStartTime(e.target.value)}
              required
            />
          </div>
          <div className="form-group">
            <label htmlFor="avail-end">End Time</label>
            <input
              id="avail-end"
              type="time"
              value={endTime}
              onChange={(e) => setEndTime(e.target.value)}
              required
            />
          </div>
        </div>
        {!editingSlotId ? (
          <div className="form-group">
            <label htmlFor="avail-repeat">Repeat</label>
            <select
              id="avail-repeat"
              value={repeatDays}
              onChange={(e) => setRepeatDays(Number(e.target.value))}
              style={{
                width: "100%",
                padding: "0.6rem 0.75rem",
                borderRadius: "6px",
                border: "1px solid var(--border)",
                backgroundColor: "var(--bg)",
                color: "var(--text)",
                fontSize: "0.95rem",
              }}
            >
              <option value={1}>Single day (selected date only)</option>
              <option value={3}>Next 3 days</option>
              <option value={7}>Next 7 days</option>
              <option value={14}>Next 14 days</option>
            </select>
            {repeatDays > 1 ? (
              <label
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  marginTop: "0.6rem",
                  cursor: "pointer",
                }}
              >
                <input
                  type="checkbox"
                  checked={weekdaysOnly}
                  onChange={(e) => setWeekdaysOnly(e.target.checked)}
                  style={{ width: "auto" }}
                />
                <span>Weekdays only (Mon–Fri)</span>
              </label>
            ) : null}
          </div>
        ) : null}
        <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
          <button type="submit" className="btn" disabled={submitting}>
            {submitting ? "Saving..." : editingSlotId ? "Save Changes" : "Add Free Slot"}
          </button>
          {editingSlotId ? (
            <button type="button" className="btn btn-secondary" onClick={resetForm}>
              Cancel
            </button>
          ) : null}
        </div>
      </form>

      <h3>Team Free Slots</h3>
      {loading ? (
        <p className="muted">Loading availability...</p>
      ) : slots.length === 0 ? (
        <p className="muted">No availability slots added yet.</p>
      ) : (
        <ul className="slot-list">
          {slots.map((slot) => {
            const isOwner = currentUser && slot.user_id === currentUser.id;
            return (
              <li key={slot.id} className="slot-item">
                <div>
                  <strong>{slot.date}</strong>{" "}
                  <span>
                    {format12Hour(slot.start_time)} - {format12Hour(slot.end_time)}
                  </span>
                  <div className="muted">{slot.user_name}</div>
                </div>
                {isOwner ? (
                  <div style={{ display: "flex", gap: "0.5rem", flexWrap: "wrap" }}>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      onClick={() => handleStartEdit(slot)}
                    >
                      Edit
                    </button>
                    <button
                      type="button"
                      className="btn btn-secondary"
                      disabled={deletingId === slot.id}
                      onClick={() => handleDelete(slot.id)}
                    >
                      {deletingId === slot.id ? "Deleting..." : "Delete"}
                    </button>
                  </div>
                ) : null}
              </li>
            );
          })}
        </ul>
      )}
    </div>
  );
}
