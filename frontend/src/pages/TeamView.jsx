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

  const [isCreator, setIsCreator] = useState(false);
  const [ntfyTopic, setNtfyTopic] = useState("");
  const [savingAlert, setSavingAlert] = useState(false);
  const [testingAlert, setTestingAlert] = useState(false);
  const [alertFeedback, setAlertFeedback] = useState("");
  const [allFreeBanner, setAllFreeBanner] = useState("");

  const handleWsMessage = useCallback(
    (msg) => {
      if (!msg) return;
      if (msg.type === "availability_updated") {
        setRefreshKey((k) => k + 1);
      } else if (msg.type === "task_updated") {
        setTaskRefreshKey((k) => k + 1);
      } else if (
        msg.type === "all_free_alert" &&
        currentUser &&
        msg.creator_id === currentUser.id
      ) {
        setAllFreeBanner(msg.message);
      }
    },
    [currentUser]
  );

  const { status: wsStatus } = useWebSocket(teamId, handleWsMessage);

  useEffect(() => {
    let active = true;
    async function fetchTeam() {
      setLoading(true);
      setError("");
      try {
        const [data, alertData] = await Promise.all([
          api.getTeam(teamId),
          api.getTeamAlerts(teamId).catch(() => ({ is_creator: false, ntfy_topic: "" })),
        ]);
        if (active) {
          setTeam(data);
          setIsCreator(Boolean(alertData.is_creator));
          setNtfyTopic(alertData.ntfy_topic || "");
        }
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

  async function handleSaveAlert(e) {
    e.preventDefault();
    setError("");
    setAlertFeedback("");
    setSavingAlert(true);
    try {
      const res = await api.updateTeamAlerts(teamId, ntfyTopic);
      setNtfyTopic(res.ntfy_topic);
      setAlertFeedback("Phone alert topic saved!");
    } catch (err) {
      setError(err.message);
    } finally {
      setSavingAlert(false);
    }
  }

  async function handleTestAlert() {
    setError("");
    setAlertFeedback("");
    setTestingAlert(true);
    try {
      await api.testTeamAlert(teamId);
      setAlertFeedback("Test message sent to your phone!");
    } catch (err) {
      setError(err.message);
    } finally {
      setTestingAlert(false);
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

      {allFreeBanner ? (
        <div className="success-banner" style={{ display: "flex", justifyContent: "space-between", alignItems: "center", gap: "0.75rem" }}>
          <span>{allFreeBanner}</span>
          <button type="button" className="btn btn-secondary btn-sm" onClick={() => setAllFreeBanner("")}>
            Dismiss
          </button>
        </div>
      ) : null}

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
          teamName={team.name}
          memberEmails={team.members.map((m) => m.email)}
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

      {isCreator ? (
        <div className="card">
          <h2>Creator Phone Alerts (ntfy)</h2>
          <p className="muted" style={{ marginBottom: "0.85rem" }}>
            Install the free <strong>ntfy</strong> app on Android/iOS, subscribe to your private topic, and save it here to get a phone push only for you whenever everyone is free.
          </p>
          {alertFeedback ? <div className="success-banner">{alertFeedback}</div> : null}
          <form onSubmit={handleSaveAlert} className="task-form" style={{ marginBottom: 0 }}>
            <input
              type="text"
              value={ntfyTopic}
              onChange={(e) => setNtfyTopic(e.target.value)}
              placeholder="e.g. aztrix-sync-9876"
              aria-label="ntfy topic name"
            />
            <button type="submit" className="btn" disabled={savingAlert}>
              {savingAlert ? "Saving..." : "Save Topic"}
            </button>
            <button
              type="button"
              className="btn btn-secondary"
              disabled={testingAlert || !ntfyTopic.trim()}
              onClick={handleTestAlert}
            >
              {testingAlert ? "Sending..." : "Send Test"}
            </button>
          </form>
        </div>
      ) : null}
    </div>
  );
}
