import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Phase F3 Overview, Accuracy & Uncertainty', () => {
  for (const [name, route, heading] of [
    ['overview', '/', /Test-set accuracy is not distinguishable/i],
    ['accuracy', '/accuracy?dataset=FD001&label=raw', /Accuracy \(Axis 1\) — FD001/i],
    [
      'uncertainty',
      '/uncertainty?dataset=FD001&split=test_raw&level=0.9',
      /Uncertainty & Conformal Calibration — FD001/i,
    ],
  ] as const) {
    test(`${name} renders charts, notices, and passes axe`, async ({ page }) => {
      const errors: string[] = [];
      page.on('console', (m) => {
        if (m.type() === 'error') errors.push(m.text());
      });
      page.on('pageerror', (e) => errors.push(String(e)));

      await page.goto(route);
      await expect(page.getByRole('heading', { name: heading })).toBeVisible({ timeout: 15_000 });
      await expect(page.locator('[data-notice="A"]')).toBeVisible();
      await expect(page.locator('[data-footer-notice="B"]')).toBeVisible();

      if (name === 'overview') {
        await expect(page.locator('[data-notice="B"]')).toBeVisible();
      }
      // Verify "View as table" chart toggle works
      const toggle = page.getByRole('button', { name: 'View as table' }).first();
      if (await toggle.isVisible()) {
        await toggle.click();
        await expect(page.getByRole('button', { name: 'View as chart' }).first()).toBeVisible();
        await page.getByRole('button', { name: 'View as chart' }).first().click();
      }

      const axe = await new AxeBuilder({ page }).analyze();
      const serious = axe.violations.filter(
        (v) => v.impact === 'serious' || v.impact === 'critical',
      );
      expect(serious).toEqual([]);
      expect(errors).toEqual([]);

      await page.screenshot({ path: `../reports/ui_screens/phase3_${name}.png`, fullPage: true });
    });
  }
});
