import { useEffect, useState } from 'react';

const audiences = [
  { number: '01', title: 'For passengers', description: 'Discover routes, compare services and keep your booking details together.', action: 'Passenger experience' },
  { number: '02', title: 'For operators', description: 'Manage fleets, schedules, seat layouts and day-to-day operations.', action: 'Operator workspace' },
  { number: '03', title: 'For administrators', description: 'Review platform activity with clear permissions and accountable actions.', action: 'Admin workspace' },
];

// Design tokens from styles.css extended for Phase 2
const DESIGN_TOKENS = {
  colors: {
    accent: '#d84a35',
    accentDark: '#b83b2a',
    accentHover: '#f07861',
    ink: '#183246',
    inkLight: '#dfe9e9',
    surface: '#ffffff',
    surfaceSoft: '#eff2ef',
    surfaceDark: '#172630',
    surfaceDarkSoft: '#20333e',
    text: '#192b3a',
    textLight: '#edf3f3',
    muted: '#687783',
    mutedLight: '#a2b1b9',
    line: '#dfe5e1',
    lineDark: '#30434c',
    success: '#4d9a79',
    warning: '#d64e38',
    error: '#e56750',
    background: '#f7f8f6',
    backgroundDark: '#101a22',
  },
  spacing: {
    xs: '8px',
    sm: '12px',
    md: '16px',
    lg: '24px',
    xl: '32px',
  },
  typography: {
    fontFamily: "'Segoe UI', ui-sans-serif, system-ui, -apple-system, BlinkMacSystemFont, 'Segoe UI', sans-serif",
    fontSize: {
      xs: '.68rem',
      sm: '.84rem',
      md: '1rem',
      lg: '1.16rem',
      xl: '1.2rem',
      '2xl': '1.5rem',
      '3xl': '2.2rem',
      '4xl': '3.4rem',
    },
    fontWeight: {
      regular: 400,
      medium: 500,
      semibold: 600,
      bold: 700,
    },
    lineHeight: {
      none: 1,
      tight: 1.25,
      normal: 1.5,
      relaxed: 1.8,
    },
  },
  borders: {
    radius: {
      sm: '4px',
      md: '7px',
      lg: '10px',
      full: '50%',
    },
    width: {
      default: '1px',
    },
    color: {
      default: '#dfe5e1',
      focus: '#d84a35',
    },
  },
  shadows: {
    sm: '0 1px 2px 0 rgba(0, 0, 0, 0.05)',
    md: '0 4px 6px -1px rgba(0, 0, 0, 0.1), 0 2px 4px -1px rgba(0, 0, 0, 0.06)',
    lg: '0 24px 70px rgba(25, 43, 58, 0.09)',
    mdDark: '0 24px 70px rgba(0, 0, 0, 0.24)',
  },
};

// Search form state types
interface SearchFormValues {
  from: string;
  to: string;
  date: string;
  pax: number;
}

interface SearchError {
  from?: string;
  to?: string;
  date?: string;
  pax?: string;
}

interface JourneyResult {
  operator: string;
  departure: string;
  arrival: string;
  duration: string;
  fare: number;
  availableSeats: number;
  totalSeats: number;
}

// Search hook
function useSearchForm() {
  const [values, setValues] = useState<SearchFormValues>({
    from: '',
    to: '',
    date: '',
    pax: 1,
  });
  const [errors, setErrors] = useState<SearchError>({});
  const [status, setStatus] = useState<'idle' | 'loading' | 'results' | 'error'>('idle');
  const [results, setResults] = useState<JourneyResult[]>([]);

  const handleChange = (
    e: React.ChangeEvent<HTMLInputElement | HTMLSelectElement>
  ) => {
    const { name, value, type } = e.target;
    let val = value;
    if (type === 'number') {
      val = Number(value);
      if (isNaN(val)) val = 1;
    }
    setValues((prev) => ({ ...prev, [name]: val }));
  };

  const validate = (): { valid: boolean; error: string } => {
    const newErrors: SearchError = {};
    if (!values.from?.trim()) newErrors.from = 'Origin is required';
    if (!values.to?.trim()) newErrors.to = 'Destination is required';
    if (values.date) {
      const selectedDate = new Date(values.date);
      const today = new Date();
      today.setHours(0, 0, 0, 0);
      if (selectedDate < today) newErrors.date = 'Date must be a future date';
    }
    if (values.pax < 1) newErrors.pax = 'Minimum 1 passenger';
    if (values.pax > 4) newErrors.pax = 'Maximum 4 passengers';
    setErrors(newErrors);
    if (Object.keys(newErrors).length > 0) return { valid: false, error: 'Please fix the errors above' };
    return { valid: true, error: '' };
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const { valid, error } = validate();
    if (!valid) {
      setStatus('error');
      return;
    }
    setStatus('loading');
    // TODO: Replace with real API call when backend is connected
    await new Promise((resolve) => setTimeout(resolve, 1200));
    // Mock results based on search criteria
    const mockResults: JourneyResult[] = [
      {
        operator: 'TravelEase Express',
        departure: '08:30',
        arrival: '14:45',
        duration: '6h 15m',
        fare: 1200,
        availableSeats: 12,
        totalSeats: 40,
      },
      {
        operator: 'CityRide Transit',
        departure: '14:15',
        arrival: '20:30',
        duration: '6h 15m',
        fare: 1100,
        availableSeats: 5,
        totalSeats: 30,
      },
    ];
    setResults(mockResults);
    setStatus('results');
  };

  return { values, errors, status, results, handleChange, handleSubmit };
}

// LoadingSkeleton component
function LoadingSkeleton({
  className,
  size = 'medium',
}: { className?: string; size?: 'small' | 'medium' | 'large' }) {
  const sizes = {
    small: 'h-8 w-32 rounded-md bg-line animate-pulse',
    medium: 'h-16 w-64 rounded-md bg-line animate-pulse',
    large: 'h-24 w-80 rounded-md bg-line animate-pulse',
  };

  return (
    <div
      className={sizes[size]}
      aria-hidden="true"
      role="status"
      aria-live="polite"
    />
  );
}

// EmptyState component
function EmptyState({
  title,
  description,
  ctaLabel,
  ctaOnClick,
}: {
  title: string;
  description: string;
  ctaLabel?: string;
  ctaOnClick?: () => void;
}) {
  return (
    <div className="text-center py-8 text-muted" role="alert">
      <h3 className="mb-2">{title}</h3>
      <p>{description}</p>
      {ctaOnClick && (
        <button
          className="button button-primary mt-4"
          onClick={ctaOnClick}
        >
          {ctaLabel}
        </button>
      )}
    </div>
  );
}

// ResultsTable component
function ResultsTable({ journeys }: { journeys: JourneyResult[] }) {
  if (journeys.length === 0) {
    return <EmptyState
      title="No journeys found"
      description="Try different routes or dates."
      ctaLabel="Try different search"
    />;
  }

  return (
    <table className="w-full rounded-md overflow-hidden" aria-label="Search results">
      <thead>
        <tr>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Operator
          </th>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Departure
          </th>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Arrival
          </th>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Duration
          </th>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Fare
          </th>
          <th className="text-left p-4 border-b font-medium text-sm text-muted">
            Available Seats
          </th>
        </tr>
      </thead>
      <tbody>
        {journeys.map((journey, i) => (
          <tr
            key={i}
            className="hover:bg-line/10 transition-colors"
          >
            <td className="p-4">
              <div className="font-medium">{journey.operator}</div>
              <div className="text-xs text-muted">{journey.departure}</div>
            </td>
            <td className="p-4">
              <div className="font-small">{journey.departure}</div>
            </td>
            <td className="p-4">
              <div className="font-small">{journey.arrival}</div>
            </td>
            <td className="p-4">
              <div className="font-small">{journey.duration}</div>
            </td>
            <td className="p-4">
              <div className="font-medium">₹{journey.fare}</div>
              <div className="text-xs text-muted">from</div>
            </td>
            <td className="p-4">
              <div className="flex items-baseline gap-1">
                <span className="text-sm font-medium">
                  {journey.availableSeats} of {journey.totalSeats} available
                </span>
              </div>
            </td>
          </tr>
        ))}
      </tbody>
    </table>
  );
}

// Main App component
export default function App() {
  // Theme initialization: system preference or persisted preference
  const [dark, setDark] = useState(() => {
    const saved = localStorage.getItem('busventure-theme');
    if (saved) return saved === 'dark';
    return window.matchMedia('(prefers-color-scheme: dark)').matches;
  });
  const [menuOpen, setMenuOpen] = useState(false);
  const { values, errors, status, results, handleChange, handleSubmit } =
    useSearchForm();

  useEffect(() => {
    document.documentElement.dataset.theme = dark ? 'dark' : 'light';
    localStorage.setItem('busventure-theme', dark ? 'dark' : 'light');
  }, [dark]);

  return (
    <div className="app-shell">
      <a className="skip-link" href="#main-content">
        Skip to content
      </a>

      <header className="site-header">
        <a
          className="brand"
          href="#home"
          aria-label="BusVenture home"
        >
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
          <span />
          <span />
        </button>

        <nav
          id="primary-navigation"
          className={menuOpen ? 'primary-nav is-open' : 'primary-nav'}
          aria-label="Main navigation"
        >
          <a href="#passengers" onClick={() => setMenuOpen(false)}>
            Passengers
          </a>
          <a href="#operators" onClick={() => setMenuOpen(false)}>
            Operators
          </a>
          <a href="#platform" onClick={() => setMenuOpen(false)}>
            Our platform
          </a>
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
          >
            Get started <span aria-hidden="true">→</span>
          </a>
        </div>
      </header>

      <main id="main-content">
        {/* Search Section */}
        <section
          className="search-section section-wrap"
          aria-label="Bus search"
        >
          <div className="max-w-2xl mx-auto">
            <form
              onSubmit={handleSubmit}
              className="space-y-4"
              noValidate
            >
              <div>
                <label
                  className="block text-sm font-medium mb-1"
                  htmlFor="from"
                >
                  FROM
                </label>
                <select
                  id="from"
                  name="from"
                  value={values.from}
                  onChange={handleChange}
                  className="w-full rounded-md border px-3 py-2 focus:ring-2 focus:ring-accent focus:outline-none transition-colors"
                  aria-describedby="from-error"
                >
                  <option value="">Select origin</option>
                  <option value="Salem">Salem</option>
                  <option value="Coimbatore">Coimbatore</option>
                  <option value="Madurai">Madurai</option>
                  <option value="Trichy">Trichy</option>
                  <option value="Bengaluru">Bengaluru</option>
                  <option value="Chennai">Chennai</option>
                </select>
                {errors.from && (
                  <p
                    id="from-error"
                    className="mt-1 text-error text-xs"
                  >
                    {errors.from}
                  </p>
                )}
              </div>

              <div>
                <label
                  className="block text-sm font-medium mb-1"
                  htmlFor="to"
                >
                  TO
                </label>
                <select
                  id="to"
                  name="to"
                  value={values.to}
                  onChange={handleChange}
                  className="w-full rounded-md border px-3 py-2 focus:ring-2 focus:ring-accent focus:outline-none transition-colors"
                  aria-describedby="to-error"
                >
                  <option value="">Select destination</option>
                  <option value="Salem">Salem</option>
                  <option value="Coimbatore">Coimbatore</option>
                  <option value="Madurai">Madurai</option>
                  <option value="Trichy">Trichy</option>
                  <option value="Bengaluru">Bengaluru</option>
                  <option value="Chennai">Chennai</option>
                </select>
                {errors.to && (
                  <p
                    id="to-error"
                    className="mt-1 text-error text-xs"
                  >
                    {errors.to}
                  </p>
                )}
              </div>

              <div>
                <label
                  className="block text-sm font-medium mb-1"
                  htmlFor="date"
                >
                  DATE
                </label>
                <input
                  type="date"
                  id="date"
                  name="date"
                  value={values.date}
                  onChange={handleChange}
                  className="w-full rounded-md border px-3 py-2 focus:ring-2 focus:ring-accent focus:outline-none transition-colors"
                  aria-describedby="date-error"
                />
                {errors.date && (
                  <p
                    id="date-error"
                    className="mt-1 text-error text-xs"
                  >
                    {errors.date}
                  </p>
                )}
              </div>

              <div>
                <label
                  className="block text-sm font-medium mb-1"
                  htmlFor="passengers"
                >
                  PASSENGERS
                </label>
                <select
                  id="passengers"
                  name="passengers"
                  value={String(values.pax)}
                  onChange={handleChange}
                  className="w-full rounded-md border px-3 py-2 focus:ring-2 focus:ring-accent focus:outline-none transition-colors"
                  aria-describedby="passengers-error"
                >
                  <option value="1">1 passenger</option>
                  <option value="2">2 passengers</option>
                  <option value="3">3 passengers</option>
                  <option value="4">4 passengers</option>
                </select>
                {errors.pax && (
                  <p
                    id="passengers-error"
                    className="mt-1 text-error text-xs"
                  >
                    {errors.pax}
                  </p>
                )}
              </div>

              <button
                type="submit"
                className="button button-primary w-full"
                disabled={status === 'loading'}
              >
                {status === 'loading' ? 'Searching...' : 'Search Buses'}
              </button>
            </form>
          </div>
        </section>

        {/* Results Section */}
        {status === 'results' ? (
          <section
            className="results-section section-wrap"
            aria-label="Search results"
          >
            <div className="max-w-3xl mx-auto">
              {results.length > 0 ? (
                <div className="mb-6">
                  <h2 className="section-heading-title mb-4">
                    Found {results.length} journeys
                  </h2>
                  <ResultsTable journeys={results} />
                </div>
              ) : (
                <EmptyState
                  title="No journeys found"
                  description="Try different routes or dates."
                  ctaOnClick={() => setStatus('idle')}
                />
              )}
            </div>
          </section>
        ) : status === 'error' ? (
          <section
            className="results-section section-wrap"
            aria-label="Search error"
          >
            <div className="max-w-2xl mx-auto">
              <div className="bg-error/10 rounded-md p-6 text-error">
                <h3 className="mb-2">Search failed</h3>
                <p>{errors.generic || 'Please try again later.'}</p>
                <button
                  className="button button-primary mt-4"
                  onClick={() => setStatus('idle')}
                >
                  Try Again
                </button>
              </div>
            </div>
          </section>
        ) : (
          {/* No results state while idle */}
          <section
            className="results-section section-wrap"
            aria-label="No results"
          >
            <div className="max-w-2xl mx-auto">
              <EmptyState
                title="Enter search criteria"
                description="Select origin, destination and date to find journeys"
                ctaLabel="Search Buses"
                ctaOnClick={() => setStatus('idle')}
              />
            </div>
          </section>
        )}

        {/* Loading skeleton during search */}
        {status === 'loading' && (
          <div
            className="skeleton-section py-12"
            aria-live="polite"
            aria-busy="true"
          >
            <LoadingSkeleton size="medium" />
            <LoadingSkeleton size="medium" />
            <LoadingSkeleton size="medium" />
          </div>
        )}

        <section
          className="closing-banner section-wrap"
        >
          <div>
            <span className="eyebrow-line" /> THE ROAD AHEAD
            <h2>A better travel experience<br />is taking shape.</h2>
            <a
              className="button button-light"
              href="#home"
            >
              Back to top <span aria-hidden="true">↑</span>
            </a>
          </div>
        </section>
      </main>

      <footer className="site-footer">
        <a
          className="brand footer-brand"
          href="#home"
        >
          <span className="brand-mark" aria-hidden="true">B</span>
          <span>busventure<span className="brand-period">.</span></span>
        </a>
        <span>Thoughtfully building better journeys.</span>
        <span>© {new Date().getFullYear()} BusVenture</span>
      </footer>
    </div>
  );
}
