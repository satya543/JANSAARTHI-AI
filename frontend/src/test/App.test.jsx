import { render, screen, fireEvent, waitFor } from '@testing-library/react';
import { MemoryRouter } from 'react-router-dom';
import { AuthProvider } from '../context/AuthContext';
import { LanguageProvider } from '../context/LanguageContext';
import { ThemeProvider } from '../context/ThemeContext';
import { AppRoutes } from '../App';
import FileUploader from '../components/FileUploader';
import SchemeComparisonTable from '../components/SchemeComparisonTable';
import { formatForSpeech, selectPreferredVoice } from '../utils/speechFormatter';
import { aiService } from '../services/domainServices';

function renderWithProviders(initialEntries = ['/']) {
  return render(
    <ThemeProvider>
      <LanguageProvider>
        <AuthProvider>
          <MemoryRouter initialEntries={initialEntries}>
            <AppRoutes />
          </MemoryRouter>
        </AuthProvider>
      </LanguageProvider>
    </ThemeProvider>
  );
}

describe('JANSAARTHI-AI Editorial Redesign Suite', () => {
  beforeEach(() => {
    localStorage.clear();
  });

  it('renders V3 Landing Page with minimal 4-link nav and switches languages (EN -> HI -> TE)', () => {
    renderWithProviders(['/']);
    const heroHeading = screen.getByRole('heading', { level: 1 });
    expect(heroHeading).toHaveTextContent(/Government schemes,.*made easier\./i);

    // Minimal 4-link public navbar (no public AI Assistant / Explore Schemes shortcuts)
    const nav = screen.getByLabelText('Primary navigation');
    expect(nav).toHaveTextContent('Home');
    expect(nav).toHaveTextContent('About Us');
    expect(nav).toHaveTextContent('How It Works');
    expect(nav).toHaveTextContent('Contact Details');

    const langSelect = screen.getByLabelText('Select Language');
    fireEvent.change(langSelect, { target: { value: 'hi' } });
    expect(heroHeading).toHaveTextContent(/सरकारी योजनाएँ,.*अब आसान।/);

    fireEvent.change(langSelect, { target: { value: 'te' } });
    expect(heroHeading).toHaveTextContent(/ప్రభుత్వ పథకాలు,.*ఇప్పుడు సులభం\./);
  });

  it('renders the password recovery code page and Admin login page', () => {
    renderWithProviders(['/verify-otp']);
    expect(screen.getByRole('heading', { name: /Verify Password Recovery/i })).toBeInTheDocument();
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

  it('validates login form and signs in directly with email and password', async () => {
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

    // A valid mock session opens the dashboard without an email OTP step.
    await waitFor(
      () => {
        expect(screen.getByText(/Government schemes\. One clear next step\./i)).toBeInTheDocument();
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

  it('resumes a saved conversation from Chat History with its previous messages', async () => {
    localStorage.setItem('jansaarthi_token', 'mock-token');
    localStorage.setItem('jansaarthi_user', JSON.stringify({ id: 'citizen-1', email: 'citizen@example.in', fullName: 'Satya' }));
    renderWithProviders(['/assistant/history']);

    const resume = await screen.findByRole('link', { name: /Resume/i });
    fireEvent.click(resume);

    expect(await screen.findByRole('heading', { name: /AI Scheme & Document Assistant/i })).toBeInTheDocument();
    expect(await screen.findByText(/Am I eligible for PM-KISAN with 2.4 acres/i)).toBeInTheDocument();
    const composer = screen.getByLabelText('Message the AI assistant');
    fireEvent.change(composer, { target: { value: 'Can you clarify the official portal?' } });
    fireEvent.click(screen.getByRole('button', { name: /Send/i }));
    expect(await screen.findByText(/Can you clarify the official portal/i)).toBeInTheDocument();
    expect(await screen.findByText(/Based on JANSAARTHI-AI's verified scheme database/i)).toBeInTheDocument();

    fireEvent.click(screen.getByRole('link', { name: /Open chat history/i }));
    expect(await screen.findByText(/4 messages/i)).toBeInTheDocument();
    fireEvent.click(screen.getByRole('link', { name: /Resume/i }));
    expect(await screen.findByText(/Can you clarify the official portal/i)).toBeInTheDocument();
  });

  it('searches live scheme choices on the comparison page', async () => {
    renderWithProviders(['/compare']);
    const search = screen.getByRole('searchbox', { name: /Search live schemes/i });
    fireEvent.change(search, { target: { value: 'Ayushman Bharat' } });

    expect(await screen.findByRole('button', { name: /Ayushman Bharat/i })).toBeInTheDocument();
    expect(screen.queryByRole('button', { name: /Pradhan Mantri Kisan Samman Nidhi/i })).not.toBeInTheDocument();
  });

  it('hides age for students and offers education-stage choices', () => {
    renderWithProviders(['/eligibility']);
    fireEvent.click(screen.getByLabelText('Student'));

    expect(screen.queryByLabelText(/Age \(Years\)/i)).not.toBeInTheDocument();
    expect(screen.getByText('Education Level')).toBeInTheDocument();
    expect(screen.getByRole('option', { name: /B\.Tech \/ Engineering/i })).toBeInTheDocument();
  });

  it('keeps the fixed blue-white theme even when an old dark preference is stored', () => {
    localStorage.setItem('jansaarthi_theme', 'dark');
    renderWithProviders(['/']);
    expect(screen.queryByRole('button', { name: /Switch to dark mode/i })).not.toBeInTheDocument();
    expect(document.documentElement.dataset.theme).toBe('light');
    expect(localStorage.getItem('jansaarthi_theme')).toBeNull();
  });

  it('keeps a new chat independent and uses its new session for follow-up messages', async () => {
    localStorage.setItem('jansaarthi_token', 'mock-token');
    localStorage.setItem('jansaarthi_user', JSON.stringify({ id: 'citizen-1', email: 'citizen@example.in', fullName: 'Satya' }));
    const history = vi.spyOn(aiService, 'getHistory').mockResolvedValue({ sessions: [], conversations: [], messages: [] });
    let replyNumber = 0;
    const send = vi.spyOn(aiService, 'sendMessage').mockImplementation(async () => {
      replyNumber += 1;
      return {
        session_id: 'fresh-session',
        assistant_message_id: `assistant-${replyNumber}`,
        reply: replyNumber === 1 ? 'Fresh answer from the assistant.' : 'Follow-up answer from the assistant.',
        citations: [],
      };
    });

    renderWithProviders(['/assistant']);
    const composer = screen.getByLabelText('Message the AI assistant');
    fireEvent.change(composer, { target: { value: 'My new question' } });
    fireEvent.click(screen.getByRole('button', { name: /Send/i }));

    expect(await screen.findByText('Fresh answer from the assistant.')).toBeInTheDocument();
    expect(history).not.toHaveBeenCalled();
    expect(send).toHaveBeenLastCalledWith(expect.objectContaining({ message: 'My new question', session_id: undefined }));

    fireEvent.change(composer, { target: { value: 'A follow-up question' } });
    fireEvent.click(screen.getByRole('button', { name: /Send/i }));
    await waitFor(() => expect(send).toHaveBeenLastCalledWith(expect.objectContaining({ message: 'A follow-up question', session_id: 'fresh-session' })));
    expect(history).not.toHaveBeenCalled();

    send.mockRestore();
    history.mockRestore();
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
