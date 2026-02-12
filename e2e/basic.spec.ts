import { test, expect } from '@playwright/test';

test.describe('Homepage', () => {
  test('should load successfully', async ({ page }) => {
    await page.goto('/');
    await expect(page).toHaveTitle(/Sedgefield Farm/);
    await expect(page.locator('h1')).toContainText('Welcome to Sedgefield Farm');
  });
});

test.describe('Admin', () => {
  test('should access admin login page', async ({ page }) => {
    await page.goto('/admin/');
    await expect(page.locator('h1')).toContainText('Log in');
  });
});
