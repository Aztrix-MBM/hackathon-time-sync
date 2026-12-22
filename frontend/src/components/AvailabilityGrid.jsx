import { useCallback, useEffect, useState } from "react";
import { api } from "../api/api";

function toTimeInputValue(timeStr) {
  // Backend returns HH:MM:SS; <input type="time"> expects HH:MM
  return timeStr ? timeStr.slice(0, 5) : "";
}

function toApiTime(timeStr) {
  return timeStr.length === 5 ? `${timeStr}:00` : timeStr;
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
                    {toTimeInputValue(slot.start_time)} - {toTimeInputValue(slot.end_time)}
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
