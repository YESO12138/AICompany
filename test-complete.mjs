import { chromium } from 'playwright';

async function test() {
  const browser = await chromium.launch({ headless: true });
  const page = await browser.newPage({ viewport: { width: 1400, height: 1200 } });
  
  try {
    console.log('=== E2E Test: Full Configuration Test ===\n');
    
    // Test 1: Provider Config Persistence
    console.log('Test 1: Provider Configuration Persistence');
    console.log('============================================');
    
    await page.goto('http://localhost:8000/settings', { waitUntil: 'networkidle' });
    await page.click('button:has-text("LLM 供应商")');
    await page.waitForTimeout(2000);
    
    // Select OpenAI and check if api_base is loaded from persistence
    await page.click('button:has-text("OpenAI")');
    await page.waitForTimeout(1000);
    
    const apiBaseInput = await page.locator('input[placeholder*="自定义"]');
    const apiBaseValue = await apiBaseInput.inputValue();
    console.log(`  OpenAI API Base: "${apiBaseValue}"`);
    
    if (apiBaseValue === 'https://test.example.com/v1') {
      console.log('  ✅ Provider config loaded from persistence!');
    } else {
      console.log('  ❌ Provider config NOT loaded correctly');
    }
    
    // Test 2: Save new config and reload
    console.log('\nTest 2: Save New Config and Reload');
    console.log('====================================');
    
    await apiBaseInput.fill('https://new-api.example.com/v2');
    await page.click('button:has-text("保存配置")');
    await page.waitForTimeout(2000);
    
    // Reload and check
    await page.reload({ waitUntil: 'networkidle' });
    await page.click('button:has-text("LLM 供应商")');
    await page.waitForTimeout(2000);
    await page.click('button:has-text("OpenAI")');
    await page.waitForTimeout(1000);
    
    const reloadedValue = await apiBaseInput.inputValue();
    console.log(`  Reloaded API Base: "${reloadedValue}"`);
    
    if (reloadedValue === 'https://new-api.example.com/v2') {
      console.log('  ✅ New config persisted!');
    } else {
      console.log('  ❌ New config NOT persisted');
    }
    
    // Test 3: Agent Config Test Connection
    console.log('\nTest 3: Agent Configuration Test Connection');
    console.log('=============================================');
    
    await page.click('button:has-text("Agent 配置")');
    await page.waitForTimeout(2000);
    await page.click('button:has-text("架构师")');
    await page.waitForTimeout(1000);
    
    // Set model
    const modelInput = await page.locator('input[placeholder*="anthropic/claude"]').first();
    await modelInput.fill('glm-5');
    console.log('  Set model to: glm-5');
    
    // Click test
    await page.click('button:has-text("测试连接")');
    console.log('  Clicked test connection...');
    await page.waitForTimeout(10000);
    
    // Check result
    const body = await page.locator('body').textContent();
    if (body?.includes('连接成功')) {
      console.log('  ✅ Agent test connection passed!');
    } else if (body?.includes('错误')) {
      const errorMatch = body.match(/model `[^`]+`/);
      console.log('  ❌ Agent test failed:', errorMatch ? errorMatch[0] : 'Unknown error');
    }
    
    console.log('\n=== All Tests Complete ===');
    
  } catch (e) {
    console.error('Error:', e.message);
    await page.screenshot({ path: '/tmp/error.png', fullPage: true });
  } finally {
    await browser.close();
  }
}

test();
