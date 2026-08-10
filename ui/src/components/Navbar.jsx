import { NavLink, useLocation } from 'react-router-dom';
import { useState } from 'react';

export default function Navbar() {
  const [menuOpen, setMenuOpen] = useState(false);
  const location = useLocation();

  const closeMenu = () => setMenuOpen(false);

  return (
    <nav className="navbar" id="main-nav">
      <NavLink to="/" className="navbar-logo" onClick={closeMenu}>
        <span className="logo-icon">G</span>
        GlassBox.AI
      </NavLink>

      <button
        className="navbar-hamburger"
        onClick={() => setMenuOpen(!menuOpen)}
        aria-label="Toggle navigation menu"
        id="nav-hamburger"
      >
        <span />
        <span />
        <span />
      </button>

      <ul className={`navbar-links ${menuOpen ? 'open' : ''}`}>
        <li>
          <NavLink
            to="/"
            end
            className={({ isActive }) => isActive ? 'active' : ''}
            onClick={closeMenu}
            id="nav-home"
          >
            Home
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/demo"
            className={({ isActive }) => isActive ? 'active' : ''}
            onClick={closeMenu}
            id="nav-demo"
          >
            Demo
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/feed"
            className={({ isActive }) => isActive ? 'active' : ''}
            onClick={closeMenu}
            id="nav-feed"
          >
            Incident Feed
          </NavLink>
        </li>
        <li>
          <NavLink
            to="/demo"
            className="navbar-cta"
            onClick={closeMenu}
            id="nav-cta"
          >
            Try Demo
          </NavLink>
        </li>
      </ul>
    </nav>
  );
}
