import { useEffect, useState } from "react";
import { api } from "../api/api";

function formatTime(timeStr) {
  if (!timeStr) return "";
  const [hStr, mStr] = timeStr.slice(0, 5).split(":");
  const h = Number(hStr);
  const period = h >= 12 ? "PM" : "AM";
  const h12 = h % 12 === 0 ? 12 : h % 12;
  return `${h12}:${mStr} ${period}`;
}

function getNowIst() {
  const parts = new Intl.DateTimeFormat("en-CA", {
    timeZone: "Asia/Kolkata",
    year: "numeric",
    month: "2-digit",
    day: "2-digit",
    hour: "2-digit",
    minute: "2-digit",
    hour12: false,
  }).formatToParts(new Date());
  const map = Object.fromEntries(parts.map((p) => [p.type, p.value]));
  const hour = map.hour === "24" ? "00" : map.hour;
  return { date: `${map.year}-${map.month}-${map.day}`, time: `${hour}:${map.minute}` };
}

function isSlotExpired(dateStr, endTimeStr, nowIst) {
  const endHm = endTimeStr ? endTimeStr.slice(0, 5) : "";
  return dateStr < nowIst.date || (dateStr === nowIst.date && endHm <= nowIst.time);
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
  const nowIst = getNowIst();
  const upcomingSuggestions = suggestions.filter(
    (sug) => !isSlotExpired(sug.date, sug.end_time, nowIst)
  );

  return (
    <div className="card">
      <h2>Team Overlap (IST)</h2>
      <p className="muted" style={{ marginBottom: "1rem" }}>
        Green slots show when everyone in the team is free.
      </p>

      {error ? <div className="error-banner">{error}</div> : null}

      {!loading && upcomingSuggestions.length > 0 ? (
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
            {upcomingSuggestions.map((sug, idx) => (
              <li key={`${sug.date}-${sug.start_time}-${idx}`} className="slot-item">
                <div>
                  <strong>
                    #{idx + 1} {sug.date} ({formatTime(sug.start_time)} - {formatTime(sug.end_time)})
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
                {daySegments.map((seg, idx) => {
                  const expired = isSlotExpired(day, seg.end_time, nowIst);
                  return (
                    <li
                      key={`${day}-${seg.start_time}-${idx}`}
                      className={`slot-item ${!expired && seg.all_free ? "overlap-all-free" : "overlap-partial"}`}
                      style={expired ? { opacity: 0.55 } : undefined}
                    >
                      <div>
                        <strong>
                          {formatTime(seg.start_time)} - {formatTime(seg.end_time)}
                        </strong>
                        <div className="muted">{seg.free_member_names.join(", ")}</div>
                      </div>
                      <span className={`badge ${!expired && seg.all_free ? "badge-success" : ""}`}>
                        {expired
                          ? "Expired"
                          : seg.all_free
                          ? "All Free!"
                          : `${seg.free_member_names.length} / ${totalMembers} free`}
                      </span>
                    </li>
                  );
                })}
              </ul>
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
