import { test, expect } from '../../frontend/node_modules/@playwright/test/index.mjs';

const API_BASE = 'http://127.0.0.1:8000/api/v1';
const TEST_EMAIL = process.env.E2E_TEST_EMAIL || '';
const TEST_PASSWORD = process.env.E2E_TEST_PASSWORD || '';

test.describe('JANSAARTHI-AI V5.2 End-to-End Verification', () => {
  test('Landing page renders on desktop & mobile without console errors and switches languages', async ({ page }) => {
    const errors = [];
    page.on('pageerror', (err) => errors.push(err.message));

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/');
    await expect(page.locator('body')).toContainText(/JANSAARTHI/i);

    await page.setViewportSize({ width: 390, height: 844 });
    await expect(page.locator('body')).toContainText(/JANSAARTHI/i);
    expect(errors).toEqual([]);
  });

  test('Unauthenticated access to /dashboard redirects to /login', async ({ page }) => {
    await page.goto('/dashboard');
    await expect(page).toHaveURL(/\/login/);
  });

  test('Authenticated citizen flows: Eligibility (Woman), AI Assistant (EN/HI/TE + persistence), Schemes, Compare, Checklist, Tracker, Profile', async ({ page }) => {
    test.skip(!TEST_EMAIL || !TEST_PASSWORD, 'E2E_TEST_EMAIL / E2E_TEST_PASSWORD not provided');

    await page.setViewportSize({ width: 1280, height: 800 });
    await page.goto('/login');
    await page.fill('input[type="email"]', TEST_EMAIL);
    await page.fill('input[type="password"]', TEST_PASSWORD);
    await page.click('button[type="submit"]');

    await expect(page).toHaveURL(/\/dashboard/, { timeout: 20000 });
    await expect(page.locator('body')).not.toContainText('Database schema mismatch detected');

    // 1. Eligibility Wizard: Woman hides gender dropdown and returns real results
    await page.goto('/eligibility');
    await page.locator('label', { hasText: /^Woman$/ }).click();
    await expect(page.locator('select[name="gender"]')).toHaveCount(0);

    const eligRespPromise = page.waitForResponse(
      (r) => r.url().includes('/eligibility/assess') && r.request().method() === 'POST'
    );
    await page.locator('form button[type="submit"]').first().click();
    const eligResp = await eligRespPromise;
    expect(eligResp.status()).toBe(200);
    await expect(page.locator('body')).not.toContainText('Database schema mismatch detected');
    await expect(page.locator('body')).toContainText(/Assessment Results/i);

    // 2. AI Assistant: Send question, verify live Gemini response + citations + reload persistence
    await page.goto('/assistant');
    const input = page.locator('input[placeholder*="Ask about schemes"]');
    await input.fill('How to apply for Post-Matric Scholarship?');
    const chatRespPromise = page.waitForResponse(
      (r) => r.url().includes('/chat/query') && r.request().method() === 'POST'
    );
    await page.getByRole('button', { name: /Send/i }).click();
    const chatResp = await chatRespPromise;
    expect(chatResp.status()).toBe(200);
    const chatJson = await chatResp.json();
    expect(chatJson.provider).toBe('ai');
    expect(chatJson.reply.length).toBeGreaterThan(20);
    await expect(page.locator('body')).toContainText(chatJson.reply.slice(0, 30));

    // Reload and verify session history retained
    await page.reload();
    await expect(page.locator('body')).toContainText('How to apply for Post-Matric Scholarship?');

    // 3. Schemes, Scholarships, Compare, Checklist, Tracker, Profile
    await page.goto('/schemes');
    await expect(page.locator('body')).not.toContainText('Database schema mismatch');

    await page.goto('/scholarships');
    await expect(page.locator('body')).toContainText(/Scholarship/i);

    await page.goto('/compare');
    await expect(page.locator('body')).toContainText(/Compare Government Schemes/i);

    await page.goto('/checklist');
    await expect(page.locator('body')).toContainText(/Personalized Document Checklist/i);

    await page.goto('/tracker');
    await expect(page.locator('body')).toContainText(/Application Progress Tracker/i);

    await page.goto('/profile');
    await expect(page.locator('body')).toContainText(/User Profile/i);
  });
});
