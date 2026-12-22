import { describe, expect, it } from 'vitest';
import { render, screen } from '@testing-library/react';
import App from './App';

describe('BusVenture foundation screen', () => {
  it('renders the product heading and development status', () => {
    render(<App />);
    expect(screen.getByRole('heading', { name: /travel smarter with busventure/i })).toBeInTheDocument();
    expect(screen.getByRole('status')).toHaveTextContent(/development foundation is running/i);
  });
});
