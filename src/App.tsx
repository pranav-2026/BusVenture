import { useEffect, useState } from 'react';

const journeys = [
  { from: 'Salem', to: 'Chennai', note: 'A smoother way to plan your next trip', tag: 'Popular route' },
  { from: 'Coimbatore', to: 'Bengaluru', note: 'Compare journeys in one place', tag: 'Coming soon' },
  { from: 'Madurai', to: 'Trichy', note: 'Clear details, fewer surprises', tag: 'Coming soon' },
];

const audiences = [
  { number: '01', title: 'For passengers', description: 'Discover routes, compare services and keep your booking details together.', action: 'Passenger experience' },
  { number: '02', title: 'For operators', description: 'Manage fleets, schedules, seat layouts and day-to-day operations.', action: 'Operator workspace' },
  { number: '03', title: 'For administrators', description: 'Review platform activity with clear permissions and accountable actions.', action: 'Admin workspace' },
];

// Route search form state interface
interface RouteSearchForm {
  from: string;
  to: string;
  date: string;
  passengers: string;
}

export default function App() {
  const [dark, setDark] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [searchForm, setSearchForm] = useState<RouteSearchForm>({
    from: '',
    to: '',
    date: '',
    passengers: '',
  });

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }, [dark]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">Skip to content</a>
      <header className="site-header">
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
          <span /><span />
        </button>

        <nav id="primary-navigation" className={menuOpen ? 'primary-nav is-open' : 'primary-nav'} aria-label="Main navigation">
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
          <a className="button button-small button-dark" href="#platform">Get started <span aria-hidden="true">↗</span></a>
        </div>
      </header>

      <main id="main-content">
        <section className="hero-section" id="home">
          <div className="hero-copy">
            <div className="eyebrow"><span className="eyebrow-line" /> THE JOURNEY, REIMAGINED</div>
            <h1>Good journeys<br />start <span>with clarity.</span></h1>
            <p className="hero-description">One thoughtful place to discover bus journeys, connect with trusted operators and make every trip feel simpler.</p>
            <div className="hero-actions">
              <a className="button button-primary" href="#passengers">Explore BusVenture <span aria-hidden="true">→</span></a>
              <a className="text-link" href="#platform">See how it works <span aria-hidden="true">↗</span></a>
            </div>
            <div className="hero-footnote"><span className="live-dot" /> Built around better travel experiences</div>
          </div>

          <div className="hero-visual" aria-label="Illustration of a bus travelling along a road">
            <div className="visual-orbit orbit-one" />
            <div className="visual-orbit orbit-two" />
            <div className="sun-disc" />
            <div className="visual-label label-top"><span>01</span> PLAN WITH CONFIDENCE</div>
            <div className="road">
              <div className="road-line" />
              <div className="bus-illustration">
                <div className="bus-destination">YOUR NEXT STOP</div>
                <div className="bus-windows"><i /><i /><i /><i /></div>
                <div className="bus-lower"><span>BUSVENTURE</span><b>→</b></div>
                <div className="bus-wheel wheel-left" /><div className="bus-wheel wheel-right" />
              </div>
            </div>
            <div className="visual-label label-bottom"><span>02</span> ENJOY THE RIDE</div>
            <div className="floating-note"><span className="note-icon">↗</span><span><b>Every mile matters.</b><small>Make yours a better one.</small></span></div>
          </div>
        </section>

        <section className="route-strip" aria-label="Platform principles">
          <div><span className="strip-index">01 /</span><b>Discover</b><span>Find the journey that fits.</span></div>
          <div><span className="strip-index">02 /</span><b>Connect</b><span>Bring passengers and operators together.</span></div>
          <div><span className="strip-index">03 /</span><b>Travel</b><span>Keep the important details close.</span></div>
        </section>

        <section className="audience-section section-wrap" id="platform">
          <div className="section-heading">
            <div><div className="eyebrow"><span className="eyebrow-line" /> ONE PLATFORM, THREE EXPERIENCES</div><h2>Designed around<br />the way you travel.</h2></div>
            <p>Whether you're planning a trip or running a fleet, BusVenture brings the essentials into one considered experience.</p>
          </div>
          <div className="audience-grid">
            {audiences.map((item) => (
              <article className="audience-card" key={item.number} id={item.number === '01' ? 'passengers' : item.number === '02' ? 'operators' : undefined}>
                <div className="card-topline"><span>{item.number}</span><span aria-hidden="true">↗</span></div>
                <div className="card-symbol" aria-hidden="true">{item.number === '01' ? '⌁' : item.number === '02' ? '▤' : '⌘'}</div>
                <h3>{item.title}</h3>
                <p>{item.description}</p>
                <div className="card-footer">{item.action}<span aria-hidden="true">↗</span></div>
              </article>
            ))}
          </div>
        </section>

        <section className="routes-section section-wrap" id="passenger-routes">
          <div className="routes-heading">
            <div><div className="eyebrow"><span className="eyebrow-line" /> MADE FOR THE ROAD AHEAD</div><h2>Start with somewhere.</h2></div>
            <p>Explore a few journeys that help illustrate the passenger experience we're building.</p>
          </div>
          {/* Search query summary */}
          {searchForm.from || searchForm.to ? (
            <div className="search-query-summary">
              <p>
                <strong>Searching from:</strong> {searchForm.from || 'anywhere'} &nbsp;to&emsp;
                <strong> {searchForm.to || 'anywhere'}</strong>
              </p>
            </div>
          ) : null}
          <div className="route-search-controls">
            <label html="search-from" className="sr-only">
              From
              <input
                type="text"
                placeholder="From"
                value={searchForm.from}
                onChange={(e) => setSearchForm({ ...searchForm, from: e.target.value })}
                aria-label="Origin stop"
              />
            </label>
            <label html="search-to" className="sr-only">
              To
              <input
                type="text"
                placeholder="To"
                value={searchForm.to}
                onChange={(e) => setSearchForm({ ...searchForm, to: e.target.value })}
                aria-label="Destination stop"
              />
            </label>
            <button type="button" className="button button-small" onClick={() => alert('Route search will be available when backend is connected')}>
              Search Routes
            </button>
          </div>
          <div className="route-grid">
            {journeys.map((journey, index) => (
              <article className="route-card" key={journey.from}>
                <div className="route-card-top"><span>{journey.tag}</span><span>0{index + 1}</span></div>
                <div className="route-points"><span>{journey.from}</span><span className="route-arrow" aria-hidden="true">→</span><span>{journey.to}</span></div>
                <p>{journey.note}</p>
              </article>
            ))}
          </div>
          <p className="demo-note">Illustrative routes only. Live schedules, fares and seat availability will appear when the booking services are connected.</p>
        </section>

        <section className="closing-banner section-wrap">
          <div><div className="eyebrow"><span className="eyebrow-line" /> THE ROAD AHEAD</div><h2>A better travel experience<br />is taking shape.</h2></div>
          <a className="button button-light" href="#home">Back to top <span aria-hidden="true">↑</span></a>
        </section>
      </main>

      <footer className="site-footer">
        <a className="brand footer-brand" href="#home"><span className="brand-mark" aria-hidden="true">B</span><span>busventure<span className="brand-period">.</span></span></a>
        <span>Thoughtfully building better journeys.</span>
        <span>© {new Date().getFullYear()} BusVenture</span>
      </footer>
    </div>
  );
}
