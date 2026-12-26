import { Link, useNavigate } from "react-router-dom";

export default function Navbar({ user, onLogout }) {
  const navigate = useNavigate();

  function handleLogout() {
    onLogout();
    navigate("/login");
  }

  return (
    <nav className="navbar">
      <Link to="/dashboard" className="navbar-brand" style={{ display: "inline-flex", alignItems: "center", gap: "0.6rem" }}>
        <img src="/logo.jpg" alt="Hackathon Time-Sync logo" className="brand-logo" />
        <span>Hackathon Time-Sync</span>
      </Link>
      {user ? (
        <div className="navbar-actions">
          <span className="muted">Hi, {user.name}</span>
          <button type="button" className="btn btn-secondary" onClick={handleLogout}>
            Logout
          </button>
        </div>
      ) : null}
    </nav>
  );
}
