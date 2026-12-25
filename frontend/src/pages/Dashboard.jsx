import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { api } from "../api/api";
import DiscoverTeammates from "../components/DiscoverTeammates";

export default function Dashboard() {
  const [teams, setTeams] = useState([]);
  const [loadingTeams, setLoadingTeams] = useState(true);
  const [error, setError] = useState("");
  const [copiedCode, setCopiedCode] = useState("");

  const [teamName, setTeamName] = useState("");
  const [endTime, setEndTime] = useState("");
  const [creating, setCreating] = useState(false);

  const [inviteCode, setInviteCode] = useState("");
  const [joining, setJoining] = useState(false);

  async function loadTeams() {
    setError("");
    setLoadingTeams(true);
    try {
      const data = await api.listTeams();
      setTeams(data);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingTeams(false);
    }
  }

  useEffect(() => {
    loadTeams();
  }, []);

  async function handleCreateTeam(e) {
    e.preventDefault();
    setError("");
    setCreating(true);
    try {
      const isoEndTime = new Date(endTime).toISOString();
      const created = await api.createTeam({
        name: teamName,
        hackathon_end_time: isoEndTime,
      });
      setTeams((prev) => [...prev, created]);
      setTeamName("");
      setEndTime("");
    } catch (err) {
      setError(err.message);
    } finally {
      setCreating(false);
    }
  }

  async function handleJoinTeam(e) {
    e.preventDefault();
    setError("");
    setJoining(true);
    try {
      const joined = await api.joinTeam(inviteCode);
      setTeams((prev) => {
        const exists = prev.some((t) => t.id === joined.id);
        return exists ? prev.map((t) => (t.id === joined.id ? joined : t)) : [...prev, joined];
      });
      setInviteCode("");
    } catch (err) {
      setError(err.message);
    } finally {
      setJoining(false);
    }
  }

  async function handleCopyCode(code) {
    try {
      await navigator.clipboard.writeText(code);
      setCopiedCode(code);
      setTimeout(() => setCopiedCode(""), 2000);
    } catch {
      setError("Could not copy invite code to clipboard");
    }
  }

  return (
    <div className="container">
      <h1>Dashboard</h1>
      {error ? <div className="error-banner">{error}</div> : null}

      <div className="grid-2">
        <div className="card">
          <h2>Create a Team</h2>
          <form onSubmit={handleCreateTeam}>
            <div className="form-group">
              <label htmlFor="team-name">Team Name</label>
              <input
                id="team-name"
                type="text"
                value={teamName}
                onChange={(e) => setTeamName(e.target.value)}
                placeholder="e.g. Night Owls"
                required
              />
            </div>
            <div className="form-group">
              <label htmlFor="hackathon-end">Hackathon End Time</label>
              <input
                id="hackathon-end"
                type="datetime-local"
                value={endTime}
                onChange={(e) => setEndTime(e.target.value)}
                required
              />
            </div>
            <button type="submit" className="btn" disabled={creating}>
              {creating ? "Creating..." : "Create Team"}
            </button>
          </form>
        </div>

        <div className="card">
          <h2>Join via Invite Code</h2>
          <form onSubmit={handleJoinTeam}>
            <div className="form-group">
              <label htmlFor="invite-code">Invite Code</label>
              <input
                id="invite-code"
                type="text"
                value={inviteCode}
                onChange={(e) => setInviteCode(e.target.value)}
                placeholder="e.g. A1B2C3D4"
                required
              />
            </div>
            <button type="submit" className="btn" disabled={joining}>
              {joining ? "Joining..." : "Join Team"}
            </button>
          </form>
        </div>
      </div>

      <div className="card">
        <h2>My Teams</h2>
        {loadingTeams ? (
          <p className="muted">Loading teams...</p>
        ) : teams.length === 0 ? (
          <p className="muted">You are not in any team yet. Create or join one above.</p>
        ) : (
          <div className="team-list">
            {teams.map((team) => (
              <div key={team.id} className="team-item">
                <div>
                  <h3>
                    <Link to={`/teams/${team.id}`}>{team.name}</Link>
                  </h3>
                  <p className="muted">
                    Members: {team.members.length} | Ends (IST):{" "}
                    {new Date(team.hackathon_end_time).toLocaleString("en-US", {
                      timeZone: "Asia/Kolkata",
                    })}
                  </p>
                </div>
                <div className="invite-box">
                  <span>{team.invite_code}</span>
                  <button
                    type="button"
                    className="btn btn-secondary"
                    onClick={() => handleCopyCode(team.invite_code)}
                  >
                    {copiedCode === team.invite_code ? "Copied!" : "Copy"}
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      <DiscoverTeammates />
    </div>
  );
}
