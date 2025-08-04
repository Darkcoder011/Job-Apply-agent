#!/usr/bin/env python3
"""
Test script to verify improved CAPTCHA detection logic.
"""

import asyncio
from src.browser.automation_engine import BrowserAutomationEngine
from src.ai.form_analyzer import AIFormAnalyzer
from src.utils.config_manager import ConfigManager

async def test_captcha_detection():
    """Test the improved CAPTCHA detection logic."""
    
    # Load configuration
    config_manager = ConfigManager()
    config = config_manager.load_config()
    
    # Initialize AI analyzer
    ai_analyzer = AIFormAnalyzer(config.ai.gemini_api_key)
    
    # Initialize browser engine
    browser_engine = BrowserAutomationEngine(ai_analyzer)
    
    # Initialize browser
    if not await browser_engine.initialize_browser():
        print("❌ Failed to initialize browser")
        return
    
    print("✅ Browser initialized successfully")
    
    # Test with a page that has legitimate Yes/No questions (not CAPTCHA)
    test_html = """
    <html>
    <body>
        <form>
            <label>Would you need visa sponsorship to work in the US?</label>
            <input type="radio" name="visa_sponsorship" value="Yes"> Yes
            <input type="radio" name="visa_sponsorship" value="No"> No
            
            <label>Are you legally authorized to work in the United States?</label>
            <input type="radio" name="work_auth" value="Yes"> Yes
            <input type="radio" name="work_auth" value="No"> No
            
            <label>Are you willing to relocate?</label>
            <input type="radio" name="relocate" value="Yes"> Yes
            <input type="radio" name="relocate" value="No"> No
        </form>
    </body>
    </html>
    """
    
    # Create a test page with the HTML
    await browser_engine.current_page.set_content(test_html)
    
    # Test CAPTCHA detection - should return True (no CAPTCHA detected)
    no_captcha_detected = await browser_engine.handle_captcha_detection()
    
    if no_captcha_detected:
        print("✅ CAPTCHA detection correctly identified legitimate Yes/No questions (no false positive)")
    else:
        print("❌ CAPTCHA detection incorrectly flagged legitimate questions as CAPTCHA")
    
    # Test with actual CAPTCHA content
    captcha_html = """
    <html>
    <body>
        <form>
            <div class="g-recaptcha" data-sitekey="test-key"></div>
            <p>Please verify you are not a robot</p>
            <iframe src="https://www.google.com/recaptcha/api2/anchor"></iframe>
        </form>
    </body>
    </html>
    """
    
    await browser_engine.current_page.set_content(captcha_html)
    
    # Test CAPTCHA detection - should return False (CAPTCHA detected)
    captcha_detected = await browser_engine.handle_captcha_detection()
    
    if not captcha_detected:
        print("✅ CAPTCHA detection correctly identified actual CAPTCHA")
    else:
        print("❌ CAPTCHA detection failed to identify actual CAPTCHA")
    
    # Clean up
    await browser_engine.close_browser()
    
    print("\n🎯 CAPTCHA detection test completed!")

if __name__ == "__main__":
    asyncio.run(test_captcha_detection())