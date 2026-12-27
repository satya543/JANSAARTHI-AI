import { apiClient, USE_MOCK_API } from './api';
import { mockService } from './mockService';

export const authService = {
  login: (payload) =>
    USE_MOCK_API ? mockService.login(payload) : apiClient.post('/auth/login', payload),
  register: (payload) =>
    USE_MOCK_API ? mockService.register(payload) : apiClient.post('/auth/register', payload),
  initiateRegister: (payload) =>
    USE_MOCK_API
      ? Promise.resolve({ otp_required: true, purpose: 'register', expires_in: 300, resend_cooldown: 45 })
      : apiClient.post('/auth/register/initiate', payload),
  initiateLogin: (payload) =>
    USE_MOCK_API
      ? Promise.resolve({ otp_required: true, purpose: 'login', expires_in: 300, resend_cooldown: 45 })
      : apiClient.post('/auth/login/initiate', payload),
  verifyOtp: (payload) =>
    USE_MOCK_API
      ? mockService.login(payload).then((res) => ({ verified: true, access_token: res.token, user: res.user }))
      : apiClient.post('/auth/otp/verify', payload),
  resendOtp: (payload) =>
    USE_MOCK_API
      ? Promise.resolve({ otp_required: true, resend_cooldown: 45 })
      : apiClient.post('/auth/otp/resend', payload),
  adminLogin: (payload) =>
    USE_MOCK_API
      ? mockService.login(payload).then((res) => ({ access_token: res.token, user: { ...res.user, role: 'admin' } }))
      : apiClient.post('/admin/auth/login', payload),
  getMe: () => (USE_MOCK_API ? mockService.getMe() : apiClient.get('/auth/me')),
  updateProfile: (payload) =>
    USE_MOCK_API ? mockService.updateProfile(payload) : apiClient.patch('/users/me', payload),
};

export const schemeService = {
  getSchemes: (params) =>
    USE_MOCK_API ? mockService.getSchemes(params) : apiClient.get('/schemes', { params }),
  getSchemeById: (id) =>
    USE_MOCK_API ? mockService.getSchemeById(id) : apiClient.get(`/schemes/${id}`),
  compareSchemes: (schemeIds) => {
    if (USE_MOCK_API) return mockService.compareSchemes(schemeIds);
    const idsParam = Array.isArray(schemeIds) ? schemeIds.join(',') : String(schemeIds || '');
    return apiClient.get('/schemes/compare', { params: { ids: idsParam } });
  },
};

export const documentService = {
  getDocuments: async (params) => {
    if (USE_MOCK_API) return mockService.getDocuments();
    const res = await apiClient.get('/documents/', { params });
    const rawItems = Array.isArray(res?.items)
      ? res.items
      : Array.isArray(res?.documents)
        ? res.documents
        : [];
    const normalized = rawItems.map((d) => ({
      ...d,
      fileName: d.fileName || d.original_filename || d.file_name || 'Document',
      documentType: d.documentType || d.document_type || 'other',
      uploadedAt: d.uploadedAt || d.uploaded_at || d.created_at,
      extractedData: d.extractedData || d.extracted_data || d.ai_metadata?.extracted_data || null,
    }));
    return {
      ...(res && typeof res === 'object' ? res : {}),
      items: normalized,
      documents: normalized,
      total: res?.total ?? normalized.length,
    };
  },
  uploadDocument: async (formDataPayload) => {
    if (USE_MOCK_API) return mockService.uploadDocument(formDataPayload);
    const formData = new FormData();
    formData.append('file', formDataPayload.file);
    formData.append('document_type', formDataPayload.documentType || 'other');
    if (formDataPayload.notes) formData.append('notes', formDataPayload.notes);
    const doc = await apiClient.post('/documents/upload', formData, {
      headers: { 'Content-Type': undefined },
      timeout: 60000,
    });
    const normalized = {
      ...doc,
      fileName: doc.fileName || doc.original_filename || doc.file_name || 'Document',
      documentType: doc.documentType || doc.document_type || formDataPayload.documentType || 'other',
      uploadedAt: doc.uploadedAt || doc.uploaded_at || doc.created_at,
      extractedData: doc.extractedData || doc.extracted_data || doc.ai_metadata?.extracted_data || null,
    };
    return { ...normalized, document: normalized };
  },
  getDownloadUrl: (id) =>
    USE_MOCK_API ? Promise.resolve({ url: '#' }) : apiClient.get(`/documents/${id}/download`),
  deleteDocument: (id) =>
    USE_MOCK_API ? mockService.deleteDocument(id) : apiClient.delete(`/documents/${id}`),
};

export const aiService = {
  sendMessage: (payload) =>
    USE_MOCK_API ? mockService.sendChatMessage(payload) : apiClient.post('/chat/query', payload),
  getHistory: async (sessionId) => {
    if (USE_MOCK_API) return mockService.getChatHistory();
    const res = await apiClient.get('/chat/history', {
      params: sessionId ? { session_id: sessionId } : {},
    });
    const sessions = (res.sessions || res.conversations || []).map((s) => ({
      ...s,
      updatedAt: s.updatedAt || s.updated_at,
      lastMessage: s.lastMessage || s.last_message || '',
      messageCount: s.messageCount ?? s.message_count ?? 0,
    }));
    const messages = (res.messages || []).map((m) => ({
      ...m,
      text: m.text || m.content || '',
      timestamp:
        m.timestamp ||
        (m.created_at
          ? new Date(m.created_at).toLocaleTimeString('en-IN', {
              hour: '2-digit',
              minute: '2-digit',
            })
          : ''),
    }));
    return {
      ...res,
      sessions,
      conversations: sessions,
      messages,
    };
  },
  renameSession: (sessionId, title) =>
    USE_MOCK_API
      ? Promise.resolve({ id: sessionId, title })
      : apiClient.patch(`/chat/sessions/${sessionId}`, { title }),
  deleteSession: (sessionId) =>
    USE_MOCK_API
      ? Promise.resolve({ message: 'deleted' })
      : apiClient.delete(`/chat/sessions/${sessionId}`),
  analyzeDocument: (documentId) =>
    USE_MOCK_API
      ? mockService.analyzeDocument(documentId)
      : apiClient.post(`/documents/${documentId}/process`, {}, { timeout: 120000 }),
};

export const eligibilityService = {
  evaluate: (payload) =>
    USE_MOCK_API
      ? mockService.evaluateEligibility(payload)
      : apiClient.post('/eligibility/assess', payload),
  getChecklist: (schemeId) =>
    USE_MOCK_API
      ? mockService.getChecklist(schemeId)
      : apiClient.post('/checklists/generate', { scheme_id: schemeId }),
};

export const formService = {
  extractForm: (formData) =>
    USE_MOCK_API
      ? Promise.resolve({
          id: 'mock-form-1',
          form_name: formData.get('form_name') || 'Scholarship Application Form',
          draft_payload: { full_name: 'Ramesh Kumar Reddy', state: 'Andhra Pradesh', annual_income: '120000' },
          mapped_fields: [
            { field_key: 'full_name', label: 'Applicant Full Name', value: 'Ramesh Kumar Reddy', source_document_name: 'Aadhaar Card', page_number: 1, confidence: 0.94, requires_manual_verification: true },
            { field_key: 'annual_income', label: 'Annual Family Income (INR)', value: '120000', source_document_name: 'Income Certificate', page_number: 1, confidence: 0.91, requires_manual_verification: true },
          ],
          missing_fields: [{ field_key: 'bank_account', label: 'Bank Account / IFSC', reason: 'Not found in verified Citizen Document Vault' }],
          user_approved: false,
          status: 'draft',
        })
      : apiClient.post('/forms/extract', formData, { headers: { 'Content-Type': undefined }, timeout: 60000 }),
  listForms: () => (USE_MOCK_API ? Promise.resolve({ items: [], total: 0 }) : apiClient.get('/forms/')),
  updateForm: (id, payload) =>
    USE_MOCK_API ? Promise.resolve({ id, ...payload }) : apiClient.patch(`/forms/${id}`, payload),
};

export const adminMonitoringService = {
  getOverview: (window = '24h') => apiClient.get('/admin/monitoring/overview', { params: { window } }),
  getRequests: (params) => apiClient.get('/admin/monitoring/requests', { params }),
  getTokens: () => apiClient.get('/admin/monitoring/tokens'),
  getCosts: () => apiClient.get('/admin/monitoring/costs'),
  getServices: () => apiClient.get('/admin/monitoring/services'),
  getAlerts: (status) => apiClient.get('/admin/monitoring/alerts', { params: status ? { status } : {} }),
  acknowledgeAlert: (id) => apiClient.post(`/admin/monitoring/alerts/${id}/acknowledge`),
  resolveAlert: (id) => apiClient.post(`/admin/monitoring/alerts/${id}/resolve`),
};

export const applicationService = {
  getApplications: () =>
    USE_MOCK_API ? mockService.getApplications() : apiClient.get('/applications'),
  submitApplication: (payload) =>
    USE_MOCK_API ? mockService.submitApplication(payload) : apiClient.post('/applications', payload),
};
