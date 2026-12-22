export default function App() {
  return (
    <main className="shell">
      <header className="topbar">
        <a className="brand" href="/" aria-label="BusVenture home">BusVenture</a>
        <span className="environment">Platform foundation</span>
      </header>
      <section className="hero" aria-labelledby="welcome-title">
        <p className="eyebrow">YOUR JOURNEY STARTS HERE</p>
        <h1 id="welcome-title">Travel smarter with BusVenture.</h1>
        <p className="intro">
          A better way to discover bus journeys, manage trips and connect passengers with operators.
        </p>
        <div className="status" role="status">
          <span className="status-dot" aria-hidden="true" />
          Development foundation is running
        </div>
      </section>
      <footer>BusVenture · Built for dependable journeys</footer>
    </main>
  );
}
