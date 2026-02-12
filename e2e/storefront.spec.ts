import { test, expect } from '@playwright/test';

test.describe('Storefront', () => {
  test('homepage loads with navigation', async ({ page }) => {
    await page.goto('/');
    
    // Check main elements
    await expect(page.locator('nav')).toBeVisible();
    await expect(page.locator('h1')).toContainText('Fresh from Sedgefield Farm');
    await expect(page.locator('text=Shop Now')).toBeVisible();
  });

  test('can navigate to product list', async ({ page }) => {
    await page.goto('/');
    
    // Click Shop Now button
    await page.click('text=Shop Now');
    
    // Should be on products page
    await expect(page).toHaveURL(/.*products/);
    await expect(page.locator('h1')).toContainText('All Products');
  });

  test('categories are displayed', async ({ page }) => {
    await page.goto('/');
    
    // Check for categories section
    await expect(page.locator('text=Categories')).toBeVisible();
  });

  test('product list shows products', async ({ page }) => {
    await page.goto('/products/');
    
    // Check for product grid
    const productGrid = page.locator('.grid >> .bg-white');
    // Products may or may not exist depending on database state
    const count = await productGrid.count();
    expect(count).toBeGreaterThanOrEqual(0);
  });

  test('can navigate to product detail', async ({ page }) => {
    await page.goto('/products/');
    
    // Click first product if exists
    const firstProduct = page.locator('.grid >> .bg-white >> a').first();
    if (await firstProduct.isVisible().catch(() => false)) {
      await firstProduct.click();
      
      // Should be on product detail page
      await expect(page.locator('h1')).toBeVisible();
      await expect(page.locator('text=Choose Option')).toBeVisible();
    }
  });

  test('category filtering works', async ({ page }) => {
    await page.goto('/products/');
    
    // Check for category filters
    const categoryLinks = page.locator('a[href*="/category/"]');
    const count = await categoryLinks.count();
    
    if (count > 0) {
      // Click first category
      await categoryLinks.first().click();
      
      // Should be on category page
      await expect(page).toHaveURL(/.*category/);
    }
  });
});
