"""Main Application Controller for coordinating job application automation."""

import asyncio
import logging
import os
from typing import List, Dict, Any, Optional
from datetime import datetime

from src.sheets.manager import GoogleSheetsManager
from src.browser.automation_engine import BrowserAutomationEngine, BrowserConfig
from src.ai.form_analyzer import AIFormAnalyzer
from src.resume.manager import ResumeDataManager
from src.tracking.application_tracker import ApplicationTracker, JobApplication
from src.utils.error_handling import (
    handle_exceptions, retry_operation, ErrorContext,
    AuthenticationError, DataLoadError, NetworkError
)
from src.utils.logging_config import setup_logging, get_logger, create_session_log_file
from src.utils.config_manager import ConfigManager

logger = get_logger(__name__)

class MainApplicationController:
    """Orchestrates the entire job application automation process."""
    
    def __init__(self, config: Dict[str, Any] = None):
        """Initialize the Main Application Controller.
        
        Args:
            config: Configuration dictionary with system settings
        """
        # Initialize configuration manager
        self.config_manager = ConfigManager()
        if config:
            # Use provided config directly (it's already a dict from main.py)
            self.config = config
        else:
            # Load default config
            self.config = self._load_default_config()
        
        self.sheets_manager = None
        self.browser_engine = None
        self.ai_analyzer = None
        self.resume_manager = None
        self.application_tracker = None
        
        # Session tracking
        self.session_start_time = datetime.now()
        self.session_log_file = create_session_log_file()
        
        # Setup logging
        setup_logging(
            log_level=self.config.get('log_level', 'INFO'),
            log_file=self.session_log_file
        )
        
        logger.info("Main Application Controller initialized")
    
    async def run_automation(self) -> Dict[str, Any]:
        """Main entry point that coordinates all components.
        
        Returns:
            Dict[str, Any]: Summary of automation results
        """
        logger.info("Starting job application automation")
        
        try:
            # Initialize all components
            if not await self._initialize_components():
                raise RuntimeError("Failed to initialize components")
            
            # Read job URLs from Google Sheets
            job_urls = self._get_job_urls()
            if not job_urls:
                logger.warning("No job URLs found to process")
                return self._create_empty_summary()
            
            logger.info(f"Found {len(job_urls)} job URLs to process")
            
            # Process each job application
            results = await self.process_job_urls(job_urls)
            
            # Generate final summary
            summary = self.application_tracker.generate_summary_report()
            
            logger.info("Job application automation completed")
            return summary
            
        except Exception as e:
            logger.error(f"Automation failed: {e}", exc_info=True)
            raise
        finally:
            await self._cleanup_resources()
    
    async def process_job_urls(self, job_urls: List[str]) -> List[Dict[str, Any]]:
        """Iterate through job URLs and process each application.
        
        Args:
            job_urls: List of job application URLs
            
        Returns:
            List[Dict[str, Any]]: Results for each application
        """
        results = []
        
        for i, url in enumerate(job_urls, 1):
            logger.info(f"Processing application {i}/{len(job_urls)}: {url}")
            
            # Start tracking this application
            application = self.application_tracker.log_application_start(url)
            
            try:
                # Process single application with retry logic
                result = await retry_operation(
                    lambda: self._process_single_application(url, application),
                    max_retries=self.config.get('max_retries', 2),
                    delay=self.config.get('retry_delay', 5.0),
                    logger=logger
                )
                
                results.append(result)
                
                # Add delay between applications to avoid rate limiting
                if i < len(job_urls):
                    delay = self.config.get('application_delay', 10)
                    logger.info(f"Waiting {delay} seconds before next application...")
                    await asyncio.sleep(delay)
                    
                    # Additional delay for page cleanup
                    await asyncio.sleep(2)
                
            except Exception as e:
                logger.error(f"Failed to process application {url}: {e}")
                
                # Log the failure
                self.application_tracker.log_application_failure(
                    application,
                    error_message=str(e),
                    screenshot_path=await self._capture_error_screenshot(url)
                )
                
                results.append({
                    'url': url,
                    'success': False,
                    'error': str(e)
                })
                
                # Continue with next application
                continue
        
        return results
    
    async def _process_single_application(self, url: str, 
                                        application: JobApplication) -> Dict[str, Any]:
        """Process a single job application.
        
        Args:
            url: Job application URL
            application: Application tracking record
            
        Returns:
            Dict[str, Any]: Application result
        """
        with ErrorContext(f"Processing application: {url}", logger):
            # Navigate to the job application page
            if not await self.browser_engine.navigate_to_url(url):
                raise NetworkError(f"Failed to navigate to {url}")
            
            # Find and analyze the application form
            form_analysis = await self.browser_engine.find_application_form(url)
            if not form_analysis:
                raise DataLoadError("No job application form found on page")
            
            # Extract company and position info from page
            company_name, position_title = await self._extract_job_info()
            
            # Fill form fields using AI and resume data
            fields_filled, failed_fields = await self.browser_engine.fill_form_fields(
                form_analysis, 
                self.resume_manager.resume_data,
                self.config.get('automation', {}).get('question_responses')
            )
            
            if failed_fields:
                logger.warning(f"Failed to fill {len(failed_fields)} fields: {failed_fields}")
            
            # Handle CAPTCHA if present
            if not await self.browser_engine.handle_captcha_detection():
                application.manual_intervention_required = True
                logger.warning("CAPTCHA detected - manual intervention may be required")
            
            # Submit the application
            if not await self.browser_engine.submit_application():
                raise RuntimeError("Failed to submit job application")
            
            # Log successful application
            self.application_tracker.log_application_success(
                application,
                company_name=company_name,
                position_title=position_title,
                fields_filled=fields_filled
            )
            
            logger.info(f"Successfully submitted application to {company_name}")
            
            return {
                'url': url,
                'success': True,
                'company_name': company_name,
                'position_title': position_title,
                'fields_filled': fields_filled
            }
    
    def handle_errors(self, error: Exception, context: str = "") -> None:
        """Centralized error handling and recovery.
        
        Args:
            error: Exception that occurred
            context: Additional context information
        """
        error_msg = f"Error in {context}: {str(error)}" if context else str(error)
        logger.error(error_msg, exc_info=True)
        
        # Determine error type and recovery strategy
        if isinstance(error, AuthenticationError):
            logger.error("Authentication failed - check credentials")
        elif isinstance(error, NetworkError):
            logger.error("Network error - check internet connection")
        elif isinstance(error, DataLoadError):
            logger.error("Data loading error - check configuration files")
        else:
            logger.error("Unexpected error occurred")
    
    async def _initialize_components(self) -> bool:
        """Initialize all system components.
        
        Returns:
            bool: True if all components initialized successfully
        """
        logger.info("Initializing system components")
        
        try:
            # Initialize Google Sheets Manager
            self.sheets_manager = GoogleSheetsManager(
                service_account_file=self.config.get('service_account_file', 'new.json')
            )
            
            if not self.sheets_manager.authenticate():
                raise AuthenticationError("Failed to authenticate with Google Sheets")
            
            # Initialize Resume Manager
            self.resume_manager = ResumeDataManager(
                config_file=self.config.get('resume_config_file', 'resume_config.json')
            )
            
            if not self.resume_manager.load_resume_data():
                raise DataLoadError("Failed to load resume data")
            
            # Initialize AI Form Analyzer
            self.ai_analyzer = AIFormAnalyzer(
                api_key=self.config.get('openrouter_api_key', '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'),
                model_name=self.config.get('model_name', 'z-ai/glm-4.5-air:free')
            )
            
            # Initialize Browser Automation Engine
            browser_config = BrowserConfig(
                headless=self.config.get('headless_browser', False),
                timeout=self.config.get('browser_timeout', 30000),
                slow_mo=self.config.get('browser_slow_mo', 100)
            )
            
            self.browser_engine = BrowserAutomationEngine(
                ai_analyzer=self.ai_analyzer,
                config=browser_config
            )
            
            if not await self.browser_engine.initialize_browser():
                raise RuntimeError("Failed to initialize browser")
            
            # Initialize Application Tracker
            self.application_tracker = ApplicationTracker(
                sheets_manager=self.sheets_manager,
                session_log_file=self.session_log_file
            )
            
            logger.info("All components initialized successfully")
            return True
            
        except Exception as e:
            logger.error(f"Component initialization failed: {e}")
            return False
    
    def _get_job_urls(self) -> List[str]:
        """Read job URLs from Google Sheets.
        
        Returns:
            List[str]: List of job URLs
        """
        try:
            urls = self.sheets_manager.read_job_urls()
            
            # Filter out already processed URLs if configured
            if self.config.get('skip_processed_urls', False):
                processed_urls = self._get_processed_urls()
                urls = [url for url in urls if url not in processed_urls]
                logger.info(f"Filtered out {len(processed_urls)} already processed URLs")
            
            return urls
            
        except Exception as e:
            logger.error(f"Failed to read job URLs: {e}")
            return []
    
    def _get_processed_urls(self) -> List[str]:
        """Get list of already processed URLs from tracking sheet.
        
        Returns:
            List[str]: List of processed URLs
        """
        try:
            tracking_data = self.sheets_manager.get_sheet_data(
                self.sheets_manager.TRACKING_SHEET_ID,
                "A:A"
            )
            
            # Skip header row and extract URLs
            return [row[0] for row in tracking_data[1:] if row]
            
        except Exception as e:
            logger.error(f"Failed to get processed URLs: {e}")
            return []
    
    async def _extract_job_info(self) -> tuple[str, str]:
        """Extract company name and position title from current page.
        
        Returns:
            tuple[str, str]: Company name and position title
        """
        try:
            # Extract job information from the page using real browser
            page = self.browser_engine.current_page
            
            # Try to find company name
            company_name = "Unknown Company"
            company_selectors = [
                'h1', 'h2', 'h3',
                '[data-testid*="company"]',
                '[class*="company"]',
                '.company-name',
                '.employer'
            ]
            
            for selector in company_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        text = await element.inner_text()
                        if text and len(text.strip()) > 0:
                            company_name = text.strip()[:100]
                            break
                except:
                    continue
            
            # Try to find position title
            position_title = "Unknown Position"
            position_selectors = [
                'h1', 'h2',
                '[data-testid*="title"]',
                '[data-testid*="job"]',
                '[class*="job-title"]',
                '[class*="position"]',
                '.job-title',
                '.position-title'
            ]
            
            for selector in position_selectors:
                try:
                    element = await page.query_selector(selector)
                    if element:
                        text = await element.inner_text()
                        if text and len(text.strip()) > 0 and text.strip() != company_name:
                            position_title = text.strip()[:100]
                            break
                except:
                    continue
            
            logger.info(f"Extracted job info - Company: {company_name}, Position: {position_title}")
            return company_name, position_title
            
        except Exception as e:
            logger.error(f"Failed to extract job info: {e}")
            return "Unknown Company", "Unknown Position"
    
    async def _capture_error_screenshot(self, url: str) -> str:
        """Capture screenshot when an error occurs.
        
        Args:
            url: URL where error occurred
            
        Returns:
            str: Path to screenshot file
        """
        try:
            if self.browser_engine:
                return await self.browser_engine.take_screenshot(f"error_{hash(url)}")
            return ""
        except Exception as e:
            logger.error(f"Failed to capture error screenshot: {e}")
            return ""
    
    async def _cleanup_resources(self) -> None:
        """Clean up resources and close connections."""
        logger.info("Cleaning up resources")
        
        try:
            if self.browser_engine:
                await self.browser_engine.close_browser()
        except Exception as e:
            logger.error(f"Error during cleanup: {e}")
    
    def _create_empty_summary(self) -> Dict[str, Any]:
        """Create empty summary when no applications are processed.
        
        Returns:
            Dict[str, Any]: Empty summary
        """
        return {
            "session_start": self.session_start_time.isoformat(),
            "session_end": datetime.now().isoformat(),
            "total_applications": 0,
            "successful_applications": 0,
            "failed_applications": 0,
            "pending_applications": 0,
            "success_rate": 0.0,
            "applications": []
        }
    
    def _load_default_config(self) -> Dict[str, Any]:
        """Load default configuration settings.
        
        Returns:
            Dict[str, Any]: Default configuration
        """
        return {
            'log_level': 'INFO',
            'service_account_file': 'new.json',
            'resume_config_file': 'resume_config.json',
            'gemini_api_key': 'AIzaSyCmzKR1lhC7eL0mOCLOl_nZrT7CTcbZBYE',
            'gemini_model': 'gemini-2.0-flash-exp',
            'headless_browser': False,
            'browser_timeout': 30000,
            'browser_slow_mo': 100,
            'max_retries': 2,
            'retry_delay': 5.0,
            'application_delay': 10,
            'skip_processed_urls': True
        }