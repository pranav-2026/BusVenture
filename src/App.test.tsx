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

  it('renders journey cards with tag and subtitle', () => {
    render(<App />);
    expect(screen.getByText(/Popular route/i)).toBeInTheDocument();
    expect(screen.getByText(/Daily service, 22:30 - 05:30/i)).toBeInTheDocument();
    expect(screen.getByText(/Coming soon/i)).toBeInTheDocument();
    expect(screen.getByText(/Weekly service, check schedule/i)).toBeInTheDocument();
    expect(screen.getByText(/Bi-weekly service, 3 seats left/i)).toBeInTheDocument();
  });

  it('renders audience cards with title, description and action', () => {
    render(<App />);
    expect(screen.getByRole('heading', { name: /for passengers/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /for operators/i })).toBeInTheDocument();
    expect(screen.getByRole('heading', { name: /for administrators/i })).toBeInTheDocument();
    expect(screen.getByText(/Passenger experience/i)).toBeInTheDocument();
    expect(screen.getByText(/Operator workspace/i)).toBeInTheDocument();
    expect(screen.getByText(/Admin workspace/i)).toBeInTheDocument();
  });
});
