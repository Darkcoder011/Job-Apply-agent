#!/usr/bin/env python3
"""
Test script to run the system and capture CAPTCHA detection behavior.
"""

import asyncio
import sys
from src.main_controller import MainApplicationController
from src.utils.config_manager import ConfigManager

async def test_live_captcha():
    """Test the system with live job applications to see CAPTCHA detection."""
    
    try:
        # Load configuration
        config_manager = ConfigManager()
        config = config_manager.load_config()
        
        print("Configuration loaded successfully")
        print(f"Browser Mode: {'Headless' if config.browser.headless else 'Visible'}")
        
        # Initialize main controller
        controller = MainApplicationController(config_manager.get_flat_config())
        
        # Initialize components
        if not await controller._initialize_components():
            print("Failed to initialize components")
            return
        
        print("Components initialized successfully")
        
        # Get job URLs (limit to 1 for testing)
        job_urls = controller.sheets_manager.read_job_urls()
        if not job_urls:
            print("No job URLs found")
            return
        
        # Test with just the first URL
        test_url = job_urls[0]
        print(f"Testing with URL: {test_url}")
        
        # Create application tracking
        application = controller.application_tracker.log_application_start(test_url)
        
        # Navigate to the page
        if not await controller.browser_engine.navigate_to_url(test_url):
            print(f"Failed to navigate to {test_url}")
            return
        
        print("Navigation successful")
        
        # Find application form
        form_analysis = await controller.browser_engine.find_application_form(test_url)
        if not form_analysis:
            print("No application form found")
            return
        
        print(f"Found form with {len(form_analysis.fields)} fields")
        
        # Fill form fields
        fields_filled, failed_fields = await controller.browser_engine.fill_form_fields(
            form_analysis, 
            controller.resume_manager.resume_data,
            config.automation.question_responses
        )
        
        print(f"Filled {fields_filled} fields, {len(failed_fields)} failed")
        if failed_fields:
            print(f"Failed fields: {failed_fields}")
        
        # Test CAPTCHA detection
        print("\n--- CAPTCHA DETECTION TEST ---")
        no_captcha = await controller.browser_engine.handle_captcha_detection()
        
        if no_captcha:
            print("RESULT: No CAPTCHA detected")
        else:
            print("RESULT: CAPTCHA detected - manual intervention required")
        
        # Take a screenshot for debugging
        screenshot_path = await controller.browser_engine.take_screenshot("captcha_test")
        print(f"Screenshot saved: {screenshot_path}")
        
        # Clean up
        await controller.browser_engine.close_browser()
        
    except Exception as e:
        print(f"Error during test: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_live_captcha())