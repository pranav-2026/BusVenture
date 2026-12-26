import { afterEach, describe, expect, it } from 'vitest';
import { cleanup, fireEvent, render, screen } from '@testing-library/react';

afterEach(cleanup);
import App from './App';

describe('BusVenture platform shell', () => {
  it('renders the primary navigation and the three platform audiences', () => {
    render(<App />);
    expect(screen.getByRole('navigation', { name: /main navigation/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /for passengers/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /for operators/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /for administrators/i })).toBeInTheDocument();
  });

  it('switches between light and dark themes accessibly', () => {
    render(<App />);
    const toggle = screen.getByRole('button', { name: /switch to dark mode/i });
    fireEvent.click(toggle);
    expect(screen.getByRole('button', { name: /switch to light mode/i })).toBeInTheDocument();
  });

  it('provides a mobile navigation toggle', () => {
    render(<App />);
    const toggle = screen.getByRole('button', { name: /open navigation menu/i });
    fireEvent.click(toggle);
    expect(screen.getByRole('button', { name: /close navigation menu/i })).toHaveAttribute('aria-expanded', 'true');
  });

  it('clearly marks sample routes as illustrative rather than live availability', () => {
    render(<App />);
    expect(screen.getByText(/illustrative routes only/i)).toBeInTheDocument();
  });

  it('accessible audience cards with proper labels', () => {
    render(<App />);
    const passengerCard = screen.getByRole('button', {
      name: /for passengers/i,
    });
    expect(passengerCard).toHaveAttribute('aria-label', /discover routes compare services keep your booking details together/i);
  });

  it('route cards have proper aria labels', () => {
    render(<App />);
    const routeCard = screen.getByRole('button', {
      name: /from salem to chennai popular route/i,
    });
    expect(routeCard).toBeInTheDocument();
  });
});
