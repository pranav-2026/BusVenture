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

// Passenger discovery state
const DEFAULT_FROM = 'Salem';
const DEFAULT_TO = 'Chennai';
const DEFAULT_DATE = new Date().toISOString().split('T')[0];
const DEFAULT_PAX = 1;

export default function App() {
  const [dark, setDark] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [from, setFrom] = useState(DEFAULT_FROM);
  const [to, setTo] = useState(DEFAULT_TO);
  const [date, setDate] = useState(DEFAULT_DATE);
  const [pax, setPax] = useState(DEFAULT_PAX);
  const [searching, setSearching] = useState(false);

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

        {/* === Passenger Discovery Screen === */}
        <section className="discovery-section section-wrap" id="passenger-discovery">
          <div className="discovery-container">
            <div className="section-heading">
              <div><div className="eyebrow"><span className="eyebrow-line" /> WHERE WOULD YOU LIKE TO GO?</div><h2>Discover journeys</h2></div>
              <p>Find the best bus routes for your trip. Enter your origin, destination, travel date, and number of passengers.</p>
            </div>

            <form
              className="discovery-form"
              onSubmit={e => {
                e.preventDefault();
                setSearching(true);
                // Simulate search - in production this would call /trips API
                setTimeout(() => setSearching(false), 1500);
              }}
            >
              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="from" className="form-label">
                    From
                    <span className="form-asterisk">*</span>
                  </label>
                  <select
                    id="from"
                    name="from"
                    value={from}
                    onChange={e => setFrom(e.target.value)}
                    aria-label="Origin location"
                  >
                    <option value="Salem">Salem</option>
                    <option value="Coimbatore">Coimbatore</option>
                    <option value="Madurai">Madurai</option>
                    <option value="Chennai">Chennai</option>
                    <option value="Bengaluru">Bengaluru</option>
                    <option value="Trichy">Trichy</option>
                  </select>
                  <span className="form-error" aria-live="polite"></span>
                </div>

                <div className="form-group">
                  <label htmlFor="to" className="form-label">
                    To
                    <span className="form-asterisk">*</span>
                  </label>
                  <select
                    id="to"
                    name="to"
                    value={to}
                    onChange={e => setTo(e.target.value)}
                    aria-label="Destination location"
                  >
                    <option value="Chennai">Chennai</option>
                    <option value="Bengaluru">Bengaluru</option>
                    <option value="Trichy">Trichy</option>
                    <option value="Salem">Salem</option>
                    <option value="Coimbatore">Coimbatore</option>
                    <option value="Madurai">Madurai</option>
                  </select>
                  <span className="form-error" aria-live="polite"></span>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="date" className="form-label">
                    Date
                    <span className="form-asterisk">*</span>
                  </label>
                  <input
                    type="date"
                    id="date"
                    name="date"
                    value={date}
                    onChange={e => setDate(e.target.value)}
                    aria-label="Travel date"
                    min={new Date().toISOString().split('T')[0]}
                  />
                  <span className="form-error" aria-live="polite"></span>
                </div>

                <div className="form-group">
                  <label htmlFor="pax" className="form-label">
                    Passengers
                    <span className="form-asterisk">*</span>
                  </label>
                  <select
                    id="pax"
                    name="pax"
                    value={pax}
                    onChange={e => setPax(e.target.value)}
                    aria-label="Number of passengers"
                  >
                    <option value="1">1 passenger</option>
                    <option value="2">2 passengers</option>
                    <option value="3">3 passengers</option>
                    <option value="4">4 passengers</option>
                    <option value="5">5 passengers</option>
                  </select>
                  <span className="form-error" aria-live="polite"></span>
                </div>
              </div>

              <button
                type="submit"
                className="button button-primary"
                aria-label={`Search buses from ${from} to ${to} on ${date} for ${pax} passengers`}
                disabled={searching}
              >
                {searching ? 'Searching...' : 'SEARCH BUSES'}
              </button>
            </form>

            {searching && (
              <p className="form-loading">Searching for buses...</p>
            )}

            <div className="popular-routes">
              <h3>Popular routes</h3>
              <div style="display: flex; gap: 12px; flex-wrap: wrap;">
                {[
                  { from: 'Salem', to: 'Chennai', tag: 'Popular route' },
                  { from: 'Coimbatore', to: 'Bengaluru', tag: 'Coming soon' },
                  { from: 'Madurai', to: 'Trichy', tag: 'Coming soon' },
                ].map((route, i) => (
                  <a
                    key={i}
                    href="#"
                    className="route-pill"
                    onClick={e => {
                      e.preventDefault();
                      setFrom(route.from);
                      setTo(route.to);
                    }}
                  >
                    {route.from} → {route.to}
                  </a>
                ))}
              </div>
            </div>
          </div>
        </section>

        {/* === Search Results (placeholder) === */}
        <section
          className="routes-section section-wrap"
          id="passenger-routes"
          style={{ display: searching ? 'block' : 'none' }}
        >
          <div className="routes-heading">
            <div><div className="eyebrow"><span className="eyebrow-line" /> MADE FOR THE ROAD AHEAD</div><h2>Start with somewhere.</h2></div>
            <p>Explore journeys that match your search criteria.</p>
          </div>

          {searching ? (
            <div className="route-grid">
              {[
                { from: 'Salem', to: 'Chennai', note: 'Journey found - 8 buses found', tag: 'Search result' },
                { from: 'Coimbatore', to: 'Bengaluru', note: '2 buses available', tag: 'Search result' },
              ].map((journey, index) => (
                <article className="route-card" key={journey.from}>
                  <div className="route-card-top"><span>{journey.tag}</span><span>0{index + 1}</span></div>
                  <div className="route-points"><span>{journey.from}</span><span className="route-arrow" aria-hidden="true">→</span><span>{journey.to}</span></div>
                  <p>{journey.note}</p>
                  <button className="button button-small button-dark" aria-label="View seats for Salem to Chennai">
                    View seats
                  </button>
                </article>
              ))}
            </div>
          ) : (
            <p className="demo-note">Illustrative routes only. Live schedules, fares and seat availability will appear when the booking services are connected.</p>
          )}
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
