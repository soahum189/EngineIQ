import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Phase F5 Explanations, Spot-Check & Relevance', () => {
  test('explanations renders cached R1-R7 + Notice C and passes axe', async ({ page }) => {
    const errors: string[] = [];
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });
    await page.goto('/explanations?dataset=FD001&model=gru&unit=10');
    await expect(page.getByText(/Validator Checklist \(R1–R7\)/i)).toBeVisible({ timeout: 15_000 });
    await expect(page.locator('[data-notice="A"]')).toBeVisible();
    await expect(page.locator('[data-notice="C"]')).toBeVisible();

    const axe = await new AxeBuilder({ page }).analyze();
    const serious = axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious).toEqual([]);
    expect(errors).toEqual([]);
    await page.screenshot({
      path: '../reports/ui_screens/phase5_explanations.png',
      fullPage: true,
    });
  });

  test('explanations demonstrates generating + cancel and 503 states gracefully without crashing', async ({
    page,
  }) => {
    await page.goto('/explanations?dataset=FD001&model=gru&unit=1');
    await expect(page.getByText(/Live Prediction —/i)).toBeVisible({ timeout: 15_000 });

    // Intercept once with delay to demonstrate generating + Cancel cleanly regardless of Ollama status
    await page.route('**/v1/explain', async (route) => {
      await new Promise((r) => setTimeout(r, 2000));
      await route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'LLM unreachable in simulated check' }),
      });
    });

    await page.getByRole('button', { name: /Explain \(Cache-first\)/i }).click();
    await expect(page.getByText(/Generating explanation via local LLM/i)).toBeVisible({
      timeout: 5_000,
    });
    await page.getByRole('button', { name: 'Cancel' }).click();
    await expect(page.getByText(/Generating explanation via local LLM/i)).not.toBeVisible();

    // Immediate 503 check
    await page.unroute('**/v1/explain');
    await page.route('**/v1/explain', (route) =>
      route.fulfill({
        status: 503,
        contentType: 'application/json',
        body: JSON.stringify({ detail: 'No saved explanation and no LLM configured' }),
      }),
    );
    await page.getByRole('button', { name: /Explain \(Cache-first\)/i }).click();
    await expect(page.getByText(/No Cached Explanation & No LLM Reachable/i)).toBeVisible({
      timeout: 10_000,
    });
    await expect(page.getByText(/Live Prediction —/i)).toBeVisible();
  });

  test('spot-check and relevance load real data, notices B/C, and pass axe', async ({ page }) => {
    const errors: string[] = [];
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });
    await page.goto('/explanations/spot-check');
    await expect(page.getByRole('heading', { name: /Human Spot-Check Workflow/i })).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.locator('[data-notice="C"]')).toBeVisible();

    let axe = await new AxeBuilder({ page }).analyze();
    expect(axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual(
      [],
    );
    await page.screenshot({ path: '../reports/ui_screens/phase5_spot_check.png', fullPage: true });

    await page.goto('/relevance');
    await expect(page.getByRole('heading', { name: /Relevance Study \(Axis 3\)/i })).toBeVisible({
      timeout: 15_000,
    });
    await expect(page.locator('[data-notice="B"]')).toBeVisible();

    axe = await new AxeBuilder({ page }).analyze();
    expect(axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual(
      [],
    );
    expect(errors).toEqual([]);
    await page.screenshot({ path: '../reports/ui_screens/phase5_relevance.png', fullPage: true });
  });
});
