import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Phase F4 Attribution & Retrieval + ChunkDrawer', () => {
  test('attribution loads visuals and passes axe', async ({ page }) => {
    const errors: string[] = [];
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });
    await page.goto('/attribution?dataset=FD001');
    await expect(
      page.getByRole('heading', { name: /Feature & Component Attribution — FD001/i }),
    ).toBeVisible({ timeout: 15_000 });
    await expect(page.getByText(/Unreviewed sensor-to-component map/i)).toBeVisible();

    const axe = await new AxeBuilder({ page }).analyze();
    const serious = axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious).toEqual([]);
    expect(errors).toEqual([]);
    await page.screenshot({ path: '../reports/ui_screens/phase4_attribution.png', fullPage: true });
  });

  test('retrieval chunk drawer opens and shareable export excludes 27 local-only chunks', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });
    await page.goto('/retrieval');
    await expect(page.getByRole('heading', { name: /Retrieval & Knowledge Base/i })).toBeVisible({
      timeout: 15_000,
    });

    // Trigger shareable chunk export
    const downloadPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: /Export Shareable Chunks CSV/i }).click();
    await downloadPromise;
    await expect(
      page.getByText(/Exported 135 shareable chunks \(excluded 27 local-only chunks\)/i),
    ).toBeVisible();

    // Open ChunkDrawer on a citation chip
    await page
      .getByRole('button', { name: /note_hpc_degradation_signals-0002/i })
      .first()
      .click();
    await expect(page.getByRole('dialog')).toBeVisible();
    await page.getByRole('button', { name: /Close chunk drawer/i }).click();

    const axe = await new AxeBuilder({ page }).analyze();
    const serious = axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical');
    expect(serious).toEqual([]);
    expect(errors).toEqual([]);
    await page.screenshot({ path: '../reports/ui_screens/phase4_retrieval.png', fullPage: true });
  });
});
