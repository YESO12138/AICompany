import { chromium } from 'playwright';

async function testProvider() {
  const browser = await chromium.launch({ headless: true });
  const context = browser.contexts()[0];
  await context.clearCookies();
  const page = await context.newPage();
  
  try {
    console.log('1. Navigating directly to settings/providers...');
    await page.goto('http://localhost:8000/settings', { waitUntil: 'networkidle' });
    
    console.log('2. Clicking LLM 供应商 tab...');
    await page.click('text=LLM 供应商');
    await page.waitForTimeout(2000);
    
    console.log('3. Selecting OpenAI provider...');
    await page.locator('select').first().selectOption('openai');
    await page.waitForTimeout(1000);
    
    console.log('4. Getting all text/password inputs...');
    const allInputs = await page.locator('input[type="text"], input[type="password"]').all();
    console.log(`Found ${allInputs.length} text/password inputs:`);
    
    for (let i = 0; i < allInputs.length; i++) {
      const input = allInputs[i];
      const type = await input.getAttribute('type');
      const placeholder = await input.getAttribute('placeholder');
      console.log(`  [${i}] type="${type}", placeholder="${placeholder}"`);
    }
    
    // Check page content for "测试模型"
    const pageText = await page.locator('body').textContent();
    console.log('\n5. Checking for "测试模型" text...');
    if (pageText?.includes('测试模型')) {
      console.log('  ✅ Found "测试模型" on page');
    } else {
      console.log('  ❌ "测试模型" NOT found');
    }
    
    // Now test API directly
    console.log('\n6. Testing API directly...');
    const apiResponse = await fetch('http://localhost:8000/api/v1/config/providers/openai/test', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({ model: 'glm-5' })
    });
    const apiResult = await apiResponse.json();
    console.log('API Result:', JSON.stringify(apiResult));
    
    await page.screenshot({ path: '/tmp/final-check.png', fullPage: true });
    
  } catch (error) {
    console.error('Error:', error.message);
    await page.screenshot({ path: '/tmp/error.png', fullPage: true });
  } finally {
    await browser.close();
  }
}

testProvider();
