import { useEffect, useState } from 'react';

type Journey = {
  from: string;
  to: string;
  note: string;
  tag: string;
};

type Audience = {
  number: string;
  title: string;
  description: string;
  action: string;
};

const journeys: Journey[] = [
  { from: 'Salem', to: 'Chennai', note: 'A smoother way to plan your next trip', tag: 'Popular route' },
  { from: 'Coimbatore', to: 'Bengaluru', note: 'Compare journeys in one place', tag: 'Coming soon' },
  { from: 'Madurai', to: 'Trichy', note: 'Clear details, fewer surprises', tag: 'Coming soon' },
];

const audiences: Audience[] = [
  { number: '01', title: 'For passengers', description: 'Discover routes, compare services and keep your booking details together.', action: 'Passenger experience' },
  { number: '02', title: 'For operators', description: 'Manage fleets, schedules, seat layouts and day-to-day operations.', action: 'Operator workspace' },
  { number: '03', title: 'For administrators', description: 'Review platform activity with clear permissions and accountable actions.', action: 'Admin workspace' },
];

export default function App() {
  const [dark, setDark] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }, [dark]);

  return (
    <div className="app-shell" aria-roledialog="off">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header" aria-label="Main header">
        <a className="brand" href="#home" aria-label="BusVenture home">
          <span className="brand-mark" aria-hidden="true">B</span>
          <span>busventure<span className="brand-period">.</span></span>
        </a>

        <button
          className="menu-toggle"
          type="button"
          aria-expanded={menuOpen}
          aria-controls="primary-navigation"
          aria-label={menuOpen ? 'Close navigation menu' : 'Open navigation menu'}
          onClick={() => setMenuOpen((open) => !open)}
        >
          <span aria-hidden="true" /><span aria-hidden="true" />
        </button>

        <nav
          id="primary-navigation"
          className={menuOpen ? 'primary-nav is-open' : 'primary-nav'}
          aria-label="Main navigation"
        >
          <a href="#passengers" onClick={() => setMenuOpen(false)}>Passengers</a>
          <a href="#operators" onClick={() => setMenuOpen(false)}>Operators</a>
          <a href="#platform" onClick={() => setMenuOpen(false)}>Our platform</a>
        </nav>

        <div className="header-actions">
          <button
            className="theme-toggle"
            type="button"
            onClick={() => setDark((value) => !value)}
            aria-label={dark ? 'Switch to light mode' : 'Switch to dark mode'}
            title={dark ? 'Switch to light mode' : 'Switch to dark mode'}
          >
            <span aria-hidden="true">{dark ? '☼' : '◐'}</span>
            <span className="theme-label">{dark ? 'Light' : 'Dark'}</span>
          </button>
          <a
            className="button button-small button-dark"
            href="#platform"
            target="_blank"
            rel="noopener noreferrer"
          >
            Get started <span aria-hidden="true">→</span>
          </a>
        </div>
      </header>

      <main id="main-content">
        <section className="hero-section" id="home">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-line" /> THE JOURNEY, REIMAGINED</div>
            <h1>Good journeys<br />start <span>with clarity.</span></h1>
            <p className="hero-description">
              One thoughtful place to discover bus journeys, connect with trusted operators and make every trip feel simpler.
            </p>
            <div className="hero-actions">
              <a className="button button-primary" href="#passengers">
                Explore BusVenture <span aria-hidden="true">→</span>
              </a>
              <a className="text-link" href="#platform">
                See how it works <span aria-hidden="true">↗</span>
              </a>
            </div>
            <div className="hero-footnote">
              <span className="live-dot" /> Built around better travel experiences
            </div>
          </div>

          <div
            className="hero-visual"
            aria-label="Illustration of a bus travelling along a road"
          >
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="sun-disc" />
            <div className="visual-label label-top">
              <span>01</span> PLAN WITH CONFIDENCE
            </div>
            <div className="road">
              <div className="road-line" />
              <div className="bus-illustration">
                <div className="bus-destination">YOUR NEXT STOP</div>
                <div className="bus-windows">
                  <i aria-hidden="true" />
                  <i aria-hidden="true" />
                  <i aria-hidden="true" />
                  <i aria-hidden="true" />
                </div>
                <div className="bus-lower">
                  <span>BUSVENTURE</span><b>→</b>
                </div>
                <div className="bus-wheel wheel-left" />
                <div className="bus-wheel wheel-right" />
              </div>
            </div>
            <div className="visual-label label-bottom">
              <span>02</span> ENJOY THE RIDE
            </div>
            <div className="floating-note">
              <span className="note-icon">↗</span>
              <span>
                <b>Every mile matters.</b>
                <small>Make yours a better one.</small>
              </span>
            </div>
          </div>
        </section>

        <section className="route-strip" aria-label="Platform principles">
          <div>
            <span className="strip-index">01 /</span>
            <b>Discover</b>
            <span>Find the journey that fits.</span>
          </div>
          <div>
            <span className="strip-index">02 /</span>
            <b>Connect</b>
            <span>Bring passengers and operators together.</span>
          </div>
          <div>
            <span className="strip-index">03 /</span>
            <b>Travel</b>
            <span>Keep the important details close.</span>
          </div>
        </section>

        <section className="audience-section section-wrap" id="platform">
          <div className="section-heading">
            <div>
              <div className="eyebrow">
                <span className="eyebrow-line" /> ONE PLATFORM, THREE EXPERIENCES
              </div>
              <h2>Designed around<br />the way you travel.</h2>
            </div>
            <p>
              Whether you're planning a trip or running a fleet, BusVenture brings the essentials into one considered experience.
            </p>
          </div>
          <div className="audience-grid">
            {audiences.map((item) => (
              <article
                className="audience-card"
                key={item.number}
                id={item.number === '01' ? 'passengers' : item.number === '02' ? 'operators' : undefined}
                role="button"
                tabIndex={0}
                onClick={() => alert(`${item.title}: ${item.action}`)}
                aria-label={`${item.title} - ${item.description}`}
              >
                <div className="card-topline">
                  <span>{item.number}</span>
                  <span aria-hidden="true">↗</span>
                </div>
                <div className="card-symbol" aria-hidden="true">
                  {item.number === '01' ? '⌁' : item.number === '02' ? '▤' : '⌘'}
                </div>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
                <div className="card-footer">
                  {item.action}<span aria-hidden="true">↗</span>
                </div>
              </article>
            ))}
          </div>
        </section>

        <section className="routes-section section-wrap" id="passenger-routes">
          <div className="routes-heading">
            <div>
              <div className="eyebrow">
                <span className="eyebrow-line" /> MADE FOR THE ROAD AHEAD
              </div>
              <h2>Start with somewhere.</h2>
            </div>
            <p>
              Explore a few journeys that help illustrate the passenger experience we're building.
            </p>
          </div>
          <div className="route-grid">
            {journeys.map((journey, index) => (
              <article
                className="route-card"
                key={journey.from}
                aria-label={`From ${journey.from} to ${journey.to}: ${journey.tag}`}
              >
                <div className="route-card-top">
                  <span>{journey.tag}</span><span>0{index + 1}</span>
                </div>
                <div className="route-points">
                  <span>{journey.from}</span>
                  <span className="route-arrow" aria-hidden="true">→</span>
                  <span>{journey.to}</span>
                </div>
                <p>{journey.note}</p>
              </article>
            ))}
          </div>
          <p className="demo-note">
            Illustrative routes only. Live schedules, fares and seat availability will appear when the booking services are connected.
          </p>
        </section>

        <section className="closing-banner section-wrap">
          <div>
            <div className="eyebrow">
              <span className="eyebrow-line" /> THE ROAD AHEAD
            </div>
            <h2>A better travel experience<br />is taking shape.</h2>
          </div>
          <a
            className="button button-light"
            href="#home"
            aria-label="Back to top"
          >
            Back to top <span aria-hidden="true">↑</span>
          </a>
        </section>
      </main>

      <footer className="site-footer" aria-label="Site footer">
        <a className="brand footer-brand" href="#home">
          <span className="brand-mark" aria-hidden="true">B</span>
          <span>busventure<span className="brand-period">.</span></span>
        </a>
        <span>Thoughtfully building better journeys.</span>
        <span>© {new Date().getFullYear()} BusVenture</span>
      </footer>
    </div>
  );
}
