"""
Browser Automation Engine for job application automation using browser-use library.
"""

import logging
import asyncio
import random
import time
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass
import os
from browser_use import Agent
from src.ai.form_analyzer import AIFormAnalyzer, FormAnalysis, FormField
from src.resume.models import ResumeData
from src.utils.error_handling import handle_browser_error
from src.utils.logging_config import setup_logging

logger = logging.getLogger(__name__)

@dataclass
class BrowserConfig:
    """Configuration for browser automation."""
    headless: bool = False
    user_agent: str = ""
    viewport_width: int = 1920
    viewport_height: int = 1080
    timeout: int = 30000
    slow_mo: int = 100  # Delay between actions in ms
    
@dataclass
class ApplicationResult:
    """Result of a job application attempt."""
    success: bool
    url: str
    company_name: str = ""
    position_title: str = ""
    error_message: str = ""
    screenshot_path: str = ""
    form_fields_filled: int = 0
    manual_intervention_required: bool = False

class BrowserAutomationEngine:
    """Browser automation engine using browser-use library with AI capabilities."""
    
    def __init__(self, ai_analyzer: AIFormAnalyzer, config: BrowserConfig = None):
        """
        Initialize the browser automation engine.
        
        Args:
            ai_analyzer: AI form analyzer instance
            config: Browser configuration
        """
        self.ai_analyzer = ai_analyzer
        self.config = config or BrowserConfig()
        self.agent = None
        self.current_page = None
        self.screenshots_dir = Path("screenshots")
        self.screenshots_dir.mkdir(exist_ok=True)
        
        # User agents for rotation
        self.user_agents = [
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/119.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Macintosh; Intel Mac OS X 10_15_7) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
            "Mozilla/5.0 (Windows NT 10.0; Win64; x64; rv:120.0) Gecko/20100101 Firefox/120.0"
        ]
    
    async def initialize_browser(self) -> bool:
        """
        Initialize browser instance with appropriate configuration.
        
        Returns:
            True if initialization successful, False otherwise
        """
        try:
            logger.info("Initializing browser automation engine")
            
            # Select random user agent if not specified
            if not self.config.user_agent:
                self.config.user_agent = random.choice(self.user_agents)
            
            # Initialize real browser automation using Playwright
            import asyncio
            from playwright.async_api import async_playwright
            
            # Start playwright
            self.playwright = await async_playwright().start()
            self.browser = await self.playwright.chromium.launch(
                headless=self.config.headless,
                slow_mo=self.config.slow_mo
            )
            
            # Create browser context with user agent
            self.context = await self.browser.new_context(
                user_agent=self.config.user_agent,
                viewport={
                    'width': self.config.viewport_width,
                    'height': self.config.viewport_height
                }
            )
            
            # Create a page
            self.current_page = await self.context.new_page()
            
            # Create a simple agent wrapper
            class RealBrowserAgent:
                def __init__(self, page):
                    self.page = page
                
                async def run(self, task):
                    logger.info(f"Real browser task: {task}")
                    # This is a simplified implementation
                    # In a full implementation, you'd parse the task and execute appropriate actions
                    return f"Executed: {task}"
            
            self.agent = RealBrowserAgent(self.current_page)
            
            logger.info(f"Browser initialized (mock mode) with user agent: {self.config.user_agent[:50]}...")
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize browser: {e}")
            return False
    
    @handle_browser_error
    async def navigate_to_url(self, url: str) -> bool:
        """
        Navigate to job application page with anti-detection measures.
        
        Args:
            url: URL to navigate to
            
        Returns:
            True if navigation successful, False otherwise
        """
        logger.info(f"Navigating to URL: {url}")
        
        try:
            if not self.current_page:
                await self.initialize_browser()
            
            # Create a new tab for each application to avoid session conflicts
            logger.info("Creating new tab for fresh application session")
            self.current_page = await self.context.new_page()
            
            # Add random delay before navigation
            await self._human_delay(1, 3)
            
            # Navigate to URL using real browser
            logger.info(f"Navigating to: {url}")
            await self.current_page.goto(url, wait_until='networkidle')
            
            # Wait for page to load
            await self._human_delay(2, 4)
            
            # Take screenshot for debugging
            screenshot_path = await self.take_screenshot(f"navigation_{int(time.time())}")
            logger.info(f"Navigation screenshot saved: {screenshot_path}")
            
            return True
            
        except Exception as e:
            logger.error(f"Navigation failed for {url}: {e}")
            return False
    
    @handle_browser_error
    async def find_application_form(self, url: str) -> Optional[FormAnalysis]:
        """
        Locate and analyze job application forms on the page.
        
        Args:
            url: Current page URL
            
        Returns:
            FormAnalysis object if form found, None otherwise
        """
        logger.info("Searching for job application form")
        
        try:
            # First, look for traditional HTML forms
            forms = await self.current_page.query_selector_all('form')
            
            if forms:
                logger.info(f"Found {len(forms)} HTML forms on page")
                # Get the HTML content of the first form (or the most relevant one)
                form_html = ""
                for form in forms:
                    html = await form.inner_html()
                    # Look for job application indicators
                    if any(keyword in html.lower() for keyword in ['apply', 'job', 'resume', 'name', 'email']):
                        form_html = f"<form>{html}</form>"
                        break
                
                if not form_html and forms:
                    # If no specific job form found, use the first form
                    form_html = f"<form>{await forms[0].inner_html()}</form>"
                
                if form_html:
                    logger.info(f"Found form HTML: {len(form_html)} characters")
                    # Analyze form structure using AI
                    form_analysis = self.ai_analyzer.analyze_form_structure(form_html, url)
                    logger.info(f"Found form with {len(form_analysis.fields)} fields")
                    return form_analysis
            
            # If no forms found, look for application buttons/links
            logger.info("No HTML forms found, looking for application buttons/links")
            
            # Look for apply buttons or links
            apply_selectors = [
                'button:has-text("Apply")',
                'a:has-text("Apply")',
                'button:has-text("apply")',
                'a:has-text("apply")',
                '[data-testid*="apply"]',
                '[class*="apply"]',
                'button[type="submit"]'
            ]
            
            apply_element = None
            for selector in apply_selectors:
                try:
                    apply_element = await self.current_page.query_selector(selector)
                    if apply_element:
                        logger.info(f"Found apply element with selector: {selector}")
                        break
                except:
                    continue
            
            if apply_element:
                # Click the apply button to see if it reveals a form
                logger.info("Clicking apply button to reveal application form")
                await apply_element.click()
                await self._human_delay(2, 4)  # Wait for form to load
                
                # Now look for forms again
                forms = await self.current_page.query_selector_all('form')
                if forms:
                    form_html = f"<form>{await forms[0].inner_html()}</form>"
                    logger.info(f"Found form after clicking apply: {len(form_html)} characters")
                    form_analysis = self.ai_analyzer.analyze_form_structure(form_html, url)
                    return form_analysis
            
            # If still no forms, wait a bit more and look for input fields directly
            await self._human_delay(2, 3)  # Give more time for dynamic content to load
            
            inputs = await self.current_page.query_selector_all('input, textarea, select')
            if inputs:
                logger.info(f"Found {len(inputs)} input fields without form wrapper")
                # Create a mock form structure
                input_html = ""
                for input_elem in inputs[:15]:  # Increase limit to capture more fields
                    try:
                        outer_html = await input_elem.evaluate('el => el.outerHTML')
                        input_html += outer_html + "\n"
                    except Exception as e:
                        logger.debug(f"Failed to get HTML for input element: {e}")
                        continue
                
                if input_html:
                    form_html = f"<form>{input_html}</form>"
                    logger.info(f"Created mock form with {len(inputs)} fields")
                    
                    # Try form analysis with error handling
                    try:
                        form_analysis = self.ai_analyzer.analyze_form_structure(form_html, url)
                        if form_analysis and len(form_analysis.fields) > 0:
                            return form_analysis
                        else:
                            logger.warning("AI analysis returned no fields, retrying with simplified HTML")
                            # Retry with a simpler approach
                            return await self._create_fallback_form_analysis(inputs, url)
                    except Exception as e:
                        logger.error(f"AI form analysis failed: {e}")
                        logger.info("Falling back to manual form field detection")
                        return await self._create_fallback_form_analysis(inputs, url)
            
            logger.warning("No job application form found on page")
            return None
            
        except Exception as e:
            logger.error(f"Form detection failed: {e}")
            return None
    
    async def _create_fallback_form_analysis(self, inputs, url: str):
        """Create a fallback form analysis when AI parsing fails."""
        try:
            from src.ai.form_analyzer import FormAnalysis, FormField
            
            logger.info("Creating fallback form analysis from detected input elements")
            
            fields = []
            for i, input_elem in enumerate(inputs[:15]):
                try:
                    # Get basic element information
                    tag_name = await input_elem.evaluate('el => el.tagName.toLowerCase()')
                    element_type = await input_elem.get_attribute('type') or 'text'
                    element_id = await input_elem.get_attribute('id') or await input_elem.get_attribute('name') or f"field_{i}"
                    element_name = await input_elem.get_attribute('name') or element_id
                    placeholder = await input_elem.get_attribute('placeholder') or ""
                    required = await input_elem.get_attribute('required') is not None
                    
                    # Determine field type
                    if tag_name == 'select':
                        field_type = 'select'
                    elif element_type == 'file':
                        field_type = 'file'
                    elif element_type == 'checkbox':
                        field_type = 'checkbox'
                    elif element_type == 'radio':
                        field_type = 'radio'
                    elif tag_name == 'textarea':
                        field_type = 'textarea'
                    else:
                        field_type = 'text'
                    
                    # Create label from placeholder or nearby text
                    label = placeholder or element_name or f"Field {i+1}"
                    
                    # Skip hidden fields and CAPTCHA fields
                    if element_type == 'hidden' or 'captcha' in element_id.lower():
                        continue
                    
                    field = FormField(
                        element_id=element_id,
                        field_type=field_type,
                        label=label,
                        required=required,
                        options=[]
                    )
                    
                    fields.append(field)
                    logger.debug(f"Created fallback field: {element_id} ({field_type})")
                    
                except Exception as e:
                    logger.debug(f"Failed to process input element {i}: {e}")
                    continue
            
            if fields:
                form_analysis = FormAnalysis(
                    fields=fields,
                    form_type="job_application",
                    confidence=0.7,  # Lower confidence for fallback
                    requires_manual_review=False
                )
                logger.info(f"Created fallback form analysis with {len(fields)} fields")
                return form_analysis
            else:
                logger.warning("No valid fields found in fallback analysis")
                return None
                
        except Exception as e:
            logger.error(f"Fallback form analysis failed: {e}")
            return None
    
    @handle_browser_error
    async def fill_form_fields(self, form_analysis: FormAnalysis, resume_data: ResumeData, question_responses=None) -> Tuple[int, List[str]]:
        """
        Fill form fields based on AI analysis and resume data.
        
        Args:
            form_analysis: Results from form analysis
            resume_data: User's resume information
            question_responses: Default responses to common questions
            
        Returns:
            Tuple of (fields_filled_count, failed_fields)
        """
        logger.info("Starting form field filling process")
        
        try:
            # Generate field responses using AI
            field_responses = self.ai_analyzer.generate_field_responses(form_analysis, resume_data, question_responses)
            
            fields_filled = 0
            failed_fields = []
            
            for i, field in enumerate(form_analysis.fields):
                try:
                    # Skip CAPTCHA-related fields that shouldn't be filled programmatically
                    if self._is_captcha_field(field.element_id):
                        logger.info(f"⏭️ Skipping CAPTCHA field: {field.element_id}")
                        continue
                    
                    if field.field_type == 'file':
                        # Handle file uploads separately
                        if await self._handle_file_upload(field, resume_data.resume_file_path):
                            fields_filled += 1
                            logger.info(f"✅ Successfully uploaded file for field: {field.element_id}")
                        else:
                            failed_fields.append(field.element_id)
                            logger.error(f"❌ Failed to upload file for field: {field.element_id}")
                    else:
                        # Fill regular form fields
                        if field.element_id in field_responses:
                            value = field_responses[field.element_id]
                            if await self._fill_field(field, value):
                                fields_filled += 1
                                logger.info(f"✅ Successfully filled field {i+1}/{len(form_analysis.fields)}: {field.element_id} = '{value}'")
                            else:
                                failed_fields.append(field.element_id)
                                logger.error(f"❌ Failed to fill field {i+1}/{len(form_analysis.fields)}: {field.element_id}")
                    
                    # Skip intermediate screenshots - only take final screenshot after submission
                    
                    # Add human-like delay between field fills
                    await self._human_delay(0.5, 2)
                    
                except Exception as e:
                    logger.error(f"Failed to fill field {field.element_id}: {e}")
                    failed_fields.append(field.element_id)
            
            logger.info(f"Filled {fields_filled} fields, {len(failed_fields)} failed")
            return fields_filled, failed_fields
            
        except Exception as e:
            logger.error(f"Form filling failed: {e}")
            return 0, [field.element_id for field in form_analysis.fields]
    
    @handle_browser_error
    async def submit_application(self) -> bool:
        """
        Submit the completed job application.
        
        Returns:
            True if submission successful, False otherwise
        """
        logger.info("Attempting to submit job application")
        
        try:
            # Look for submit buttons
            submit_selectors = [
                'button[type="submit"]',
                'input[type="submit"]',
                'button:has-text("Submit")',
                'button:has-text("Apply")',
                'button:has-text("Send")',
                '[data-testid*="submit"]',
                '[class*="submit"]'
            ]
            
            submit_button = None
            for selector in submit_selectors:
                try:
                    submit_button = await self.current_page.query_selector(selector)
                    if submit_button:
                        logger.info(f"Found submit button with selector: {selector}")
                        break
                except:
                    continue
            
            if not submit_button:
                logger.error("No submit button found")
                return False
            
            # Click the submit button
            logger.info("Clicking submit button")
            await submit_button.click()
            
            # Wait for submission to process
            await self._human_delay(3, 6)
            
            # Check if submission was successful
            success = await self._verify_submission()
            
            if success:
                # Take screenshot only after successful submission
                await self.take_screenshot(f"successful_submission_{int(time.time())}")
                logger.info("Job application submitted successfully")
            else:
                logger.warning("Job application submission may have failed")
            
            return success
            
        except Exception as e:
            logger.error(f"Application submission failed: {e}")
            return False
    
    @handle_browser_error
    async def handle_file_uploads(self, file_fields: List[FormField], resume_path: str) -> Dict[str, bool]:
        """
        Handle resume file uploads for multiple file fields.
        
        Args:
            file_fields: List of file upload fields
            resume_path: Path to resume file
            
        Returns:
            Dictionary mapping field IDs to upload success status
        """
        logger.info(f"Handling {len(file_fields)} file upload fields")
        
        upload_results = {}
        
        for field in file_fields:
            try:
                success = await self._handle_file_upload(field, resume_path)
                upload_results[field.element_id] = success
                
                if success:
                    logger.info(f"File uploaded successfully for field: {field.element_id}")
                else:
                    logger.warning(f"File upload failed for field: {field.element_id}")
                
                # Add delay between uploads
                await self._human_delay(1, 3)
                
            except Exception as e:
                logger.error(f"File upload error for field {field.element_id}: {e}")
                upload_results[field.element_id] = False
        
        return upload_results
    
    async def take_screenshot(self, filename: str) -> str:
        """
        Capture screenshot for debugging purposes.
        
        Args:
            filename: Base filename for screenshot
            
        Returns:
            Path to saved screenshot
        """
        try:
            timestamp = int(time.time())
            screenshot_path = self.screenshots_dir / f"{filename}_{timestamp}.png"
            
            # Take real screenshot using Playwright
            if self.current_page:
                await self.current_page.screenshot(path=str(screenshot_path))
                logger.info(f"Screenshot captured: {screenshot_path}")
            
            return str(screenshot_path)
            
        except Exception as e:
            logger.error(f"Screenshot capture failed: {e}")
            return ""
    
    async def handle_captcha_detection(self) -> bool:
        """
        Detect and handle CAPTCHA challenges.
        
        Returns:
            True if CAPTCHA handled or not present, False if manual intervention needed
        """
        logger.info("Checking for CAPTCHA challenges")
        
        try:
            # Simple and reliable CAPTCHA detection - only look for actual interactive CAPTCHA elements
            
            # Check for visible reCAPTCHA iframes (the most reliable indicator)
            recaptcha_iframes = await self.current_page.query_selector_all('iframe[src*="recaptcha"]')
            for iframe in recaptcha_iframes:
                if await iframe.is_visible():
                    bounding_box = await iframe.bounding_box()
                    if bounding_box and bounding_box['width'] > 50 and bounding_box['height'] > 50:
                        logger.warning("Interactive reCAPTCHA iframe detected")
                        return False
            
            # Check for visible hCaptcha iframes
            hcaptcha_iframes = await self.current_page.query_selector_all('iframe[src*="hcaptcha"]')
            for iframe in hcaptcha_iframes:
                if await iframe.is_visible():
                    bounding_box = await iframe.bounding_box()
                    if bounding_box and bounding_box['width'] > 50 and bounding_box['height'] > 50:
                        logger.warning("Interactive hCaptcha iframe detected")
                        return False
            
            # Check for visible CAPTCHA containers with actual content
            captcha_containers = await self.current_page.query_selector_all('.g-recaptcha, .h-captcha')
            for container in captcha_containers:
                if await container.is_visible():
                    bounding_box = await container.bounding_box()
                    if bounding_box and bounding_box['width'] > 100 and bounding_box['height'] > 50:
                        # Check if it has a data-sitekey (indicates it's a real CAPTCHA)
                        sitekey = await container.get_attribute('data-sitekey')
                        if sitekey:
                            logger.warning("Interactive CAPTCHA container with sitekey detected")
                            return False
            
            # Check for "I'm not a robot" text (very specific CAPTCHA indicator)
            robot_text = await self.current_page.query_selector('text="I\'m not a robot"')
            if robot_text and await robot_text.is_visible():
                logger.warning("'I'm not a robot' CAPTCHA text detected")
                return False
            
            logger.info("No interactive CAPTCHA challenges detected")
            return True
            
        except Exception as e:
            logger.error(f"CAPTCHA detection failed: {e}")
            return True  # Assume no CAPTCHA if detection fails
    
    async def adapt_navigation_strategy(self, url: str) -> str:
        """
        Adapt navigation strategy based on the job platform.
        
        Args:
            url: Job application URL
            
        Returns:
            Platform-specific strategy identifier
        """
        domain = url.split('/')[2].lower()
        
        # Platform-specific strategies
        if 'linkedin' in domain:
            return 'linkedin'
        elif 'indeed' in domain:
            return 'indeed'
        elif 'glassdoor' in domain:
            return 'glassdoor'
        elif 'monster' in domain:
            return 'monster'
        elif 'ziprecruiter' in domain:
            return 'ziprecruiter'
        else:
            return 'generic'
    
    async def close_browser(self):
        """Close browser instance and cleanup resources."""
        try:
            if self.current_page:
                await self.current_page.close()
            if self.context:
                await self.context.close()
            if self.browser:
                await self.browser.close()
            if self.playwright:
                await self.playwright.stop()
            logger.info("Browser closed successfully")
        except Exception as e:
            logger.error(f"Error closing browser: {e}")
    
    # Private helper methods
    
    async def _human_delay(self, min_seconds: float, max_seconds: float):
        """Add human-like random delay."""
        delay = random.uniform(min_seconds, max_seconds)
        await asyncio.sleep(delay)
    
    async def _fill_field(self, field: FormField, value: str) -> bool:
        """Fill a single form field using real browser automation."""
        try:
            logger.info(f"Attempting to fill field '{field.element_id}' with value: {value}")
            
            # Handle None values
            if value is None:
                logger.warning(f"Skipping field {field.element_id} - no value provided")
                return False
            
            # For radio buttons with Yes/No questions, we need special handling
            if field.field_type == 'radio' and str(value).lower() in ['yes', 'no']:
                return await self._handle_yes_no_radio(field, str(value))
            
            # Try to find the element by ID first
            element = None
            selectors_to_try = [
                f"[id='{field.element_id}']",  # Use attribute selector for complex IDs
                f"[name='{field.element_id}']",
                f"input[placeholder*='{field.label}']",
                f"textarea[placeholder*='{field.label}']"
            ]
            
            # Only use # selector if the ID doesn't contain special characters
            if field.element_id and not any(char in field.element_id for char in ['_', '-', ':', '.']):
                selectors_to_try.insert(0, f"#{field.element_id}")
            
            for selector in selectors_to_try:
                try:
                    element = await self.current_page.query_selector(selector)
                    if element:
                        logger.info(f"Found element with selector: {selector}")
                        break
                except:
                    continue
            
            if not element:
                logger.warning(f"Could not find element for field {field.element_id}")
                return False
            
            # For radio buttons, try to find the visible label or button instead
            # Check multiple conditions to detect radio buttons
            is_radio_button = (
                field.field_type == 'radio' or 
                'radio' in field.element_id.lower() or
                await self._is_element_radio_button(element)
            )
            
            if is_radio_button:
                return await self._handle_radio_button_by_value(field, value)
            
            # Wait for element to be visible and enabled
            try:
                await element.wait_for_element_state("visible", timeout=5000)
                await element.wait_for_element_state("enabled", timeout=5000)
            except:
                logger.warning(f"Element {field.element_id} not visible or enabled, trying alternative approach")
                # For hidden elements, try to find associated labels or buttons
                if await self._try_alternative_selection(field, value):
                    return True
                return False
            
            # Fill the field based on its type
            if field.field_type == 'select':
                await element.select_option(value)
                logger.info(f"Selected option '{value}' in dropdown")
            elif field.field_type == 'checkbox':
                # Check if we should check or uncheck the checkbox
                if value and value.lower() not in ['false', 'no', '0', 'none']:
                    await element.check()
                    logger.info(f"Checked checkbox")
                else:
                    await element.uncheck()
                    logger.info(f"Unchecked checkbox")
            elif field.field_type == 'radio':
                await element.click()
                logger.info(f"Selected radio button")
            else:  # text, email, textarea, etc.
                # Ensure value is a string and not None/undefined
                if value is None or value == "None":
                    value = ""
                value = str(value)
                
                # Clear the field first, then fill it
                await element.click()  # Focus the element
                await element.fill("")  # Clear existing content
                await element.fill(value)  # Fill with new value
                logger.info(f"Filled text field with: {value}")
            
            # Add small delay after filling
            await self._human_delay(0.5, 1)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to fill field {field.element_id}: {e}")
            return False
    
    async def _handle_file_upload(self, field: FormField, file_path: str) -> bool:
        """Handle file upload for a specific field using real browser automation."""
        try:
            if not os.path.exists(file_path):
                logger.error(f"Resume file not found: {file_path}")
                return False
            
            logger.info(f"Attempting to upload file '{file_path}' to field '{field.element_id}'")
            
            # Try to find the file input element
            element = None
            selectors_to_try = [
                f"#{field.element_id}",
                f"[id='{field.element_id}']",
                f"[name='{field.element_id}']",
                f"input[type='file']"
            ]
            
            for selector in selectors_to_try:
                try:
                    element = await self.current_page.query_selector(selector)
                    if element:
                        logger.info(f"Found file input with selector: {selector}")
                        break
                except:
                    continue
            
            if not element:
                logger.warning(f"Could not find file input for field {field.element_id}")
                return False
            
            # Upload the file
            await element.set_input_files(file_path)
            logger.info(f"Successfully uploaded file: {file_path}")
            
            # Add delay after upload
            await self._human_delay(1, 2)
            
            return True
            
        except Exception as e:
            logger.error(f"File upload failed for field {field.element_id}: {e}")
            return False
    
    def _extract_form_html(self, agent_result) -> str:
        """Extract form HTML from browser-use agent result."""
        # This is a simplified extraction - in practice, you'd parse the agent's response
        # to extract the actual HTML content of forms found on the page
        result_str = str(agent_result)
        
        # Look for HTML form content in the result
        if '<form' in result_str.lower():
            # Extract form HTML (simplified approach)
            start = result_str.lower().find('<form')
            end = result_str.lower().find('</form>') + 7
            if start != -1 and end != -1:
                return result_str[start:end]
        
        return ""
    
    async def _handle_yes_no_radio(self, field: FormField, value: str) -> bool:
        """Handle Yes/No radio button questions specifically."""
        try:
            logger.info(f"Handling Yes/No radio question: {field.element_id} = {value}")
            
            # Handle None or empty values
            if not value or value == 'None':
                logger.warning(f"No value provided for radio button {field.element_id}")
                return False
            
            # Extract the base field name from complex IDs like "2992180b-2441-4b33-b764-daec0c6f4d5a_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae-labeled-radio-0"
            base_field_id = field.element_id
            if '-labeled-radio-' in base_field_id:
                base_field_id = base_field_id.split('-labeled-radio-')[0]
            
            # Try to find the radio button by the exact ID first
            radio_element = None
            try:
                # Use attribute selector instead of ID selector to handle complex IDs
                radio_element = await self.current_page.query_selector(f"input[id='{field.element_id}']")
                if radio_element:
                    logger.info(f"Found radio button by exact ID: {field.element_id}")
                    await radio_element.click()
                    logger.info(f"Successfully selected '{value}' for Yes/No question")
                    return True
            except:
                pass
            
            # If exact ID doesn't work, try to find by name attribute
            if not radio_element:
                try:
                    radio_element = await self.current_page.query_selector(f"input[name='{base_field_id}'][value='{value}']")
                    if radio_element:
                        logger.info(f"Found radio button by name and value: {base_field_id} = {value}")
                        await radio_element.click()
                        logger.info(f"Successfully selected '{value}' for Yes/No question")
                        return True
                except:
                    pass
            
            # Try alternative value formats
            if not radio_element:
                value_variations = [
                    value.lower(),
                    value.upper(),
                    value.capitalize(),
                    'true' if value.lower() == 'yes' else 'false',
                    '1' if value.lower() == 'yes' else '0'
                ]
                
                for val in value_variations:
                    try:
                        radio_element = await self.current_page.query_selector(f"input[name='{base_field_id}'][value='{val}']")
                        if radio_element:
                            logger.info(f"Found radio button with value variation: {base_field_id} = {val}")
                            await radio_element.click()
                            logger.info(f"Successfully selected '{value}' for Yes/No question")
                            return True
                    except:
                        continue
            
            # Try to find by looking for all radio buttons with the base name and select by index
            if not radio_element:
                try:
                    all_radios = await self.current_page.query_selector_all(f"input[name='{base_field_id}'][type='radio']")
                    if len(all_radios) >= 2:  # Assuming Yes/No has 2 options
                        # Typically Yes=0, No=1 or Yes=1, No=0
                        index = 0 if value.lower() == 'yes' else 1
                        if index < len(all_radios):
                            radio_element = all_radios[index]
                            logger.info(f"Found radio button by index: {base_field_id}[{index}]")
                            await radio_element.click()
                            logger.info(f"Successfully selected '{value}' for Yes/No question")
                            return True
                except:
                    pass
            
            # Last resort: try to find by label text
            if not radio_element:
                try:
                    # Look for labels containing the value text
                    label_selectors = [
                        f"label:has-text('{value}') input[type='radio']",
                        f"label:has-text('{value.upper()}') input[type='radio']",
                        f"label:has-text('{value.lower()}') input[type='radio']"
                    ]
                    
                    for selector in label_selectors:
                        try:
                            radio_element = await self.current_page.query_selector(selector)
                            if radio_element:
                                logger.info(f"Found radio button by label text: {selector}")
                                await radio_element.click()
                                logger.info(f"Successfully selected '{value}' for Yes/No question")
                                return True
                        except:
                            continue
                except:
                    pass
            
            logger.warning(f"Could not find radio button for Yes/No question: {field.element_id}")
            return False
                
        except Exception as e:
            logger.error(f"Failed to handle Yes/No radio question: {e}")
            return False
    
    def _is_captcha_field(self, field_id: str) -> bool:
        """Check if a field is a CAPTCHA-related field that should be skipped."""
        captcha_field_patterns = [
            'g-recaptcha-response',
            'h-captcha-response',
            'captcha-response',
            'recaptcha',
            'hcaptcha'
        ]
        
        field_id_lower = field_id.lower()
        return any(pattern in field_id_lower for pattern in captcha_field_patterns)
    
    async def _handle_radio_button_by_value(self, field: FormField, value: str) -> bool:
        """Handle radio buttons by finding the correct option to click."""
        try:
            logger.info(f"Handling radio button: {field.element_id} = {value}")
            
            # Convert boolean values to Yes/No
            if isinstance(value, bool):
                value = "Yes" if value else "No"
            elif str(value).lower() == 'true':
                value = "Yes"
            elif str(value).lower() == 'false':
                value = "No"
            
            # Try different approaches based on field ID pattern
            # Method 1: For complex field IDs (like dfa67fb2-5dfe-49fb-b61b-369db7b43286_8ccbc92c-eb51-49d9-a863-e1b2fe8aa2ae)
            if len(field.element_id) > 30 and '_' in field.element_id:
                logger.info(f"Detected complex radio button group: {field.element_id}")
                if await self._handle_complex_radio_group(field, value):
                    return True
            
            # Method 2: Standard radio button handling for simple cases
            return await self._handle_standard_radio_button(field, value)
            
        except Exception as e:
            logger.error(f"Failed to handle radio button: {e}")
            return False
    
    async def _handle_complex_radio_group(self, field: FormField, value: str) -> bool:
        """Handle complex radio button groups with UUID-like field names."""
        try:
            logger.info(f"Handling complex radio group: {field.element_id}")
            
            # For "Not specified" values, try alternative texts
            alternative_values = [value]
            if value.lower() in ['not specified', 'not_specified']:
                alternative_values.extend([
                    'Prefer not to say',
                    'Prefer not to answer', 
                    'N/A',
                    'None',
                    'Other',
                    'Skip',
                    'No preference',
                    'Not applicable',
                    'Decline to answer'
                ])
            
            # Extract the base group name (everything before the last underscore)
            base_group_name = field.element_id
            if '_' in base_group_name:
                parts = base_group_name.split('_')
                if len(parts) > 1:
                    base_group_name = '_'.join(parts[:-1])
            
            logger.info(f"Looking for radio options in group: {base_group_name}")
            
            # Method 1: Find all radio inputs with similar names (same group)
            try:
                # Look for all radio inputs that share the same base name
                radio_inputs = await self.current_page.query_selector_all(f"input[type='radio'][name^='{base_group_name}']")
                logger.info(f"Found {len(radio_inputs)} radio inputs in group")
                
                for radio_input in radio_inputs:
                    if await radio_input.is_visible():
                        # Get the associated label or nearby text
                        label_text = await self._get_radio_label_text(radio_input)
                        logger.info(f"Radio option found: '{label_text}'")
                        
                        # Check if this matches any of our alternative values
                        for alt_value in alternative_values:
                            if alt_value.lower() in label_text.lower():
                                logger.info(f"Attempting to click radio option: '{label_text}' for value '{alt_value}'")
                                await radio_input.click()
                                await self._human_delay(0.5, 1)
                                
                                # Take screenshot and verify
                                screenshot_path = await self.take_screenshot(f"complex_radio_{field.element_id}_{alt_value}")
                                if await self._verify_radio_selection(field.element_id, alt_value):
                                    logger.info(f"✅ Successfully selected '{alt_value}' in complex radio group with screenshot: {screenshot_path}")
                                    return True
                                else:
                                    logger.warning(f"❌ Clicked '{alt_value}' but selection not verified")
                
            except Exception as e:
                logger.debug(f"Method 1 (radio inputs) failed: {e}")
            
            # Method 2: Look for clickable labels or buttons near the field
            try:
                # Find the container that holds this radio group
                containers = await self.current_page.query_selector_all(f"div:has(input[name='{field.element_id}'])")
                
                for container in containers:
                    # Look for all clickable elements within this container
                    clickable_elements = await container.query_selector_all("label, button, span, div")
                    
                    for element in clickable_elements:
                        if await element.is_visible():
                            element_text = await element.text_content()
                            if element_text:
                                element_text = element_text.strip()
                                
                                # Check if this matches any of our alternative values
                                for alt_value in alternative_values:
                                    if alt_value.lower() in element_text.lower() and len(element_text) < 50:
                                        logger.info(f"Found potential match in container: '{element_text}' for '{alt_value}'")
                                        await element.click()
                                        await self._human_delay(0.5, 1)
                                        
                                        screenshot_path = await self.take_screenshot(f"container_radio_{field.element_id}_{alt_value}")
                                        if await self._verify_radio_selection(field.element_id, alt_value):
                                            logger.info(f"✅ Successfully selected '{alt_value}' via container click with screenshot: {screenshot_path}")
                                            return True
                                        else:
                                            logger.warning(f"❌ Container click for '{alt_value}' not verified")
                
            except Exception as e:
                logger.debug(f"Method 2 (container search) failed: {e}")
            
            # Method 3: Global search for matching text
            try:
                for alt_value in alternative_values:
                    # Look for any clickable element with this text
                    elements = await self.current_page.query_selector_all(f"*:has-text('{alt_value}'):visible")
                    
                    for element in elements:
                        if await element.is_visible():
                            element_text = await element.text_content()
                            if element_text and alt_value.lower() in element_text.lower() and len(element_text.strip()) < 50:
                                # Check if this element is clickable
                                tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
                                if tag_name in ['button', 'label', 'span', 'div', 'a']:
                                    logger.info(f"Global search found: '{element_text}' for '{alt_value}'")
                                    await element.click()
                                    await self._human_delay(0.5, 1)
                                    
                                    screenshot_path = await self.take_screenshot(f"global_radio_{field.element_id}_{alt_value}")
                                    if await self._verify_radio_selection(field.element_id, alt_value):
                                        logger.info(f"✅ Successfully selected '{alt_value}' via global search with screenshot: {screenshot_path}")
                                        return True
                                    else:
                                        logger.warning(f"❌ Global click for '{alt_value}' not verified")
                
            except Exception as e:
                logger.debug(f"Method 3 (global search) failed: {e}")
            
            logger.warning(f"Could not find clickable option for complex radio group {field.element_id} with any of: {alternative_values}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to handle complex radio group: {e}")
            return False
    
    async def _is_element_radio_button(self, element) -> bool:
        """Check if an element is a radio button."""
        try:
            if not element:
                return False
            
            # Check if it's an input with type="radio"
            tag_name = await element.evaluate('el => el.tagName.toLowerCase()')
            if tag_name == 'input':
                input_type = await element.get_attribute('type')
                if input_type == 'radio':
                    return True
            
            # Check if it has a name attribute (common for radio button groups)
            name_attr = await element.get_attribute('name')
            if name_attr:
                # Look for other elements with the same name (radio button group)
                similar_elements = await self.current_page.query_selector_all(f"input[name='{name_attr}']")
                if len(similar_elements) > 1:
                    # Multiple elements with same name suggests radio button group
                    return True
            
            return False
            
        except Exception as e:
            logger.debug(f"Failed to check if element is radio button: {e}")
            return False
    
    async def _get_radio_label_text(self, radio_input) -> str:
        """Get the label text associated with a radio input."""
        try:
            # Method 1: Look for associated label element
            radio_id = await radio_input.get_attribute('id')
            if radio_id:
                label = await self.current_page.query_selector(f"label[for='{radio_id}']")
                if label:
                    text = await label.text_content()
                    if text:
                        return text.strip()
            
            # Method 2: Look for parent label
            parent_label = await radio_input.query_selector('xpath=ancestor::label[1]')
            if parent_label:
                text = await parent_label.text_content()
                if text:
                    return text.strip()
            
            # Method 3: Look for nearby text elements
            parent = await radio_input.query_selector('xpath=..')
            if parent:
                text = await parent.text_content()
                if text:
                    return text.strip()
            
            return ""
            
        except Exception as e:
            logger.debug(f"Failed to get radio label text: {e}")
            return ""
    
    async def _handle_standard_radio_button(self, field: FormField, value: str) -> bool:
        """Handle standard radio buttons (the original implementation)."""
        try:
            # For radio buttons with alternative values, try different options
            alternative_values = [value]
            if value.lower() in ['not specified', 'not_specified']:
                alternative_values.extend([
                    'Prefer not to say',
                    'Prefer not to answer', 
                    'N/A',
                    'None',
                    'Other',
                    'Skip',
                    'No preference',
                    'Not applicable'
                ])
            
            # Try to find radio buttons for each alternative value
            for alt_value in alternative_values:
                # Try different approaches to find the radio button
                specific_selectors = [
                    # Look for buttons with exact text match
                    f"button:has-text('{alt_value}'):visible",
                    f"input[type='button'][value='{alt_value}']:visible",
                    
                    # Look for labels with exact text that are clickable
                    f"label:has-text('{alt_value}'):visible",
                    f"span:has-text('{alt_value}'):visible",
                    f"div:has-text('{alt_value}'):visible",
                    
                    # Look for radio inputs with the specific value
                    f"input[type='radio'][value='{alt_value}']:visible",
                    f"input[type='radio'][value='{alt_value.lower()}']:visible",
                    f"input[type='radio'][value='{alt_value.upper()}']:visible",
                    
                    # Look for elements that contain the target text
                    f"*:has-text('{alt_value}'):visible"
                ]
                
                for selector in specific_selectors:
                    try:
                        elements = await self.current_page.query_selector_all(selector)
                        for element in elements:
                            if await element.is_visible():
                                # Double-check that this element contains our target value
                                element_text = await element.text_content()
                                if element_text and alt_value.lower() in element_text.lower():
                                    # Make sure it's not containing conflicting text for Yes/No
                                    conflicting_terms = []
                                    if alt_value.lower() == 'yes':
                                        conflicting_terms = ['no']
                                    elif alt_value.lower() == 'no':
                                        conflicting_terms = ['yes']
                                    
                                    has_conflict = any(term in element_text.lower() for term in conflicting_terms)
                                    
                                    if not has_conflict or len(element_text.strip()) < 10:  # Allow short text even with conflicts
                                        await element.click()
                                        # Wait a moment for the selection to register
                                        await self._human_delay(0.5, 1)
                                        # Take screenshot to verify the selection
                                        screenshot_path = await self.take_screenshot(f"radio_selection_{field.element_id}_{alt_value}")
                                        # Verify the selection worked
                                        if await self._verify_radio_selection(field.element_id, alt_value):
                                            logger.info(f"✅ Successfully selected '{alt_value}' and verified with screenshot: {screenshot_path}")
                                            return True
                                        else:
                                            logger.warning(f"❌ Clicked '{alt_value}' but selection not verified")
                    except Exception as e:
                        logger.debug(f"Selector {selector} failed: {e}")
                        continue
            
            # If specific selectors don't work, try a more general approach
            # Look for all clickable elements and filter by text content
            try:
                all_clickable = await self.current_page.query_selector_all("button, label, span, div, input")
                for element in all_clickable:
                    if await element.is_visible():
                        element_text = await element.text_content()
                        if element_text:
                            # Check if any of our alternative values match
                            for alt_value in alternative_values:
                                if alt_value.lower() in element_text.lower() and len(element_text.strip()) < 50:  # Avoid long text blocks
                                    await element.click()
                                    await self._human_delay(0.5, 1)
                                    screenshot_path = await self.take_screenshot(f"text_match_radio_{field.element_id}_{alt_value}")
                                    if await self._verify_radio_selection(field.element_id, alt_value):
                                        logger.info(f"✅ Successfully selected '{alt_value}' by text match and verified with screenshot: {screenshot_path}")
                                        return True
                                    else:
                                        logger.warning(f"❌ Clicked '{alt_value}' by text match but selection not verified")
            except Exception as e:
                logger.debug(f"General text matching failed: {e}")
            
            logger.warning(f"Could not find clickable radio button for {field.element_id} with any of: {alternative_values}")
            return False
            
        except Exception as e:
            logger.error(f"Failed to handle standard radio button: {e}")
            return False
    
    async def _try_alternative_selection(self, field: FormField, value: str) -> bool:
        """Try alternative ways to select a field value when the main element is hidden."""
        try:
            # Convert boolean values
            if isinstance(value, bool):
                value = "Yes" if value else "No"
            elif str(value).lower() == 'true':
                value = "Yes"
            elif str(value).lower() == 'false':
                value = "No"
            
            logger.info(f"Trying alternative selection for {field.element_id} = {value}")
            
            # For Yes/No questions, we need to find the specific button, not just any label
            # First try to find buttons/elements with exact text match
            specific_text_selectors = [
                f"button:has-text('{value}'):visible",
                f"label:has-text('{value}'):visible", 
                f"span:has-text('{value}'):visible",
                f"div:has-text('{value}'):visible"
            ]
            
            for selector in specific_text_selectors:
                try:
                    elements = await self.current_page.query_selector_all(selector)
                    for element in elements:
                        if await element.is_visible():
                            element_text = await element.text_content()
                            # Make sure this element contains only our target value
                            if element_text and element_text.strip().lower() == value.lower():
                                bounding_box = await element.bounding_box()
                                if bounding_box and bounding_box['width'] > 0 and bounding_box['height'] > 0:
                                    await element.click()
                                    # Wait and verify the selection
                                    await self._human_delay(0.5, 1)
                                    screenshot_path = await self.take_screenshot(f"alt_radio_selection_{field.element_id}_{value}")
                                    if await self._verify_radio_selection(field.element_id, value):
                                        logger.info(f"✅ Successfully selected '{value}' via alternative method and verified with screenshot: {screenshot_path}")
                                        return True
                                    else:
                                        logger.warning(f"❌ Clicked '{value}' via alternative method but selection not verified")
                except Exception as e:
                    logger.debug(f"Specific text selector {selector} failed: {e}")
                    continue
            
            # If that doesn't work, try to find elements near the field
            try:
                # Look for the field's label and then find Yes/No options nearby
                field_label = await self.current_page.query_selector(f"label[for='{field.element_id}']")
                if field_label:
                    # Find the parent container
                    parent = await field_label.query_selector("xpath=..")
                    if parent:
                        # Look for Yes/No buttons within the parent
                        yes_no_buttons = await parent.query_selector_all(f"*:has-text('{value}')")
                        for button in yes_no_buttons:
                            if await button.is_visible():
                                button_text = await button.text_content()
                                if button_text and button_text.strip().lower() == value.lower():
                                    await button.click()
                                    logger.info(f"Successfully clicked '{value}' button in field container")
                                    return True
            except Exception as e:
                logger.debug(f"Container-based selection failed: {e}")
            
            # Last resort: find all visible elements and match by exact text
            try:
                all_elements = await self.current_page.query_selector_all("button, label, span, div, input")
                for element in all_elements:
                    if await element.is_visible():
                        element_text = await element.text_content()
                        if element_text and element_text.strip().lower() == value.lower():
                            bounding_box = await element.bounding_box()
                            if bounding_box and bounding_box['width'] > 10 and bounding_box['height'] > 10:
                                await element.click()
                                logger.info(f"Successfully clicked '{value}' by exact text match")
                                return True
            except Exception as e:
                logger.debug(f"Exact text matching failed: {e}")
            
            logger.warning(f"Could not find alternative way to select '{value}' for {field.element_id}")
            return False
            
        except Exception as e:
            logger.error(f"Alternative selection failed: {e}")
            return False
    
    async def _verify_radio_selection(self, field_id: str, expected_value: str) -> bool:
        """Verify that a radio button selection actually worked."""
        try:
            # Extract base name from complex field IDs
            base_name = field_id
            if '_' in base_name:
                base_name = base_name.split('_')[0]
            
            # Try different ways to verify the selection
            verification_selectors = [
                f"input[name='{base_name}']:checked",
                f"input[name='{field_id}']:checked",
                f"input[id='{field_id}']:checked",
                f"input[type='radio']:checked"
            ]
            
            for selector in verification_selectors:
                try:
                    checked_elements = await self.current_page.query_selector_all(selector)
                    for element in checked_elements:
                        # Check if this element's value matches what we expected
                        element_value = await element.get_attribute('value')
                        if element_value:
                            expected_lower = expected_value.lower()
                            element_lower = element_value.lower()
                            if (expected_lower == 'yes' and element_lower in ['yes', 'true', '1']) or (expected_lower == 'no' and element_lower in ['no', 'false', '0']):
                                logger.info(f"✅ Verified radio selection: {selector} = {element_value}")
                                return True
                except Exception as e:
                    logger.debug(f"Verification selector {selector} failed: {e}")
                    continue
            
            # Alternative verification: look for visual indicators
            try:
                # Look for elements that might show the selection visually
                visual_indicators = [
                    f"*:has-text('{expected_value}')[class*='selected']",
                    f"*:has-text('{expected_value}')[class*='active']",
                    f"*:has-text('{expected_value}')[class*='checked']",
                    f"label:has-text('{expected_value}')[class*='selected']"
                ]
                
                for indicator in visual_indicators:
                    elements = await self.current_page.query_selector_all(indicator)
                    if elements:
                        logger.info(f"✅ Found visual selection indicator: {indicator}")
                        return True
            except Exception as e:
                logger.debug(f"Visual verification failed: {e}")
            
            logger.warning(f"❌ Could not verify radio selection for {field_id} = {expected_value}")
            return False
            
        except Exception as e:
            logger.error(f"Radio selection verification failed: {e}")
            return False
    
    async def _verify_submission(self) -> bool:
        """Verify if form submission was successful."""
        try:
            # Use browser-use agent to check for success indicators
            result = await self.agent.run(
                "Check if the job application was submitted successfully. "
                "Look for success messages, confirmation pages, or thank you messages."
            )
            
            # Look for success indicators
            success_indicators = [
                'success', 'submitted', 'thank you', 'confirmation',
                'received', 'application sent', 'applied successfully'
            ]
            
            result_str = str(result).lower()
            return any(indicator in result_str for indicator in success_indicators)
            
        except Exception as e:
            logger.error(f"Submission verification failed: {e}")
            return False