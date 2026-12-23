import { apiClient, USE_MOCK_API } from './api';
import { mockService } from './mockService';

export const authService = {
  login: (payload) =>
    USE_MOCK_API ? mockService.login(payload) : apiClient.post('/auth/login', payload),
  register: (payload) =>
    USE_MOCK_API ? mockService.register(payload) : apiClient.post('/auth/register', payload),
  getMe: () => (USE_MOCK_API ? mockService.getMe() : apiClient.get('/auth/me')),
  updateProfile: (payload) =>
    USE_MOCK_API ? mockService.updateProfile(payload) : apiClient.put('/profile', payload),
};

export const schemeService = {
  getSchemes: (params) =>
    USE_MOCK_API ? mockService.getSchemes(params) : apiClient.get('/schemes', { params }),
  getSchemeById: (id) =>
    USE_MOCK_API ? mockService.getSchemeById(id) : apiClient.get(`/schemes/${id}`),
  compareSchemes: (schemeIds) =>
    USE_MOCK_API
      ? mockService.compareSchemes(schemeIds)
      : apiClient.post('/schemes/compare', { schemeIds }),
};

export const documentService = {
  getDocuments: () =>
    USE_MOCK_API ? mockService.getDocuments() : apiClient.get('/documents'),
  uploadDocument: (formDataPayload) => {
    if (USE_MOCK_API) return mockService.uploadDocument(formDataPayload);
    const formData = new FormData();
    formData.append('file', formDataPayload.file);
    formData.append('documentType', formDataPayload.documentType);
    if (formDataPayload.notes) formData.append('notes', formDataPayload.notes);
    return apiClient.post('/documents/upload', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
  },
  deleteDocument: (id) =>
    USE_MOCK_API ? mockService.deleteDocument(id) : apiClient.delete(`/documents/${id}`),
};

export const aiService = {
  sendMessage: (payload) =>
    USE_MOCK_API ? mockService.sendChatMessage(payload) : apiClient.post('/ai/chat', payload),
  getHistory: () =>
    USE_MOCK_API ? mockService.getChatHistory() : apiClient.get('/ai/history'),
  analyzeDocument: (documentId) =>
    USE_MOCK_API
      ? mockService.analyzeDocument(documentId)
      : apiClient.post('/ai/analyze-document', { documentId }),
};

export const eligibilityService = {
  evaluate: (payload) =>
    USE_MOCK_API
      ? mockService.evaluateEligibility(payload)
      : apiClient.post('/eligibility/evaluate', payload),
  getChecklist: (schemeId) =>
    USE_MOCK_API ? mockService.getChecklist(schemeId) : apiClient.get(`/checklist/${schemeId}`),
};

export const applicationService = {
  getApplications: () =>
    USE_MOCK_API ? mockService.getApplications() : apiClient.get('/applications'),
  submitApplication: (payload) =>
    USE_MOCK_API ? mockService.submitApplication(payload) : apiClient.post('/applications', payload),
};
