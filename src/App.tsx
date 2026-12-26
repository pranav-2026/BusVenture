import { useEffect, useState } from 'react';

const audiences = [
  { number: '01', title: 'For passengers', description: 'Discover routes, compare services and keep your booking details together.', action: 'Passenger experience' },
  { number: '02', title: 'For operators', description: 'Manage fleets, schedules, seat layouts and day-to-day operations.', action: 'Operator workspace' },
  { number: '03', title: 'For administrators', description: 'Review platform activity with clear permissions and accountable actions.', action: 'Admin workspace' },
];

// Mock trip data - in production this would come from /api/v1/trips
const mockTrips = [
  {
    id: 'trip-1',
    operator: 'InterCity Express',
    bus: 'IC-2024',
    departure: '2025-01-15T08:00:00Z',
    arrival: '2025-01-15T14:30:00Z',
    duration: '6h 30m',
    fare: 1200,
    availableSeats: 24,
    totalSeats: 40,
  },
  {
    id: 'trip-2',
    operator: 'FastTrack',
    bus: 'FT-88',
    departure: '2025-01-15T09:15:00Z',
    arrival: '2025-01-15T16:45:00Z',
    duration: '7h 30m',
    fare: 950,
    availableSeats: 12,
    totalSeats: 30,
  },
  {
    id: 'trip-3',
    operator: 'Royal Travels',
    bus: 'RT-45',
    departure: '2025-01-15T11:00:00Z',
    arrival: '2025-01-15T17:30:00Z',
    duration: '6h 30m',
    fare: 1500,
    availableSeats: 35,
    totalSeats: 40,
  },
];

const selectOptions = [
  { value: 'Salem', label: 'Salem' },
  { value: 'Chennai', label: 'Chennai' },
  { value: 'Coimbatore', label: 'Coimbatore' },
  { value: 'Bengaluru', label: 'Bengaluru' },
  { value: 'Madurai', label: 'Madurai' },
  { value: 'Trichy', label: 'Trichy' },
];

export default function App() {
  const [dark, setDark] = useState(false);
  const [menuOpen, setMenuOpen] = useState(false);
  const [isSearching, setIsSearching] = useState(false);
  const [searchError, setSearchError] = useState<string | null>(null);
  const [searchPerformed, setSearchPerformed] = useState(false);
  const [results, setResults] = useState<Array<{
    id: string;
    operator: string;
    bus: string;
    departure: string;
    arrival: string;
    duration: string;
    fare: number;
    availableSeats: number;
  }>>([]>);

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
  }, [dark]);

  const searchTrips = () => {
    const form = document.getElementById('discovery-form') as HTMLFormElement;
    const from = (form.elements.namedItem('from') as HTMLSelectElement).value;
    const to = (form.elements.namedItem('to') as HTMLSelectElement).value;
    const date = (form.elements.namedItem('date') as HTMLInputElement).value;
    const passengers = (form.elements.namedItem('passengers') as HTMLSelectElement).value;

    if (!from || !to || !date || !passengers) {
      setSearchError('Please fill in all required fields');
      setSearchPerformed(true);
      return;
    }

    if (new Date(date) < new Date()) {
      setSearchError('Journey date must be a future date');
      setSearchPerformed(true);
      return;
    }

    setIsSearching(true);
    setSearchError(null);

    // Simulate API call with mock data
    setTimeout(() => {
      // Filter mock trips based on route
      const filtered = mockTrips.filter((trip) => {
        // In production, this would filter based on actual route matching
        return true;
      });

      setResults(filtered.length > 0 ? filtered : []);
      setIsSearching(false);
      setSearchPerformed(true);
    }, 1500);
  };

  const viewTripSeats = (tripId: string) => {
    // Navigate to seat selection - in production would go to /trips/{tripId}/seats
    window.location.href = `/trips/${tripId}/seats`;
  };

  const s = (count: number) => (count !== 1 ? 's' : '');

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

        <section className="passenger-discovery section-wrap" id="passengers">
          <div className="discovery-card">
            <div className="discovery-header">
              <h2>Find journeys</h2>
            </div>

            <form
              id="discovery-form"
              className="discovery-form"
              onSubmit={(e) => {
                e.preventDefault();
                searchTrips();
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
                    className="form-select"
                    required
                  >
                    <option value="" disabled>
                      Select origin
                    </option>
                    {selectOptions.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="form-group">
                  <label htmlFor="to" className="form-label">
                    To
                    <span className="form-asterisk">*</span>
                  </label>
                  <select
                    id="to"
                    name="to"
                    className="form-select"
                    required
                  >
                    <option value="" disabled>
                      Select destination
                    </option>
                    {selectOptions.map((opt) => (
                      <option key={opt.value} value={opt.value}>
                        {opt.label}
                      </option>
                    ))}
                  </select>
                </div>
              </div>

              <div className="form-row">
                <div className="form-group">
                  <label htmlFor="date" className="form-label">
                    Journey date
                    <span className="form-asterisk">*</span>
                  </label>
                  <input
                    type="date"
                    id="date"
                    name="date"
                    className="form-input"
                    required
                    min={new Date().toISOString().split('T')[0]}
                  />
                </div>

                <div className="form-group">
                  <label htmlFor="passengers" className="form-label">
                    Passengers
                    <span className="form-asterisk">*</span>
                  </label>
                  <select
                    id="passengers"
                    name="passengers"
                    className="form-select"
                    required
                  >
                    <option value="" disabled>
                      Select count
                    </option>
                    <option value="1">1 passenger</option>
                    <option value="2">2 passengers</option>
                    <option value="3">3 passengers</option>
                    <option value="4">4 passengers</option>
                  </select>
                </div>
              </div>

              <button type="submit" className="button button-primary discovery-submit">
                SEARCH BUSES
              </button>
            </form>

            {isSearching && (
              <div className="discovery-loading">
                <span className="loading-spinner" aria-hidden="true" />
                <span>Searching trips...</span>
              </div>
            )}

            {searchError && (
              <div className="discovery-error">
                <span className="error-icon" aria-hidden="true" />
                <span>{searchError}</span>
              </div>
            )}

            {results.length > 0 && (
              <div className="results-summary">
                <span className="results-count">
                  {results.length} trip{s(results.length !== 1 ? 's' : '')} found
                </span>
              </div>
            )}

            {results.length > 0 && (
              <ul className="trip-list">
                {results.map((trip) => (
                  <li key={trip.id} className="trip-item">
                    <div className="trip-info">
                      <div className="trip-header">
                        <span className="operator">{trip.operator}</span>
                        <span className="bus">{trip.bus}</span>
                      </div>
                      <div className="trip-times">
                        <span className="departure">
                          {new Date(trip.departure).toLocaleTimeString([], {
                            hour: '2-minute',
                            hour12: false,
                          })}
                        </span>
                        <span className="separator">────</span>
                        <span className="arrival">
                          {new Date(trip.arrival).toLocaleTimeString([], {
                            hour: '2-minute',
                            hour12: false,
                          })}
                        </span>
                      </div>
                      <div className="trip-details">
                        <span className="duration">{trip.duration}</span>
                        <span className="fare">Fare from ₹{trip.fare}</span>
                        <span className="availability">
                          {trip.availableSeats} seat{s(trip.availableSeats !== 1 ? 's' : '')} available
                        </span>
                      </div>
                    </div>
                    <div className="trip-actions">
                      <button
                        className="button button-small button-outline"
                        aria-label="View seats for trip"
                        onClick={() => viewTripSeats(trip.id)}
                      >
                        VIEW SEATS
                      </button>
                    </div>
                  </li>
                ))}
              </ul>
            )}

            {results.length === 0 && !isSearching && searchPerformed && (
              <div className="no-results">
                <span>No trips found for the selected route and date.</span>
              </div>
            )}
          </div>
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
