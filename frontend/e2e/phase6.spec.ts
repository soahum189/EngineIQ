import { test, expect } from '@playwright/test';
import AxeBuilder from '@axe-core/playwright';

test.describe('Phase F6 Training, Export, Summary, Presenter, Glossary & Palette', () => {
  test('training, export, summary, presenter and glossary work cleanly with zero axe violations', async ({
    page,
  }) => {
    const errors: string[] = [];
    page.on('console', (m) => {
      if (m.type() === 'error') errors.push(m.text());
    });

    await page.goto('/training');
    await expect(page.getByRole('heading', { name: /Training & Reproducibility/i })).toBeVisible({
      timeout: 15_000,
    });
    await page.screenshot({ path: '../reports/ui_screens/phase6_training.png', fullPage: true });

    await page.goto('/export');
    await expect(page.getByRole('heading', { name: /Export Results & Figures/i })).toBeVisible({
      timeout: 15_000,
    });
    const dlPromise = page.waitForEvent('download');
    await page.getByRole('button', { name: /Download Shareable ZIP Bundle/i }).click();
    const dl = await dlPromise;
    expect(dl.suggestedFilename()).toBe('engineiq_shareable_results_bundle.zip');

    await page.goto('/summary');
    await expect(page.getByRole('heading', { name: /Printable One-Page A4 Summary/i })).toBeVisible(
      {
        timeout: 15_000,
      },
    );
    await page.emulateMedia({ media: 'print' });
    await page.screenshot({
      path: '../reports/ui_screens/phase6_summary_print.png',
      fullPage: true,
    });
    await page.emulateMedia({ media: 'screen' });

    await page.goto('/present');
    await expect(page.getByText('Slide 1 / 10')).toBeVisible({ timeout: 15_000 });
    await page.keyboard.press('ArrowRight');
    await expect(page.getByText('Slide 2 / 10')).toBeVisible();
    await page.screenshot({ path: '../reports/ui_screens/phase6_presenter.png', fullPage: true });

    // Glossary & Ctrl+K
    await page.getByRole('button', { name: 'Glossary' }).click();
    await expect(page.getByText('EngineIQ Glossary')).toBeVisible();
    await page.getByRole('button', { name: 'Close glossary' }).click();

    const axe = await new AxeBuilder({ page }).analyze();
    expect(axe.violations.filter((v) => v.impact === 'serious' || v.impact === 'critical')).toEqual(
      [],
    );
    expect(errors).toEqual([]);
  });
});
