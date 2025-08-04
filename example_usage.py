#!/usr/bin/env python3
"""
Example usage of the job application automation core infrastructure.

This script demonstrates how to use the GoogleSheetsManager and ResumeDataManager
classes that were implemented in Task 1.
"""

import logging
from src.utils.logging_config import setup_logging, create_session_log_file
from src.sheets.manager import GoogleSheetsManager
from src.resume.manager import ResumeDataManager
from src.utils.error_handling import ErrorContext, safe_execute


def main():
    """Main function demonstrating the core infrastructure."""
    
    # Set up logging
    log_file = create_session_log_file()
    logger = setup_logging(log_level="INFO", log_file=log_file)
    
    logger.info("Starting job application automation core infrastructure demo")
    
    # Initialize managers
    sheets_manager = GoogleSheetsManager()
    resume_manager = ResumeDataManager()
    
    # Demonstrate Google Sheets Manager
    with ErrorContext("Google Sheets authentication", logger):
        if sheets_manager.authenticate():
            logger.info("Successfully authenticated with Google Sheets")
            
            # Try to read job URLs (this will fail without proper credentials)
            job_urls = safe_execute(
                sheets_manager.read_job_urls,
                logger=logger,
                error_message="Failed to read job URLs",
                default_return=[]
            )
            
            if job_urls:
                logger.info(f"Found {len(job_urls)} job URLs")
                for i, url in enumerate(job_urls[:3], 1):  # Show first 3
                    logger.info(f"  {i}. {url}")
            else:
                logger.info("No job URLs found or authentication failed")
        else:
            logger.error("Failed to authenticate with Google Sheets")
    
    # Demonstrate Resume Data Manager
    with ErrorContext("Resume data loading", logger):
        if resume_manager.load_resume_data():
            logger.info("Successfully loaded resume data")
            
            # Extract personal information
            personal_info = resume_manager.extract_personal_info()
            logger.info(f"Personal info: {personal_info}")
            
            # Get work experience
            experience = resume_manager.get_work_experience()
            logger.info(f"Work experience entries: {len(experience)}")
            
            # Get education
            education = resume_manager.get_education_info()
            logger.info(f"Education entries: {len(education)}")
            
            # Get skills
            skills = resume_manager.get_skills_list()
            logger.info(f"Skills: {skills}")
            
            # Demonstrate field mapping
            test_fields = ["name", "email", "phone", "skills", "unknown_field"]
            logger.info("Field mapping examples:")
            for field in test_fields:
                mapped_value = resume_manager.map_to_field(field)
                logger.info(f"  {field} -> {mapped_value}")
                
        else:
            logger.warning("Failed to load resume data - this is expected if resume_config.json doesn't exist")
            logger.info("A sample configuration file should have been created")
    
    # Demonstrate error handling
    with ErrorContext("Error handling demo", logger):
        # This will demonstrate error handling
        def failing_function():
            raise ValueError("This is a test error")
        
        result = safe_execute(
            failing_function,
            logger=logger,
            error_message="Demonstrating error handling",
            default_return="Error handled gracefully"
        )
        
        logger.info(f"Error handling result: {result}")
    
    logger.info("Core infrastructure demo completed")
    logger.info(f"Full logs available at: {log_file}")


if __name__ == "__main__":
    main()