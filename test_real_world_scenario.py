#!/usr/bin/env python3
"""
Test script to simulate the real-world scenario from the logs.
"""

import asyncio
from src.browser.automation_engine import BrowserAutomationEngine
from src.ai.form_analyzer import AIFormAnalyzer
from src.utils.config_manager import ConfigManager

async def test_real_world_scenario():
    """Test the scenario that was causing false CAPTCHA detection."""
    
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
    
    # Simulate the HTML that was causing issues (based on the logs)
    problematic_html = """
    <html>
    <body>
        <form>
            <!-- Regular form fields -->
            <input type="text" id="_systemfield_name" placeholder="Full Name">
            <input type="email" id="_systemfield_email" placeholder="Email">
            
            <!-- Yes/No radio buttons with complex IDs (like in the logs) -->
            <div>
                <label>Would you need visa sponsorship to work in the US?</label>
                <input type="radio" name="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae" 
                       id="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-0" 
                       value="No">
                <label for="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-0">No</label>
                
                <input type="radio" name="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae" 
                       id="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-1" 
                       value="Yes">
                <label for="2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-1">Yes</label>
            </div>
            
            <!-- Hidden reCAPTCHA elements (not interactive) -->
            <div class="recaptcha-hidden" style="display: none;">
                <input type="hidden" name="g-recaptcha-response" value="">
            </div>
            
            <!-- Some styling elements that might contain "recaptcha" in class names -->
            <div class="form-recaptcha-container" style="display: none;"></div>
        </form>
    </body>
    </html>
    """
    
    # Set the problematic HTML
    await browser_engine.current_page.set_content(problematic_html)
    
    print("📋 Testing with problematic HTML that was causing false CAPTCHA detection...")
    
    # Test CAPTCHA detection - should return True (no interactive CAPTCHA)
    no_captcha_detected = await browser_engine.handle_captcha_detection()
    
    if no_captcha_detected:
        print("✅ CAPTCHA detection correctly identified NO interactive CAPTCHA (fixed false positive)")
    else:
        print("❌ CAPTCHA detection still incorrectly flagging non-interactive elements as CAPTCHA")
    
    # Test if CAPTCHA fields are properly skipped
    test_field_id = "g-recaptcha-response"
    is_captcha_field = browser_engine._is_captcha_field(test_field_id)
    
    if is_captcha_field:
        print(f"✅ Correctly identified '{test_field_id}' as a CAPTCHA field to skip")
    else:
        print(f"❌ Failed to identify '{test_field_id}' as a CAPTCHA field")
    
    # Test radio button handling with complex IDs
    print("\n🎯 Testing radio button handling with complex IDs...")
    
    # Simulate clicking the "Yes" radio button
    complex_field_id = "2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-1"
    
    try:
        # Try to find and click the radio button using attribute selector
        radio_element = await browser_engine.current_page.query_selector(f"input[id='{complex_field_id}']")
        if radio_element:
            await radio_element.click()
            print(f"✅ Successfully found and clicked radio button with complex ID")
        else:
            print(f"❌ Could not find radio button with complex ID")
    except Exception as e:
        print(f"❌ Error handling radio button: {e}")
    
    # Clean up
    await browser_engine.close_browser()
    
    print("\n🎉 Real-world scenario test completed!")

if __name__ == "__main__":
    asyncio.run(test_real_world_scenario())