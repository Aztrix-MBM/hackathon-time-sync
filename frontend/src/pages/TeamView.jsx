import { useCallback, useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { api } from "../api/api";
import AvailabilityGrid from "../components/AvailabilityGrid";
import CountdownTimer from "../components/CountdownTimer";
import OverlapView from "../components/OverlapView";
import TaskBoard from "../components/TaskBoard";
import { useWebSocket } from "../hooks/useWebSocket";

export default function TeamView({ currentUser }) {
  const { teamId } = useParams();
  const [team, setTeam] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);
  const [refreshKey, setRefreshKey] = useState(0);
  const [taskRefreshKey, setTaskRefreshKey] = useState(0);

  const handleWsMessage = useCallback((msg) => {
    if (!msg) return;
    if (msg.type === "availability_updated") {
      setRefreshKey((k) => k + 1);
    } else if (msg.type === "task_updated") {
      setTaskRefreshKey((k) => k + 1);
    }
  }, []);

  const { status: wsStatus } = useWebSocket(teamId, handleWsMessage);

  useEffect(() => {
    let active = true;
    async function fetchTeam() {
      setLoading(true);
      setError("");
      try {
        const data = await api.getTeam(teamId);
        if (active) setTeam(data);
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoading(false);
      }
    }
    fetchTeam();
    return () => {
      active = false;
    };
  }, [teamId]);

  async function handleCopyInvite() {
    if (!team) return;
    try {
      await navigator.clipboard.writeText(team.invite_code);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch {
      setError("Could not copy invite code");
    }
  }

  if (loading) {
    return (
      <div className="container">
        <p className="muted">Loading team...</p>
      </div>
    );
  }

  if (error) {
    return (
      <div className="container">
        <div className="error-banner">{error}</div>
        <Link to="/dashboard">Back to Dashboard</Link>
      </div>
    );
  }

  return (
    <div className="container">
      <p style={{ marginBottom: "0.75rem" }}>
        <Link to="/dashboard">&larr; Back to Dashboard</Link>
      </p>

      <div className="card">
        <div
          style={{
            display: "flex",
            justifyContent: "space-between",
            alignItems: "center",
            flexWrap: "wrap",
            gap: "1rem",
          }}
        >
          <div>
            <div style={{ display: "flex", alignItems: "center", gap: "0.65rem", flexWrap: "wrap" }}>
              <h1 style={{ marginBottom: 0 }}>{team.name}</h1>
              {wsStatus === "connected" ? (
                <span className="badge badge-success">Live</span>
              ) : wsStatus === "reconnecting" ? (
                <span className="badge badge-warning">Reconnecting...</span>
              ) : null}
            </div>
            <p className="muted" style={{ marginTop: "0.35rem" }}>
              Hackathon ends (IST):{" "}
              {new Date(team.hackathon_end_time).toLocaleString("en-US", {
                timeZone: "Asia/Kolkata",
              })}
            </p>
          </div>
          <div style={{ display: "flex", alignItems: "center", gap: "0.75rem", flexWrap: "wrap" }}>
            <CountdownTimer endTime={team.hackathon_end_time} />
            <div className="invite-box">
              <span>Invite: {team.invite_code}</span>
              <button type="button" className="btn btn-secondary" onClick={handleCopyInvite}>
                {copied ? "Copied!" : "Copy"}
              </button>
            </div>
          </div>
        </div>
      </div>

      <TaskBoard
        teamId={teamId}
        members={team.members}
        refreshKey={taskRefreshKey}
      />

      <div className="grid-2">
        <AvailabilityGrid
          teamId={teamId}
          currentUser={currentUser}
          refreshKey={refreshKey}
          onAvailabilityChange={() => setRefreshKey((k) => k + 1)}
        />
        <OverlapView
          teamId={teamId}
          totalMembers={team.members.length}
          refreshKey={refreshKey}
        />
      </div>

      <div className="card">
        <h2>Team Members ({team.members.length})</h2>
        <ul style={{ listStyle: "none", display: "grid", gap: "0.5rem" }}>
          {team.members.map((member) => (
            <li key={member.id} className="team-item">
              <span>{member.name}</span>
              <span className="muted">{member.email}</span>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
}
