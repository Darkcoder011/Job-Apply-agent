#!/usr/bin/env python3
"""
Test script to verify the specific radio button fix.
"""

import asyncio
import sys
from src.main_controller import MainApplicationController
from src.utils.config_manager import ConfigManager

async def test_specific_radio_fix():
    """Test the specific URL that was failing with radio buttons."""
    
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
        
        # Test the specific URL that was failing
        test_url = "https://jobs.ashbyhq.com/offdeal/3f29a3f6-b336-459b-aee0-6975f7e2af24"
        print(f"Testing with URL: {test_url}")
        
        # Process this specific application
        success = await controller._process_single_application(test_url)
        
        if success:
            print("✅ Application processed successfully!")
        else:
            print("❌ Application processing failed")
        
        # Clean up
        await controller.cleanup()
        
    except Exception as e:
        print(f"Error: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    asyncio.run(test_specific_radio_fix())