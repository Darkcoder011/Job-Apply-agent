#!/usr/bin/env python3
"""
Simple test to check CAPTCHA detection without using AI.
"""

import asyncio
from src.browser.automation_engine import BrowserAutomationEngine
from src.ai.form_analyzer import AIFormAnalyzer
from src.utils.config_manager import ConfigManager

async def simple_captcha_test():
    """Test CAPTCHA detection with a simple page."""
    
    # Load configuration
    config_manager = ConfigManager()
    config = config_manager.load_config()
    
    # Initialize AI analyzer (won't use it due to quota)
    ai_analyzer = AIFormAnalyzer(config.ai.gemini_api_key)
    
    # Initialize browser engine
    browser_engine = BrowserAutomationEngine(ai_analyzer)
    
    # Initialize browser
    if not await browser_engine.initialize_browser():
        print("❌ Failed to initialize browser")
        return
    
    print("✅ Browser initialized successfully")
    
    # Test with a simple page that has no CAPTCHA
    simple_html = """
    <html>
    <body>
        <h1>Job Application</h1>
        <form>
            <label>Would you need visa sponsorship to work in the US?</label>
            <input type="radio" name="visa" value="Yes"> Yes
            <input type="radio" name="visa" value="No"> No
            
            <label>Are you legally authorized to work?</label>
            <input type="radio" name="work_auth" value="Yes"> Yes
            <input type="radio" name="work_auth" value="No"> No
            
            <button type="submit">Submit Application</button>
        </form>
    </body>
    </html>
    """
    
    await browser_engine.current_page.set_content(simple_html)
    
    print("📋 Testing CAPTCHA detection on simple form...")
    
    # Test CAPTCHA detection
    no_captcha = await browser_engine.handle_captcha_detection()
    
    if no_captcha:
        print("✅ RESULT: No CAPTCHA detected (correct)")
    else:
        print("❌ RESULT: CAPTCHA incorrectly detected")
    
    # Test with actual CAPTCHA
    captcha_html = """
    <html>
    <body>
        <h1>Job Application</h1>
        <form>
            <label>Name:</label>
            <input type="text" name="name">
            
            <div class="g-recaptcha" data-sitekey="test-key" style="width: 304px; height: 78px;">
                <iframe src="https://www.google.com/recaptcha/api2/anchor?k=test-key" width="304" height="78"></iframe>
            </div>
            
            <button type="submit">Submit</button>
        </form>
    </body>
    </html>
    """
    
    await browser_engine.current_page.set_content(captcha_html)
    
    print("📋 Testing CAPTCHA detection on page with actual CAPTCHA...")
    
    # Test CAPTCHA detection
    no_captcha = await browser_engine.handle_captcha_detection()
    
    if not no_captcha:
        print("✅ RESULT: CAPTCHA correctly detected")
    else:
        print("❌ RESULT: CAPTCHA not detected (should have been detected)")
    
    # Clean up
    await browser_engine.close_browser()
    
    print("\n🎉 Simple CAPTCHA test completed!")

if __name__ == "__main__":
    asyncio.run(simple_captcha_test())