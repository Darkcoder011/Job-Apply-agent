"""
Integration tests for Browser Automation Engine.
"""

import pytest
import asyncio
from unittest.mock import Mock, patch, AsyncMock, MagicMock
from pathlib import Path
from src.browser.automation_engine import BrowserAutomationEngine, BrowserConfig, ApplicationResult
from src.ai.form_analyzer import AIFormAnalyzer, FormAnalysis, FormField
from src.resume.models import ResumeData

class TestBrowserAutomationEngine:
    """Test cases for Browser Automation Engine."""
    
    @pytest.fixture
    def mock_ai_analyzer(self):
        """Mock AI form analyzer."""
        analyzer = Mock(spec=AIFormAnalyzer)
        
        # Mock form analysis response
        form_analysis = FormAnalysis(
            fields=[
                FormField("first_name", "text", "First Name", True),
                FormField("email", "email", "Email Address", True),
                FormField("resume_upload", "file", "Resume", False)
            ],
            form_type="job_application",
            confidence=0.95
        )
        analyzer.analyze_form_structure.return_value = form_analysis
        
        # Mock field responses
        analyzer.generate_field_responses.return_value = {
            "first_name": "John Doe",
            "email": "john.doe@email.com"
        }
        
        return analyzer
    
    @pytest.fixture
    def browser_config(self):
        """Browser configuration for testing."""
        return BrowserConfig(
            headless=True,
            viewport_width=1280,
            viewport_height=720,
            timeout=10000
        )
    
    @pytest.fixture
    def sample_resume_data(self):
        """Sample resume data for testing."""
        return ResumeData(
            personal_info={
                "name": "John Doe",
                "email": "john.doe@email.com",
                "phone": "+1-555-0123"
            },
            work_experience=[
                {
                    "company": "Tech Corp",
                    "position": "Software Engineer",
                    "duration": "2020-2023"
                }
            ],
            education=[
                {
                    "institution": "University",
                    "degree": "Computer Science",
                    "year": "2020"
                }
            ],
            skills=["Python", "JavaScript"],
            resume_file_path="/path/to/resume.pdf"
        )
    
    def test_engine_initialization(self, mock_ai_analyzer, browser_config):
        """Test browser automation engine initialization."""
        engine = BrowserAutomationEngine(mock_ai_analyzer, browser_config)
        
        assert engine.ai_analyzer == mock_ai_analyzer
        assert engine.config == browser_config
        assert engine.agent is None
        assert engine.screenshots_dir.exists()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_initialize_browser(self, mock_agent_class, mock_ai_analyzer, browser_config):
        """Test browser initialization."""
        mock_agent = AsyncMock()
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer, browser_config)
        result = await engine.initialize_browser()
        
        assert result == True
        assert engine.agent == mock_agent
        mock_agent_class.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_navigate_to_url(self, mock_agent_class, mock_ai_analyzer):
        """Test URL navigation."""
        mock_agent = AsyncMock()
        mock_agent.run.return_value = "Navigation successful"
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Mock screenshot method
        engine.take_screenshot = AsyncMock(return_value="/path/to/screenshot.png")
        
        result = await engine.navigate_to_url("https://example.com/jobs/123")
        
        assert result == True
        mock_agent.run.assert_called()
        engine.take_screenshot.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_find_application_form(self, mock_agent_class, mock_ai_analyzer):
        """Test application form detection."""
        mock_agent = AsyncMock()
        mock_agent.run.return_value = '<form id="job-form"><input name="name"></form>'
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Mock the form HTML extraction
        engine._extract_form_html = Mock(return_value='<form id="job-form"><input name="name"></form>')
        
        result = await engine.find_application_form("https://example.com/jobs/123")
        
        assert result is not None
        assert isinstance(result, FormAnalysis)
        mock_ai_analyzer.analyze_form_structure.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_fill_form_fields(self, mock_agent_class, mock_ai_analyzer, sample_resume_data):
        """Test form field filling."""
        mock_agent = AsyncMock()
        mock_agent.run.return_value = "Field filled successfully"
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Mock file upload method
        engine._handle_file_upload = AsyncMock(return_value=True)
        
        form_analysis = FormAnalysis(
            fields=[
                FormField("first_name", "text", "First Name", True),
                FormField("email", "email", "Email", True),
                FormField("resume_upload", "file", "Resume", False)
            ],
            form_type="job_application",
            confidence=0.95
        )
        
        fields_filled, failed_fields = await engine.fill_form_fields(form_analysis, sample_resume_data)
        
        assert fields_filled == 3  # All fields should be filled
        assert len(failed_fields) == 0
        mock_ai_analyzer.generate_field_responses.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_submit_application(self, mock_agent_class, mock_ai_analyzer):
        """Test application submission."""
        mock_agent = AsyncMock()
        mock_agent.run.return_value = "Application submitted successfully"
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Mock screenshot and verification methods
        engine.take_screenshot = AsyncMock(return_value="/path/to/screenshot.png")
        engine._verify_submission = AsyncMock(return_value=True)
        
        result = await engine.submit_application()
        
        assert result == True
        mock_agent.run.assert_called()
        engine._verify_submission.assert_called_once()
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    @patch('os.path.exists')
    async def test_handle_file_uploads(self, mock_exists, mock_agent_class, mock_ai_analyzer):
        """Test file upload handling."""
        mock_exists.return_value = True
        mock_agent = AsyncMock()
        mock_agent.run.return_value = "File uploaded successfully"
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        file_fields = [
            FormField("resume_upload", "file", "Resume", False),
            FormField("cover_letter_upload", "file", "Cover Letter", False)
        ]
        
        results = await engine.handle_file_uploads(file_fields, "/path/to/resume.pdf")
        
        assert len(results) == 2
        assert results["resume_upload"] == True
        assert results["cover_letter_upload"] == True
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_captcha_detection(self, mock_agent_class, mock_ai_analyzer):
        """Test CAPTCHA detection."""
        mock_agent = AsyncMock()
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Test no CAPTCHA
        mock_agent.run.return_value = "No verification challenges found"
        result = await engine.handle_captcha_detection()
        assert result == True
        
        # Test CAPTCHA present
        mock_agent.run.return_value = "reCAPTCHA verification required"
        result = await engine.handle_captcha_detection()
        assert result == False
    
    def test_adapt_navigation_strategy(self, mock_ai_analyzer):
        """Test platform-specific navigation strategy adaptation."""
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        
        # Test LinkedIn
        strategy = asyncio.run(engine.adapt_navigation_strategy("https://www.linkedin.com/jobs/123"))
        assert strategy == "linkedin"
        
        # Test Indeed
        strategy = asyncio.run(engine.adapt_navigation_strategy("https://www.indeed.com/viewjob?jk=123"))
        assert strategy == "indeed"
        
        # Test Glassdoor
        strategy = asyncio.run(engine.adapt_navigation_strategy("https://www.glassdoor.com/job/123"))
        assert strategy == "glassdoor"
        
        # Test generic
        strategy = asyncio.run(engine.adapt_navigation_strategy("https://company.com/careers/123"))
        assert strategy == "generic"
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_take_screenshot(self, mock_agent_class, mock_ai_analyzer):
        """Test screenshot capture."""
        mock_agent = AsyncMock()
        mock_agent.run.return_value = "Screenshot captured"
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        screenshot_path = await engine.take_screenshot("test_screenshot")
        
        assert "test_screenshot" in screenshot_path
        assert screenshot_path.endswith(".png")
        mock_agent.run.assert_called_once()
    
    @pytest.mark.asyncio
    async def test_close_browser(self, mock_ai_analyzer):
        """Test browser cleanup."""
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = Mock()
        
        await engine.close_browser()
        
        assert engine.agent is None
    
    def test_extract_form_html(self, mock_ai_analyzer):
        """Test form HTML extraction from agent results."""
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        
        # Test with form HTML
        agent_result = "Found form: <form id='test'><input name='test'></form> on the page"
        form_html = engine._extract_form_html(agent_result)
        assert "<form" in form_html
        assert "</form>" in form_html
        
        # Test without form HTML
        agent_result = "No forms found on this page"
        form_html = engine._extract_form_html(agent_result)
        assert form_html == ""
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_verify_submission(self, mock_agent_class, mock_ai_analyzer):
        """Test submission verification."""
        mock_agent = AsyncMock()
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Test successful submission
        mock_agent.run.return_value = "Application submitted successfully! Thank you for applying."
        result = await engine._verify_submission()
        assert result == True
        
        # Test failed submission
        mock_agent.run.return_value = "Please correct the errors below and try again."
        result = await engine._verify_submission()
        assert result == False
    
    @pytest.mark.asyncio
    @patch('src.browser.automation_engine.Agent')
    async def test_error_handling(self, mock_agent_class, mock_ai_analyzer):
        """Test error handling in various scenarios."""
        mock_agent = AsyncMock()
        mock_agent.run.side_effect = Exception("Network error")
        mock_agent_class.return_value = mock_agent
        
        engine = BrowserAutomationEngine(mock_ai_analyzer)
        engine.agent = mock_agent
        
        # Test navigation error handling
        result = await engine.navigate_to_url("https://invalid-url.com")
        assert result == False
        
        # Test form detection error handling
        result = await engine.find_application_form("https://invalid-url.com")
        assert result is None
        
        # Test submission error handling
        result = await engine.submit_application()
        assert result == False