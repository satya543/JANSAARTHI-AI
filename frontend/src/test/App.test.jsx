import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { LanguageProvider } from '../context/LanguageContext';
import { AppRoutes } from '../App';
import FileUploader from '../components/FileUploader';

function renderWithProviders(initialEntries = ['/']) {
  return render(
    <LanguageProvider>
      <AuthProvider>
        <MemoryRouter initialEntries={initialEntries}>
          <AppRoutes />
        </MemoryRouter>
      </AuthProvider>
    </LanguageProvider>
  );
}

describe('JANSAARTHI-AI Frontend Suite', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('renders Landing Page and switches languages (EN -> HI -> TE)', () => {
    renderWithProviders(['/']);
    expect(
      screen.getByText(/Every Government Scheme & Document, Simplified/i)
    ).toBeInTheDocument();

    const langSelect = screen.getByLabelText('Select Language');
    fireEvent.change(langSelect, { target: { value: 'hi' } });
    expect(screen.getByText(/हर सरकारी योजना और दस्तावेज़/i)).toBeInTheDocument();

    fireEvent.change(langSelect, { target: { value: 'te' } });
    expect(screen.getByText(/ప్రతి ప్రభుత్వ పథకం మరియు పత్రం/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected /dashboard to /login', () => {
    renderWithProviders(['/dashboard']);
    expect(screen.getByText(/Citizen Sign In/i)).toBeInTheDocument();
  });

  it('validates login form and signs in citizen to dashboard', async () => {
    renderWithProviders(['/login']);
    const emailInput = screen.getByPlaceholderText('citizen@example.in');
    fireEvent.change(emailInput, { target: { value: 'invalid-email' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    });

    fireEvent.change(emailInput, { target: { value: 'ramesh.citizen@example.in' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByText(/Citizen Service Hub/i)).toBeInTheDocument();
    });
  });

  it('filters schemes on Scheme Discovery page', async () => {
    renderWithProviders(['/schemes']);
    await waitFor(() => {
      expect(screen.getByText(/Pradhan Mantri Kisan Samman Nidhi/i)).toBeInTheDocument();
    });

    const searchInput = screen.getByPlaceholderText(/Search schemes/i);
    fireEvent.change(searchInput, { target: { value: 'Ayushman' } });

    await waitFor(() => {
      expect(screen.getByText(/Ayushman Bharat/i)).toBeInTheDocument();
      expect(screen.queryByText(/Pradhan Mantri Kisan Samman Nidhi/i)).not.toBeInTheDocument();
    });
  });

  it('evaluates eligibility in Eligibility Wizard', async () => {
    renderWithProviders(['/eligibility']);
    fireEvent.click(screen.getByRole('button', { name: /Evaluate Eligible Schemes/i }));

    await waitFor(() => {
      expect(screen.getByText(/Assessment Results/i)).toBeInTheDocument();
    });
  });

  it('accepts valid PDF file in FileUploader', () => {
    const onFileSelect = vi.fn();
    render(<FileUploader selectedFile={null} onFileSelect={onFileSelect} />);
    const input = screen.getByLabelText('Upload official document');
    const file = new File(['dummy pdf'], 'aadhaar.pdf', { type: 'application/pdf' });
    fireEvent.change(input, { target: { files: [file] } });
    expect(onFileSelect).toHaveBeenCalledWith(file);
  });
});
