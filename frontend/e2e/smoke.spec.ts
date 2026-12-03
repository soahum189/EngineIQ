import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Phase F2 verification & shell gate', () => {
  test('verification page boots cleanly, shows mandatory notices, and passes axe', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('console', (msg) => {
      if (msg.type() === 'error') errors.push(msg.text());
    });
    page.on('pageerror', (err) => errors.push(String(err)));

    await page.goto('/verification');
    await expect(
      page.getByRole('heading', { name: 'Verification & File Integrity' }),
    ).toBeVisible();
    await expect(page.getByText('ALL CHECKS GREEN')).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText('44 / 44')).toBeVisible();
    await expect(page.getByText('162', { exact: true })).toBeVisible();

    // Notice A on page, Notice B in footer
    await expect(page.locator('[data-notice="A"]')).toBeVisible();
    await expect(page.locator('[data-footer-notice="B"]')).toBeVisible();

    const axe = await new AxeBuilder({ page }).analyze();
    const serious = axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious).toEqual([]);
    expect(errors).toEqual([]);

    await page.screenshot({
      path: '../reports/ui_screens/phase2_verification.png',
      fullPage: true,
    });
  });
});
