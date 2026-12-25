import { useCallback, useEffect, useState } from "react";
import { api } from "../api/api";

export default function DiscoverTeammates() {
  const [skills, setSkills] = useState("");
  const [availableHours, setAvailableHours] = useState("");
  const [bio, setBio] = useState("");
  const [isOpen, setIsOpen] = useState(false);

  const [loadingProfile, setLoadingProfile] = useState(true);
  const [saving, setSaving] = useState(false);
  const [saveMessage, setSaveMessage] = useState("");

  const [skillFilter, setSkillFilter] = useState("");
  const [teammates, setTeammates] = useState([]);
  const [loadingList, setLoadingList] = useState(true);
  const [error, setError] = useState("");

  const loadTeammates = useCallback(async (filterVal = "") => {
    setLoadingList(true);
    try {
      const list = await api.discoverUsers(filterVal);
      setTeammates(list);
    } catch (err) {
      setError(err.message);
    } finally {
      setLoadingList(false);
    }
  }, []);

  useEffect(() => {
    let active = true;
    async function init() {
      setLoadingProfile(true);
      try {
        const me = await api.getMyProfile();
        if (!active) return;
        setSkills(me.skills || "");
        setAvailableHours(me.available_hours || "");
        setBio(me.bio || "");
        setIsOpen(Boolean(me.is_open_for_hackathons));
      } catch (err) {
        if (active) setError(err.message);
      } finally {
        if (active) setLoadingProfile(false);
      }
    }
    init();
    loadTeammates("");
    return () => {
      active = false;
    };
  }, [loadTeammates]);

  async function handleSaveProfile(e) {
    e.preventDefault();
    setError("");
    setSaveMessage("");
    setSaving(true);
    try {
      await api.updateMyProfile({
        skills,
        available_hours: availableHours,
        bio,
        is_open_for_hackathons: isOpen,
      });
      setSaveMessage("Profile updated!");
      await loadTeammates(skillFilter);
      setTimeout(() => setSaveMessage(""), 2500);
    } catch (err) {
      setError(err.message);
    } finally {
      setSaving(false);
    }
  }

  function handleSearch(e) {
    e.preventDefault();
    setError("");
    loadTeammates(skillFilter);
  }

  return (
    <div className="grid-2" style={{ marginTop: "1.25rem" }}>
      <div className="card">
        <h2>My Hackathon Status</h2>
        <p className="muted" style={{ marginBottom: "1rem" }}>
          Declare your general free hours & skills so teams looking for members can find you.
        </p>
        {error ? <div className="error-banner">{error}</div> : null}
        {saveMessage ? <div className="success-banner">{saveMessage}</div> : null}

        {loadingProfile ? (
          <p className="muted">Loading profile...</p>
        ) : (
          <form onSubmit={handleSaveProfile}>
            <div className="form-group">
              <label
                style={{
                  display: "flex",
                  alignItems: "center",
                  gap: "0.5rem",
                  cursor: "pointer",
                  color: "var(--text)",
                }}
              >
                <input
                  type="checkbox"
                  checked={isOpen}
                  onChange={(e) => setIsOpen(e.target.checked)}
                  style={{ width: "auto" }}
                />
                <span>Open for Hackathons / Projects</span>
              </label>
            </div>
            <div className="form-group">
              <label htmlFor="profile-skills">Skills</label>
              <input
                id="profile-skills"
                type="text"
                value={skills}
                onChange={(e) => setSkills(e.target.value)}
                placeholder="e.g. React, FastAPI, UI/UX"
              />
            </div>
            <div className="form-group">
              <label htmlFor="profile-hours">Available Hours (IST)</label>
              <input
                id="profile-hours"
                type="text"
                value={availableHours}
                onChange={(e) => setAvailableHours(e.target.value)}
                placeholder="e.g. Weekdays 6-9 PM, Weekends full day"
              />
            </div>
            <div className="form-group">
              <label htmlFor="profile-bio">Short Note</label>
              <input
                id="profile-bio"
                type="text"
                value={bio}
                onChange={(e) => setBio(e.target.value)}
                placeholder="e.g. Looking for an AI/Web hackathon team"
              />
            </div>
            <button type="submit" className="btn" disabled={saving}>
              {saving ? "Saving..." : "Save Status"}
            </button>
          </form>
        )}
      </div>

      <div className="card">
        <h2>Discover Available Teammates</h2>
        <p className="muted" style={{ marginBottom: "0.85rem" }}>
          Browse users who are currently open for hackathons & projects.
        </p>

        <form onSubmit={handleSearch} className="task-form">
          <input
            type="text"
            value={skillFilter}
            onChange={(e) => setSkillFilter(e.target.value)}
            placeholder="Filter by skill (e.g. React)..."
            aria-label="Filter teammates by skill"
          />
          <button type="submit" className="btn btn-secondary">
            Search
          </button>
        </form>

        {loadingList ? (
          <p className="muted">Loading available teammates...</p>
        ) : teammates.length === 0 ? (
          <p className="muted">No teammates marked open yet.</p>
        ) : (
          <ul className="slot-list">
            {teammates.map((person) => (
              <li key={person.user_id} className="slot-item">
                <div>
                  <div style={{ display: "flex", alignItems: "center", gap: "0.5rem", flexWrap: "wrap" }}>
                    <strong>{person.name}</strong>
                    <span className="badge badge-success">Open</span>
                  </div>
                  {person.skills ? (
                    <div style={{ fontSize: "0.9rem", marginTop: "0.2rem" }}>
                      Skills: {person.skills}
                    </div>
                  ) : null}
                  {person.available_hours ? (
                    <div className="muted">Free (IST): {person.available_hours}</div>
                  ) : null}
                  {person.bio ? <div className="muted">{person.bio}</div> : null}
                </div>
              </li>
            ))}
          </ul>
        )}
      </div>
    </div>
  );
}
