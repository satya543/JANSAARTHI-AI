import {
  MOCK_APPLICATIONS,
  MOCK_CONVERSATIONS,
  MOCK_DOCUMENTS,
  MOCK_SCHEMES,
  MOCK_USER,
} from './mockData';

const delay = (ms = 350) => new Promise((resolve) => setTimeout(resolve, ms));

// Mutable in-memory store for session interactivity
let documentsStore = [...MOCK_DOCUMENTS];
let applicationsStore = [...MOCK_APPLICATIONS];
let userStore = { ...MOCK_USER };
let conversationsStore = [...MOCK_CONVERSATIONS];

export const mockService = {
  async login({ email }) {
    await delay(300);
    userStore = { ...userStore, email: email || userStore.email };
    return {
      token: 'mock-jwt-jansaarthi-24501A0580',
      user: userStore,
    };
  },

  async register(payload) {
    await delay(400);
    userStore = {
      ...userStore,
      fullName: payload.fullName || payload.full_name,
      email: payload.email,
      phone: payload.phone,
      state: payload.state || 'Andhra Pradesh',
      preferredLanguage: payload.preferredLanguage || payload.preferred_language || 'en',
    };
    return {
      token: 'mock-jwt-jansaarthi-24501A0580',
      user: userStore,
    };
  },

  async getMe() {
    await delay(200);
    return { user: userStore };
  },

  async updateProfile(payload) {
    await delay(300);
    userStore = { ...userStore, ...payload };
    return { user: userStore };
  },

  async getSchemes(filters = {}) {
    await delay(250);
    const { search = '', category = 'All', level = 'All', state = 'All' } = filters;
    const q = search.trim().toLowerCase();
    const filtered = MOCK_SCHEMES.filter((s) => {
      const matchSearch =
        !q ||
        s.name.toLowerCase().includes(q) ||
        s.code.toLowerCase().includes(q) ||
        s.ministry.toLowerCase().includes(q) ||
        s.description.toLowerCase().includes(q);
      const matchCat = category === 'All' || s.category === category;
      const matchLevel = level === 'All' || s.level === level;
      const matchState = state === 'All' || s.state === 'All India' || s.state === state;
      return matchSearch && matchCat && matchLevel && matchState;
    });
    return { schemes: filtered };
  },

  async getSchemeById(id) {
    await delay(200);
    const scheme = MOCK_SCHEMES.find((s) => s.id === id);
    if (!scheme) throw new Error('Scheme not found');
    return { scheme };
  },

  async compareSchemes(schemeIds) {
    await delay(250);
    const comparison = MOCK_SCHEMES.filter((s) => schemeIds.includes(s.id));
    return { comparison };
  },

  async getDocuments() {
    await delay(250);
    return { documents: documentsStore };
  },

  async uploadDocument({ file, documentType, notes }) {
    await delay(600);
    const newDoc = {
      id: `doc-${Date.now()}`,
      fileName: file?.name || 'Uploaded_Document.pdf',
      documentType: documentType || 'Official Document',
      status: 'verified',
      uploadedAt: new Date().toISOString(),
      fileSize: file ? `${Math.max(1, Math.round(file.size / 1024))} KB` : '512 KB',
      fileUrl: file ? URL.createObjectURL(file) : '',
      notes: notes || '',
      extractedData: {
        'Document Type': documentType || 'Official Document',
        'Holder Name': userStore.fullName,
        'Verification': 'AI OCR Extracted & Format Validated',
        'State': userStore.state,
      },
    };
    documentsStore = [newDoc, ...documentsStore];
    return { document: newDoc };
  },

  async deleteDocument(id) {
    await delay(250);
    documentsStore = documentsStore.filter((d) => d.id !== id);
    return { success: true };
  },

  async analyzeDocument(documentId) {
    await delay(500);
    const doc = documentsStore.find((d) => d.id === documentId);
    return {
      summary: `AI OCR verified ${doc?.fileName || 'document'} with high confidence. Ready for scheme auto-fill.`,
      extractedFields: doc?.extractedData || {},
      warnings: doc?.status === 'needs_review' ? ['Please verify survey number clarity before final submission.'] : [],
    };
  },

  async evaluateEligibility(profile) {
    await delay(450);
    const income = Number(profile.annualIncome || 0);
    const eligibleSchemes = MOCK_SCHEMES.map((scheme) => {
      const rules = scheme.eligibilityRules;
      const incomeOk = income <= rules.maxIncome;
      const occOk = rules.occupations.includes(profile.occupation);
      const catOk = rules.categories.includes(profile.category);
      const stateOk = scheme.state === 'All India' || scheme.state === profile.state;

      let score = 40;
      const reasons = [];
      const missingCriteria = [];

      if (incomeOk) {
        score += 25;
        reasons.push(`Annual income (₹${income.toLocaleString('en-IN')}) is within ₹${rules.maxIncome.toLocaleString('en-IN')} limit.`);
      } else {
        missingCriteria.push(`Income exceeds scheme ceiling of ₹${rules.maxIncome.toLocaleString('en-IN')}.`);
      }

      if (occOk) {
        score += 20;
        reasons.push(`Matches target occupation (${profile.occupation}).`);
      } else {
        missingCriteria.push(`Primary occupation (${profile.occupation}) differs from target group.`);
      }

      if (catOk && stateOk) {
        score += 15;
        reasons.push(`Eligible in ${profile.state} under ${profile.category} category.`);
      } else if (!stateOk) {
        missingCriteria.push(`Restricted to residents of ${scheme.state}.`);
      }

      return {
        scheme,
        matchScore: Math.min(98, score),
        eligible: incomeOk && occOk && catOk && stateOk,
        reasons,
        missingCriteria,
      };
    }).sort((a, b) => b.matchScore - a.matchScore);

    return { eligibleSchemes };
  },

  async getChecklist(schemeId) {
    await delay(250);
    const scheme = MOCK_SCHEMES.find((s) => s.id === schemeId) || MOCK_SCHEMES[0];
    const uploadedTypes = new Set(documentsStore.map((d) => d.documentType.toLowerCase()));
    const items = scheme.requiredDocuments.map((docName, idx) => {
      const matched = Array.from(uploadedTypes).some((t) =>
        docName.toLowerCase().includes(t.split(' ')[0])
      );
      return {
        id: `${scheme.id}-item-${idx}`,
        documentName: docName,
        required: true,
        status: matched ? 'uploaded' : 'missing',
        description: matched
          ? 'Found in your Citizen Document Vault.'
          : 'Upload this document or keep an attested copy ready.',
      };
    });
    return { schemeId: scheme.id, schemeName: scheme.name, items };
  },

  async getApplications() {
    await delay(250);
    return { applications: applicationsStore };
  },

  async submitApplication({ schemeId, formData }) {
    await delay(500);
    const scheme = MOCK_SCHEMES.find((s) => s.id === schemeId) || MOCK_SCHEMES[0];
    const newApp = {
      id: `app-${Date.now()}`,
      referenceNumber: `JS-2026-${Math.floor(10000 + Math.random() * 89999)}`,
      schemeId: scheme.id,
      schemeName: scheme.name,
      status: 'submitted',
      submittedAt: new Date().toISOString(),
      updatedAt: new Date().toISOString(),
      officialUrl: scheme.officialUrl,
      formData,
      steps: [
        { label: 'Application Drafted', status: 'completed', date: 'Today' },
        { label: 'Documents Attached', status: 'completed', date: 'Today' },
        { label: 'Submitted for Nodal Verification', status: 'current', date: 'Today' },
        { label: 'Department Approval', status: 'pending', date: 'Pending' },
      ],
    };
    applicationsStore = [newApp, ...applicationsStore];
    return { application: newApp };
  },

  async getChatHistory(sessionId) {
    await delay(200);
    if (sessionId) {
      const session = conversationsStore.find((item) => String(item.id) === String(sessionId));
      return { session, messages: session?.messages || [] };
    }
    return { conversations: conversationsStore };
  },

  async sendChatMessage({ message, language = 'en', session_id: sessionId }) {
    await delay(550);
    const langPrefix =
      language === 'hi'
        ? '【हिन्दी उत्तर】 '
        : language === 'te'
          ? '【తెలుగు సమాధానం】 '
          : '';

    const q = message.toLowerCase();
    let reply = `${langPrefix}Based on JANSAARTHI-AI's verified scheme database and your uploaded documents, you can check exact eligibility using the Eligibility Wizard and prepare your pre-filled form under Smart Apply.`;
    let citations = [
      {
        title: 'MyScheme National Portal Directory',
        source: 'myscheme.gov.in',
        url: 'https://www.myscheme.gov.in/',
        snippet: 'Centralized discovery of Central and State Government welfare schemes.',
      },
    ];

    if (q.includes('kisan') || q.includes('farmer') || q.includes('किसान') || q.includes('రైతు')) {
      reply = `${langPrefix}Under PM-KISAN, eligible landholding farmer families receive ₹6,000/year in three ₹2,000 installments. You need an Aadhaar Card, Landholding Record (Pattadar Passbook), and an Aadhaar-seeded bank account.`;
      citations = [
        {
          title: 'PM-KISAN Official Guidelines',
          source: 'pmkisan.gov.in',
          url: 'https://pmkisan.gov.in/',
          snippet: '₹6,000 annual DBT support in 3 equal installments.',
        },
      ];
    } else if (q.includes('ayushman') || q.includes('health') || q.includes('आयुष्मान') || q.includes('ఆరోగ్య')) {
      reply = `${langPrefix}Ayushman Bharat (PM-JAY) provides ₹5,00,000 annual cashless hospitalization coverage per family. Bring your Aadhaar Card and Ration Card to an empanelled hospital or Ayushman Mitra desk for e-KYC.`;
      citations = [
        {
          title: 'National Health Authority — PM-JAY',
          source: 'pmjay.gov.in',
          url: 'https://pmjay.gov.in/',
          snippet: 'Cashless secondary & tertiary care up to ₹5 lakh per family per year.',
        },
      ];
    }

    const now = new Date();
    const timestamp = now.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' });
    let session = conversationsStore.find((item) => String(item.id) === String(sessionId));
    if (!session) {
      session = { id: `conv-${Date.now()}`, title: message.slice(0, 60), messages: [], language };
    }
    const userMessage = { id: `u-${Date.now()}`, role: 'user', text: message, timestamp };
    const assistantMessage = { id: `a-${Date.now()}`, role: 'assistant', text: reply, citations, timestamp };
    session = {
      ...session,
      title: session.title || message.slice(0, 60),
      language,
      updatedAt: now.toISOString(),
      lastMessage: reply.slice(0, 160),
      messages: [...(session.messages || []), userMessage, assistantMessage],
    };
    conversationsStore = [session, ...conversationsStore.filter((item) => item.id !== session.id)];
    return { reply, citations, session_id: session.id, assistant_message_id: assistantMessage.id };
  },

  async renameChatSession(sessionId, title) {
    conversationsStore = conversationsStore.map((session) => (
      String(session.id) === String(sessionId) ? { ...session, title } : session
    ));
    return { id: sessionId, title };
  },

  async deleteChatSession(sessionId) {
    conversationsStore = conversationsStore.filter((session) => String(session.id) !== String(sessionId));
    return { message: 'deleted' };
  },
};
