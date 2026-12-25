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

function buildGoogleCalendarUrl(teamName, memberEmails, sug) {
  const compactDate = sug.date.replace(/-/g, "");
  const start = sug.start_time.replace(/:/g, "");
  const end = sug.end_time.replace(/:/g, "");
  const params = new URLSearchParams({
    action: "TEMPLATE",
    text: `${teamName || "Hackathon Team"} Sync`,
    dates: `${compactDate}T${start}00/${compactDate}T${end}00`,
    ctz: "Asia/Kolkata",
    details: `Scheduled via Hackathon Time-Sync (${sug.reason})`,
  });
  if (memberEmails && memberEmails.length > 0) {
    params.set("add", memberEmails.join(","));
  }
  return `https://calendar.google.com/calendar/render?${params.toString()}`;
}

export default function OverlapView({ teamId, teamName, memberEmails, totalMembers, refreshKey }) {
  const [segments, setSegments] = useState([]);
  const [suggestions, setSuggestions] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;
    async function fetchOverlap() {
      setLoading(true);
      setError("");
      try {
        const [overlapData, suggestionData] = await Promise.all([
          api.getOverlap(teamId),
          api.getMeetingSuggestions(teamId),
        ]);
        if (active) {
          setSegments(overlapData);
          setSuggestions(suggestionData);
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

      {!loading && suggestions.length > 0 ? (
        <div
          style={{
            marginBottom: "1rem",
            padding: "0.75rem",
            borderRadius: "8px",
            border: "1px solid var(--primary)",
            backgroundColor: "rgba(56, 189, 248, 0.08)",
          }}
        >
          <strong style={{ fontSize: "0.95rem" }}>Smart Meeting Picks</strong>
          <ul className="slot-list" style={{ marginTop: "0.5rem" }}>
            {suggestions.map((sug, idx) => (
              <li key={`${sug.date}-${sug.start_time}-${idx}`} className="slot-item">
                <div>
                  <strong>
                    #{idx + 1} {sug.date} ({sug.start_time} - {sug.end_time})
                  </strong>
                  <div className="muted">{sug.reason}</div>
                </div>
                <div style={{ display: "flex", alignItems: "center", gap: "0.45rem", flexWrap: "wrap" }}>
                  <span className={`badge ${sug.all_free ? "badge-success" : ""}`}>
                    {sug.all_free ? "Best Fit" : `${sug.duration_minutes}m`}
                  </span>
                  <a
                    href={buildGoogleCalendarUrl(teamName, memberEmails, sug)}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="btn btn-secondary btn-sm"
                  >
                    Schedule Meet
                  </a>
                </div>
              </li>
            ))}
          </ul>
        </div>
      ) : null}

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
