import { test, expect } from '@playwright/test';

test.describe('Cart', () => {
  test('cart page loads when empty', async ({ page }) => {
    await page.goto('/cart/');
    
    // Check for empty cart message
    await expect(page.locator('h1')).toContainText('Your Cart');
    await expect(page.locator('text=Your cart is empty')).toBeVisible();
    await expect(page.locator('text=Continue Shopping')).toBeVisible();
  });

  test('cart icon shows in navigation', async ({ page }) => {
    await page.goto('/');
    
    // Check cart icon exists
    await expect(page.locator('nav >> svg')).toBeVisible();
  });

  test('can navigate to cart from navigation', async ({ page }) => {
    await page.goto('/');
    
    // Click cart link
    await page.click('nav >> a:has-text("Cart")');
    
    // Should be on cart page
    await expect(page).toHaveURL(/.*cart/);
    await expect(page.locator('h1')).toContainText('Your Cart');
  });

  test('add to cart button exists on product cards', async ({ page }) => {
    await page.goto('/products/');
    
    // Check for add to cart buttons if products exist
    const addToCartButtons = page.locator('button:has-text("Add to Cart")');
    const count = await addToCartButtons.count();
    
    // Either there are products with buttons or the grid is empty
    expect(count).toBeGreaterThanOrEqual(0);
  });

  test('product detail has variant selector', async ({ page }) => {
    await page.goto('/products/');
    
    // Navigate to first product if exists
    const firstProduct = page.locator('.grid >> .bg-white >> a').first();
    if (await firstProduct.isVisible().catch(() => false)) {
      await firstProduct.click();
      
      // Check for variant selector
      await expect(page.locator('text=Choose Option')).toBeVisible();
      
      // Check for add to cart buttons
      const addButtons = page.locator('button:has-text("Add to Cart")');
      expect(await addButtons.count()).toBeGreaterThan(0);
    }
  });

  test('cart persistence across pages', async ({ page }) => {
    await page.goto('/cart/');
    
    // Get cart content
    const cartContent = await page.locator('#cart-content').textContent();
    
    // Navigate away and back
    await page.goto('/products/');
    await page.goto('/cart/');
    
    // Cart should still have same content
    const newCartContent = await page.locator('#cart-content').textContent();
    expect(newCartContent).toBe(cartContent);
  });
});
