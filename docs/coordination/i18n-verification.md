# Global Three-Language (EN / HI / TE) i18n Verification Report

**Branch:** `feature/frontend`  
**Owner:** `24501A0580`  
**Date:** 2026-12-24

---

## 1. Supported Languages
1. **English (`en`)**
2. **Hindi (`hi` — हिन्दी)**
3. **Telugu (`te` — తెలుగు)**

## 2. Architecture
- Centralized dictionary in `frontend/src/data/translations.js` with `deepMergeFallback` in `frontend/src/context/LanguageContext.jsx` ensuring automatic English fallback for any nested key.
- Persistent preference via `localStorage` (`jansaarthi_lang`) and `document.documentElement.lang` synchronization without page reload.
- Global `LanguageSelector` in `Navbar` switches `Navbar`, `Footer`, `Sidebar`, `AppLayout`, `LandingPage`, `LoginPage`, `RegisterPage`, `ForgotPasswordPage`, `PublicAssistantPage`, `DashboardPage`, `SchemesPage`, `EligibilityWizardPage`, `ChatHistoryPage`, `HowItWorksPage`, `AboutPage`, `ResourcesPage`, and `ContactPage` immediately.

## 3. Automated Test Verification
- Verified in `frontend/src/test/App.test.jsx`: switching `en` → `hi` → `te` updates both hero headings (`सरकारी सेवाएं।`, `ప్రభుత్వ సేవలు.`) and navigation items (`योजनाएं देखें`, `పథకాలు చూడండి`) synchronously.
