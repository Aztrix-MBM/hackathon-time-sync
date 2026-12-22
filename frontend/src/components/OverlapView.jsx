import { useEffect, useState } from "react";
import { api } from "../api/api";

function formatTime(timeStr) {
  return timeStr ? timeStr.slice(0, 5) : "";
}

function groupByDate(segments) {
  const grouped = {};
  for (const seg of segments) {
    if (!grouped[seg.date]) {
      grouped[seg.date] = [];
    }
    grouped[seg.date].push(seg);
  }
  return Object.entries(grouped);
}

export default function OverlapView({ teamId, totalMembers, refreshKey }) {
  const [segments, setSegments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function fetchOverlap() {
      setLoading(true);
      setError("");
      try {
        const data = await api.getOverlap(teamId);
        if (active) {
          setSegments(data);
        }
      } catch (err) {
        if (active) {
          setError(err.message);
        }
      } finally {
        if (active) {
          setLoading(false);
        }
      }
    }
    fetchOverlap();
    return () => {
      active = false;
    };
  }, [teamId, refreshKey]);

  const dateGroups = groupByDate(segments);

  return (
    <div className="card">
      <h2>Team Overlap (IST)</h2>
      <p className="muted" style={{ marginBottom: "1rem" }}>
        Green slots show when everyone in the team is free.
      </p>

      {error ? <div className="error-banner">{error}</div> : null}

      {loading ? (
        <p className="muted">Calculating overlap...</p>
      ) : dateGroups.length === 0 ? (
        <p className="muted">No overlapping slots yet. Add availability to see when the team is free.</p>
      ) : (
        <div className="overlap-groups">
          {dateGroups.map(([day, daySegments]) => (
            <div key={day} className="overlap-date-group">
              <h3>{day}</h3>
              <ul className="slot-list">
                {daySegments.map((seg, idx) => (
                  <li
                    key={`${day}-${seg.start_time}-${idx}`}
                    className={`slot-item ${seg.all_free ? "overlap-all-free" : "overlap-partial"}`}
                  >
                    <div>
                      <strong>
                        {formatTime(seg.start_time)} - {formatTime(seg.end_time)}
                      </strong>
                      <div className="muted">{seg.free_member_names.join(", ")}</div>
                    </div>
                    <span className={`badge ${seg.all_free ? "badge-success" : ""}`}>
                      {seg.all_free
                        ? "All Free!"
                        : `${seg.free_member_names.length} / ${totalMembers} free`}
                    </span>
                  </li>
                ))}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
