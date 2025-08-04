#!/usr/bin/env python3
"""
Test script to verify Yes/No question handling.
"""

import asyncio
from src.ai.form_analyzer import AIFormAnalyzer, FormAnalysis, FormField
from src.resume.models import ResumeData
from src.utils.config_manager import ConfigManager

async def test_yes_no_questions():
    """Test the Yes/No question handling logic."""
    
    # Load configuration
    config_manager = ConfigManager()
    config = config_manager.load_config()
    
    # Initialize AI analyzer
    ai_analyzer = AIFormAnalyzer(config.ai.gemini_api_key)
    
    print("✅ AI analyzer initialized successfully")
    
    # Create mock form analysis with Yes/No questions
    form_fields = [
        FormField(
            element_id="visa_sponsorship",
            field_type="radio",
            label="Would you need visa sponsorship to work in the US?",
            required=True,
            options=["Yes", "No"]
        ),
        FormField(
            element_id="work_authorization",
            field_type="radio", 
            label="Are you legally authorized to work in the United States?",
            required=True,
            options=["Yes", "No"]
        ),
        FormField(
            element_id="willing_relocate",
            field_type="radio",
            label="Are you willing to relocate for this position?",
            required=False,
            options=["Yes", "No"]
        ),
        FormField(
            element_id="background_check",
            field_type="checkbox",
            label="I consent to a background check",
            required=True
        )
    ]
    
    form_analysis = FormAnalysis(
        fields=form_fields,
        form_type="job_application",
        confidence=0.9
    )
    
    # Create mock resume data
    resume_data = ResumeData(
        personal_info={
            "full_name": "John Doe",
            "email": "john.doe@example.com",
            "phone": "555-123-4567"
        },
        work_experience=[],
        education=[],
        skills=[],
        resume_file_path="resume.pdf"
    )
    
    # Test response generation with configured question responses
    question_responses = config.automation.question_responses
    
    print(f"📋 Testing with configured responses:")
    print(f"   - Visa sponsorship: {question_responses.visa_sponsorship_required}")
    print(f"   - Work authorization: {question_responses.legally_authorized_to_work}")
    print(f"   - Willing to relocate: {question_responses.willing_to_relocate}")
    print(f"   - Background check: {question_responses.background_check_consent}")
    
    try:
        # Generate field responses
        field_responses = ai_analyzer.generate_field_responses(
            form_analysis, 
            resume_data, 
            question_responses
        )
        
        print("\n🎯 Generated responses:")
        for field_id, response in field_responses.items():
            field = next((f for f in form_fields if f.element_id == field_id), None)
            if field:
                print(f"   - {field.label}: {response}")
        
        # Verify responses match configuration
        expected_responses = {
            "visa_sponsorship": question_responses.visa_sponsorship_required,
            "work_authorization": question_responses.legally_authorized_to_work,
            "willing_relocate": question_responses.willing_to_relocate,
            "background_check": question_responses.background_check_consent
        }
        
        all_correct = True
        for field_id, expected in expected_responses.items():
            if field_id in field_responses:
                actual = field_responses[field_id]
                # Handle boolean responses for checkboxes
                if isinstance(actual, bool):
                    actual_str = "Yes" if actual else "No"
                else:
                    actual_str = str(actual)
                
                if actual_str.lower() != expected.lower():
                    print(f"❌ Mismatch for {field_id}: expected '{expected}', got '{actual_str}'")
                    all_correct = False
                else:
                    print(f"✅ Correct response for {field_id}: '{actual_str}'")
            else:
                print(f"❌ Missing response for {field_id}")
                all_correct = False
        
        if all_correct:
            print("\n🎉 All Yes/No questions handled correctly!")
        else:
            print("\n⚠️  Some responses were incorrect")
            
    except Exception as e:
        print(f"❌ Error generating responses: {e}")

if __name__ == "__main__":
    asyncio.run(test_yes_no_questions())