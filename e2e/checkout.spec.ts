import { test, expect } from '@playwright/test';

test.describe('Checkout', () => {
  test('redirects to cart when empty', async ({ page }) => {
    await page.goto('/checkout/');
    await expect(page).toHaveURL(/.*cart/);
    await expect(page.locator('h1')).toContainText('Your Cart');
  });
});
