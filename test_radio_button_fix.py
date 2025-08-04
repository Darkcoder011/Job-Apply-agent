#!/usr/bin/env python3
"""
Test script to verify radio button handling improvements.
"""

import asyncio
import logging
from src.main_controller import MainApplicationController
from src.utils.config_manager import ConfigManager

# Configure logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

async def test_radio_button_handling():
    """Test the improved radio button handling."""
    
    # Load configuration
    config = ConfigManager()
    print("Configuration loaded successfully")
    print("Browser Mode: Visible")
    
    # Initialize the main controller
    controller = MainApplicationController(config)
    await controller.initialize()
    print("Components initialized successfully")
    
    # Test URLs that have different types of radio buttons
    test_urls = [
        "https://jobs.ashbyhq.com/offdeal/3f29a3f6-b336-459b-aee0-6975f7e2af24",  # The one that was failing
        "https://jobs.ashbyhq.com/valthos/ace82983-1564-47d0-a328-74c3bd9d03c8"   # The one that was working
    ]
    
    for i, url in enumerate(test_urls, 1):
        print(f"\n--- Testing URL {i}/{len(test_urls)} ---")
        print(f"URL: {url}")
        
        try:
            # Navigate to the job page
            success = await controller.automation_engine.navigate_to_job(url)
            if not success:
                print(f"❌ Failed to navigate to {url}")
                continue
            
            print("Navigation successful")
            
            # Find and analyze the form
            form_analysis = await controller.automation_engine.find_and_analyze_form(url)
            if not form_analysis:
                print("❌ No form found")
                continue
            
            print(f"Found form with {len(form_analysis.fields)} fields")
            
            # Fill the form
            fields_filled, failed_fields = await controller.automation_engine.fill_form_fields(form_analysis)
            print(f"Filled {fields_filled} fields, {len(failed_fields)} failed")
            
            if failed_fields:
                print(f"Failed fields: {failed_fields}")
            else:
                print("✅ All fields filled successfully!")
            
            # Test CAPTCHA detection
            print("\n--- CAPTCHA DETECTION TEST ---")
            captcha_detected = await controller.automation_engine.detect_captcha()
            print(f"RESULT: {'CAPTCHA detected' if captcha_detected else 'No CAPTCHA detected'}")
            
            # Take a screenshot for verification
            screenshot_path = await controller.automation_engine.take_screenshot(f"radio_test_{i}")
            print(f"Screenshot saved: {screenshot_path}")
            
        except Exception as e:
            print(f"❌ Error testing {url}: {e}")
            logger.exception(f"Error in test for {url}")
    
    # Clean up
    await controller.cleanup()
    print("\n✅ Test completed successfully!")

if __name__ == "__main__":
    asyncio.run(test_radio_button_handling())