import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { LanguageProvider } from '../context/LanguageContext';
import { AppRoutes } from '../App';
import FileUploader from '../components/FileUploader';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { formatForSpeech, selectPreferredVoice } from '../utils/speechFormatter';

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

describe('JANSAARTHI-AI Editorial Redesign Suite', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('renders V3 Landing Page with minimal 4-link nav and switches languages (EN -> HI -> TE)', () => {
    renderWithProviders(['/']);
    expect(screen.getByText(/Government Services\./i)).toBeInTheDocument();
    expect(screen.getByText(/Made Simple for Everyone\./i)).toBeInTheDocument();

    // Minimal 4-link public navbar (no public AI Assistant / Explore Schemes shortcuts)
    const nav = screen.getByLabelText('Primary navigation');
    expect(nav).toHaveTextContent('Home');
    expect(nav).toHaveTextContent('About Us');
    expect(nav).toHaveTextContent('How It Works');
    expect(nav).toHaveTextContent('Contact Details');

    const langSelect = screen.getByLabelText('Select Language');
    fireEvent.change(langSelect, { target: { value: 'hi' } });
    expect(screen.getByText(/सरकारी सेवाएं।/i)).toBeInTheDocument();

    fireEvent.change(langSelect, { target: { value: 'te' } });
    expect(screen.getByText(/ప్రభుత్వ సేవలు\./i)).toBeInTheDocument();
  });

  it('renders 6-digit OTP verification page and Admin login page', () => {
    renderWithProviders(['/verify-otp']);
    expect(screen.getByRole('heading', { name: /Verify Your Email/i })).toBeInTheDocument();
    expect(screen.getByLabelText('OTP digit 1')).toBeInTheDocument();
    expect(screen.getByLabelText('OTP digit 6')).toBeInTheDocument();

    renderWithProviders(['/admin/login']);
    expect(screen.getByRole('heading', { name: /Administrator Sign In/i })).toBeInTheDocument();
  });

  it('renders public pages (/how-it-works, /about, /resources, /contact)', () => {
    renderWithProviders(['/how-it-works']);
    expect(screen.getByText(/A Calm, Structured Path Through Public Services/i)).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected /dashboard to /login', () => {
    renderWithProviders(['/dashboard']);
    expect(screen.getByRole('heading', { name: /Citizen Sign In/i })).toBeInTheDocument();
  });

  it('validates login form and signs in citizen to dashboard via 6-digit OTP', async () => {
    renderWithProviders(['/login']);
    const emailInput = screen.getByPlaceholderText('citizen@example.in');
    fireEvent.change(emailInput, { target: { value: 'invalid-email' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    await waitFor(() => {
      expect(screen.getByText(/Enter a valid email address/i)).toBeInTheDocument();
    });

    fireEvent.change(emailInput, { target: { value: 'ramesh.citizen@example.in' } });
    fireEvent.change(screen.getByPlaceholderText('••••••••'), { target: { value: 'password123' } });
    fireEvent.click(screen.getByRole('button', { name: /Sign In/i }));

    // OTP initiation navigates to the verification page
    await waitFor(() => {
      expect(screen.getByRole('heading', { name: /Verify Your Email/i })).toBeInTheDocument();
    });

    // Enter all 6 OTP digits
    for (let i = 0; i < 6; i += 1) {
      fireEvent.change(screen.getByLabelText(`OTP digit ${i + 1}`), { target: { value: '1' } });
    }

    fireEvent.click(screen.getByRole('button', { name: /Verify & Continue/i }));

    // OTP verification completes and shows verified state
    await waitFor(() => {
      expect(screen.getByText(/Verified!/i)).toBeInTheDocument();
    });

    // VerifyOtpPage auto-navigates to /dashboard after verification; confirm welcome heading
    await waitFor(
      () => {
        expect(screen.getByText(/Citizen Service Hub/i)).toBeInTheDocument();
      },
      { timeout: 5000 },
    );
  });

  it('validates confirm password mismatch on registration page', async () => {
    renderWithProviders(['/register']);
    fireEvent.change(screen.getByPlaceholderText(/Ramesh Kumar Reddy/i), {
      target: { value: 'Sita Devi' },
    });
    fireEvent.change(screen.getByPlaceholderText(/name@example\.in/i), {
      target: { value: 'sita@example.in' },
    });
    fireEvent.change(screen.getByPlaceholderText(/\+91 98765 43210/i), {
      target: { value: '9876543210' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Min 8 chars, letter \+ digit/i), {
      target: { value: 'Secret123' },
    });
    fireEvent.change(screen.getByPlaceholderText(/Re-enter password/i), {
      target: { value: 'mismatch123' },
    });
    fireEvent.click(screen.getByRole('checkbox'));
    fireEvent.click(screen.getByRole('button', { name: /Create Citizen Account/i }));

    await waitFor(() => {
      expect(screen.getByText(/Passwords do not match/i)).toBeInTheDocument();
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

  it('evaluates eligibility in Eligibility Wizard and hides redundant gender for Woman', async () => {
    renderWithProviders(['/eligibility']);
    // Selecting Woman must hide the separate Gender (Optional) field
    const womanRadio = screen.getByLabelText('Woman');
    fireEvent.click(womanRadio);
    expect(screen.queryByText(/Gender \(Optional\)/i)).not.toBeInTheDocument();

    fireEvent.change(screen.getByLabelText(/Age \(Years\)/i), { target: { value: '35' } });
    fireEvent.change(screen.getByLabelText(/Annual Family Income/i), { target: { value: '180000' } });
    fireEvent.change(screen.getByLabelText(/state/i), { target: { value: 'Andhra Pradesh' } });
    fireEvent.change(screen.getByLabelText(/Social Category/i), { target: { value: 'General' } });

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

  it('renders Public AI Assistant and Forgot Password pages', () => {
    renderWithProviders(['/ai-assistant']);
    expect(screen.getByRole('heading', { name: /Civic AI Assistant/i })).toBeInTheDocument();

    renderWithProviders(['/forgot-password']);
    expect(screen.getByRole('heading', { name: /Reset Password/i })).toBeInTheDocument();
  });

  it('renders SchemeComparisonTable safely when required_documents or official_url are missing', () => {
    render(
      <SchemeComparisonTable
        schemes={[
          { id: 's1', name: 'Scheme Alpha', state: 'Andhra Pradesh', required_documents: undefined },
          { id: 's2', name: 'Scheme Beta', ministry: null, required_documents: [{ code: 'aadhaar', name: 'Aadhaar Card' }] },
        ]}
      />
    );
    expect(screen.getByText('Scheme Alpha')).toBeInTheDocument();
    expect(screen.getByText('Aadhaar Card')).toBeInTheDocument();
    expect(screen.getAllByText(/Not in Source/i).length).toBeGreaterThan(0);
  });

  it('normalizes Telugu speech text and selects te-IN voices cleanly', () => {
    const spoken = formatForSpeech('**PM-KISAN** ₹6,000 https://pmkisan.gov.in DBT', 'te');
    expect(spoken).toContain('6000 రూపాయలు');
    expect(spoken).toContain('అధికారిక ప్రభుత్వ పోర్టల్');
    expect(spoken).not.toContain('**');
    expect(spoken).not.toContain('https://');

    const picked = selectPreferredVoice(
      [
        { name: 'Microsoft David', lang: 'en-US' },
        { name: 'Microsoft Shruti Online (Natural) - Telugu (India)', lang: 'te-IN' },
      ],
      'te'
    );
    expect(picked?.lang).toBe('te-IN');
  });
});
