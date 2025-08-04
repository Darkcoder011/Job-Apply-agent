"""
Demo script showing AI-powered browser automation for job applications.
"""

import asyncio
import os
from src.ai.form_analyzer import AIFormAnalyzer
from src.browser.automation_engine import BrowserAutomationEngine, BrowserConfig
from src.resume.models import ResumeData

async def demo_ai_browser_automation():
    """Demonstrate AI-powered browser automation capabilities."""
    
    # Sample resume data
    resume_data = ResumeData(
        personal_info={
            "name": "John Doe",
            "email": "john.doe@email.com",
            "phone": "+1-555-0123",
            "address": "123 Main St, City, State 12345",
            "linkedin": "https://linkedin.com/in/johndoe"
        },
        work_experience=[
            {
                "company": "Tech Corp",
                "position": "Senior Software Engineer",
                "duration": "2020-2023",
                "description": "Led development of web applications using Python, React, and AWS"
            },
            {
                "company": "StartupXYZ",
                "position": "Full Stack Developer",
                "duration": "2018-2020",
                "description": "Built scalable web applications and APIs using modern technologies"
            }
        ],
        education=[
            {
                "institution": "University of Technology",
                "degree": "Bachelor of Computer Science",
                "year": "2018"
            }
        ],
        skills=["Python", "JavaScript", "React", "AWS", "Docker", "SQL"],
        resume_file_path="./resume.pdf"
    )
    
    # Initialize AI form analyzer
    api_key = os.getenv("GEMINI_API_KEY", "your-api-key-here")
    ai_analyzer = AIFormAnalyzer(api_key)
    
    # Configure browser for demo (headless=False to see the automation)
    browser_config = BrowserConfig(
        headless=False,  # Set to True for production
        viewport_width=1280,
        viewport_height=720,
        timeout=30000
    )
    
    # Initialize browser automation engine
    browser_engine = BrowserAutomationEngine(ai_analyzer, browser_config)
    
    try:
        print("🚀 Starting AI-powered browser automation demo...")
        
        # Initialize browser
        print("📱 Initializing browser...")
        if not await browser_engine.initialize_browser():
            print("❌ Failed to initialize browser")
            return
        
        # Demo URL (replace with actual job application URL)
        demo_url = "https://example.com/careers/apply"
        print(f"🌐 Navigating to: {demo_url}")
        
        # Navigate to job application page
        if not await browser_engine.navigate_to_url(demo_url):
            print("❌ Failed to navigate to URL")
            return
        
        print("🔍 Searching for job application form...")
        
        # Find and analyze application form
        form_analysis = await browser_engine.find_application_form(demo_url)
        
        if not form_analysis:
            print("❌ No job application form found")
            return
        
        print(f"✅ Found form with {len(form_analysis.fields)} fields")
        print(f"📊 Form type: {form_analysis.form_type}")
        print(f"🎯 Confidence: {form_analysis.confidence:.2f}")
        
        # Display detected fields
        print("\n📝 Detected form fields:")
        for i, field in enumerate(form_analysis.fields, 1):
            required_marker = "🔴" if field.required else "⚪"
            print(f"  {i}. {required_marker} {field.label} ({field.field_type})")
        
        print("\n🤖 Filling form fields with AI-generated responses...")
        
        # Fill form fields
        fields_filled, failed_fields = await browser_engine.fill_form_fields(
            form_analysis, resume_data
        )
        
        print(f"✅ Successfully filled {fields_filled} fields")
        if failed_fields:
            print(f"⚠️  Failed to fill {len(failed_fields)} fields: {failed_fields}")
        
        # Handle file uploads
        file_fields = [f for f in form_analysis.fields if f.field_type == 'file']
        if file_fields:
            print(f"\n📎 Handling {len(file_fields)} file upload(s)...")
            upload_results = await browser_engine.handle_file_uploads(
                file_fields, resume_data.resume_file_path
            )
            
            for field_id, success in upload_results.items():
                status = "✅" if success else "❌"
                print(f"  {status} {field_id}")
        
        # Check for CAPTCHA
        print("\n🔒 Checking for CAPTCHA challenges...")
        if not await browser_engine.handle_captcha_detection():
            print("⚠️  CAPTCHA detected - manual intervention required")
            input("Press Enter after completing CAPTCHA...")
        
        # Take screenshot before submission
        print("📸 Taking screenshot before submission...")
        screenshot_path = await browser_engine.take_screenshot("before_submission")
        print(f"📷 Screenshot saved: {screenshot_path}")
        
        # Submit application (commented out for demo safety)
        print("\n🚀 Ready to submit application...")
        print("⚠️  Submission disabled for demo - uncomment to enable")
        
        # Uncomment the following lines to actually submit:
        # print("📤 Submitting job application...")
        # success = await browser_engine.submit_application()
        # if success:
        #     print("🎉 Application submitted successfully!")
        # else:
        #     print("❌ Application submission failed")
        
        print("\n✨ Demo completed successfully!")
        
    except Exception as e:
        print(f"❌ Demo failed with error: {e}")
        
    finally:
        # Clean up
        print("🧹 Cleaning up browser resources...")
        await browser_engine.close_browser()

def main():
    """Main entry point for the demo."""
    print("🤖 AI-Powered Job Application Automation Demo")
    print("=" * 50)
    
    # Check for required environment variables
    if not os.getenv("GEMINI_API_KEY"):
        print("⚠️  Warning: GEMINI_API_KEY environment variable not set")
        print("   Set it with: export GEMINI_API_KEY=your-api-key")
    
    # Run the async demo
    asyncio.run(demo_ai_browser_automation())

if __name__ == "__main__":
    main()