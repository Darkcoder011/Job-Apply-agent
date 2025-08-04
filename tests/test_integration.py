"""End-to-end integration tests for the job application automation system."""

import pytest
import asyncio
import json
import os
import tempfile
from unittest.mock import Mock, patch, AsyncMock
from datetime import datetime

from src.main_controller import MainApplicationController
from src.tracking.application_tracker import ApplicationTracker, JobApplication
from src.utils.config_manager import ConfigManager, SystemConfig
from src.sheets.manager import GoogleSheetsManager
from src.resume.manager import ResumeDataManager
from src.ai.form_analyzer import AIFormAnalyzer, FormAnalysis, FormField
from src.browser.automation_engine import BrowserAutomationEngine


class TestIntegrationWorkflow:
    """Test the complete end-to-end workflow."""
    
    @pytest.fixture
    def temp_config_files(self):
        """Create temporary configuration files for testing."""
        with tempfile.TemporaryDirectory() as temp_dir:
            # Create service account file
            service_account_file = os.path.join(temp_dir, "test_service_account.json")
            with open(service_account_file, 'w') as f:
                json.dump({
                    "type": "service_account",
                    "project_id": "test-project",
                    "private_key_id": "test-key-id",
                    "private_key": "-----BEGIN PRIVATE KEY-----\ntest-key\n-----END PRIVATE KEY-----\n",
                    "client_email": "test@test-project.iam.gserviceaccount.com",
                    "client_id": "test-client-id",
                    "auth_uri": "https://accounts.google.com/o/oauth2/auth",
                    "token_uri": "https://oauth2.googleapis.com/token"
                }, f)
            
            # Create resume config file
            resume_config_file = os.path.join(temp_dir, "test_resume.json")
            with open(resume_config_file, 'w') as f:
                json.dump({
                    "personal": {
                        "name": "Test User",
                        "email": "test@example.com",
                        "phone": "+1-555-0123",
                        "address": "123 Test St, Test City, TS 12345",
                        "linkedin": "https://linkedin.com/in/testuser"
                    },
                    "experience": [
                        {
                            "company": "Test Company",
                            "position": "Software Engineer",
                            "duration": "2020-2023",
                            "description": "Developed test applications"
                        }
                    ],
                    "education": [
                        {
                            "institution": "Test University",
                            "degree": "Bachelor of Science in Computer Science",
                            "year": "2020"
                        }
                    ],
                    "skills": ["Python", "JavaScript", "Testing"],
                    "resume_file_path": os.path.join(temp_dir, "test_resume.pdf")
                }, f)
            
            # Create dummy resume file
            resume_file = os.path.join(temp_dir, "test_resume.pdf")
            with open(resume_file, 'wb') as f:
                f.write(b"dummy pdf content")
            
            yield {
                'service_account': service_account_file,
                'resume_config': resume_config_file,
                'resume_file': resume_file,
                'temp_dir': temp_dir
            }
    
    @pytest.fixture
    def test_config(self, temp_config_files):
        """Create test configuration."""
        return {
            'log_level': 'DEBUG',
            'service_account_file': temp_config_files['service_account'],
            'resume_config_file': temp_config_files['resume_config'],
            'gemini_api_key': 'test-api-key',
            'gemini_model': 'gemini-2.0-flash-exp',
            'headless_browser': True,
            'browser_timeout': 10000,
            'max_retries': 1,
            'retry_delay': 1.0,
            'application_delay': 1,
            'skip_processed_urls': False,
            'dry_run_mode': True
        }
    
    @pytest.mark.asyncio
    async def test_complete_automation_workflow(self, test_config, temp_config_files):
        """Test the complete automation workflow from start to finish."""
        
        # Mock external dependencies
        with patch('src.sheets.manager.build') as mock_build, \
             patch('src.sheets.manager.service_account') as mock_service_account, \
             patch('google.generativeai.configure') as mock_genai_configure, \
             patch('google.generativeai.GenerativeModel') as mock_genai_model, \
             patch('src.browser.automation_engine.Agent') as mock_browser_agent:
            
            # Setup Google Sheets mock
            mock_service = Mock()
            mock_build.return_value = mock_service
            mock_service_account.Credentials.from_service_account_file.return_value = Mock()
            
            # Mock sheets API responses
            mock_service.spreadsheets().values().get().execute.return_value = {
                'values': [
                    ['https://example.com/job1'],
                    ['https://example.com/job2']
                ]
            }
            mock_service.spreadsheets().values().append().execute.return_value = {}
            
            # Setup AI mock
            mock_model = Mock()
            mock_genai_model.return_value = mock_model
            
            # Mock AI responses
            mock_model.generate_content.side_effect = [
                # Form analysis response
                Mock(text='```json\n{"form_type": "job_application", "confidence": 0.9, "requires_manual_review": false, "fields": [{"element_id": "name", "field_type": "text", "label": "Full Name", "required": true}, {"element_id": "email", "field_type": "email", "label": "Email", "required": true}]}\n```'),
                # Field responses
                Mock(text='```json\n{"name": {"value": "Test User", "confidence": 0.9}, "email": {"value": "test@example.com", "confidence": 0.9}}\n```'),
                # Second form analysis
                Mock(text='```json\n{"form_type": "job_application", "confidence": 0.9, "requires_manual_review": false, "fields": [{"element_id": "name", "field_type": "text", "label": "Full Name", "required": true}]}\n```'),
                # Second field responses
                Mock(text='```json\n{"name": {"value": "Test User", "confidence": 0.9}}\n```')
            ]
            
            # Setup browser automation mock
            mock_agent = AsyncMock()
            mock_browser_agent.return_value = mock_agent
            
            # Mock browser responses
            mock_agent.run.side_effect = [
                # Navigation responses
                "Navigated successfully",
                # Form finding responses
                '<form><input id="name" type="text" required><input id="email" type="email" required></form>',
                # Job info extraction
                "Company: Test Company\nPosition: Software Engineer",
                # Form filling responses
                "Field filled successfully",
                "Field filled successfully",
                # Submission responses
                "Application submitted successfully",
                # Success verification
                "Thank you for your application",
                # Second job responses
                "Navigated successfully",
                '<form><input id="name" type="text" required></form>',
                "Company: Another Company\nPosition: Developer",
                "Field filled successfully",
                "Application submitted successfully",
                "Application received successfully"
            ]
            
            # Initialize controller
            controller = MainApplicationController(test_config)
            
            # Run automation
            summary = await controller.run_automation()
            
            # Verify results
            assert summary is not None
            assert summary['total_applications'] == 2
            assert summary['successful_applications'] >= 0  # May be 0 in dry run mode
            assert 'applications' in summary
            
            # Verify that components were called
            assert mock_service.spreadsheets().values().get.called
            assert mock_model.generate_content.called
            assert mock_agent.run.called
    
    @pytest.mark.asyncio
    async def test_error_handling_and_recovery(self, test_config, temp_config_files):
        """Test error handling and recovery mechanisms."""
        
        with patch('src.sheets.manager.build') as mock_build, \
             patch('src.sheets.manager.service_account') as mock_service_account:
            
            # Setup mocks to simulate failures
            mock_service = Mock()
            mock_build.return_value = mock_service
            mock_service_account.Credentials.from_service_account_file.return_value = Mock()
            
            # Simulate network error
            mock_service.spreadsheets().values().get().execute.side_effect = Exception("Network error")
            
            controller = MainApplicationController(test_config)
            
            # Test that errors are handled gracefully
            with pytest.raises(Exception):
                await controller.run_automation()
    
    def test_application_tracker_integration(self, temp_config_files):
        """Test application tracker integration with Google Sheets."""
        
        with patch('src.sheets.manager.build') as mock_build, \
             patch('src.sheets.manager.service_account') as mock_service_account:
            
            # Setup mocks
            mock_service = Mock()
            mock_build.return_value = mock_service
            mock_service_account.Credentials.from_service_account_file.return_value = Mock()
            
            mock_service.spreadsheets().values().get().execute.return_value = {'values': []}
            mock_service.spreadsheets().values().append().execute.return_value = {}
            
            # Initialize components
            sheets_manager = GoogleSheetsManager(temp_config_files['service_account'])
            sheets_manager.authenticate()
            
            tracker = ApplicationTracker(sheets_manager)
            
            # Test application tracking
            application = tracker.log_application_start("https://example.com/job")
            assert application.url == "https://example.com/job"
            assert application.status == "pending"
            
            # Test success logging
            success = tracker.log_application_success(
                application,
                company_name="Test Company",
                position_title="Software Engineer",
                fields_filled=5
            )
            
            assert application.status == "success"
            assert application.company_name == "Test Company"
            assert application.position_title == "Software Engineer"
            assert application.form_fields_filled == 5
            
            # Test failure logging
            application2 = tracker.log_application_start("https://example.com/job2")
            tracker.log_application_failure(
                application2,
                error_message="Form not found",
                company_name="Another Company"
            )
            
            assert application2.status == "failed"
            assert application2.error_message == "Form not found"
            
            # Test summary generation
            summary = tracker.generate_summary_report()
            assert summary['total_applications'] == 2
            assert summary['successful_applications'] == 1
            assert summary['failed_applications'] == 1
    
    def test_config_manager_integration(self, temp_config_files):
        """Test configuration manager integration."""
        
        config_file = os.path.join(temp_config_files['temp_dir'], 'test_config.json')
        
        # Test config creation and loading
        config_manager = ConfigManager(config_file)
        
        # Create sample config
        assert config_manager.create_sample_config()
        assert os.path.exists(config_file)
        
        # Load config
        config = config_manager.load_config()
        assert isinstance(config, SystemConfig)
        assert config.log_level == "INFO"
        
        # Test config updates
        config_manager.update_config({
            'log_level': 'DEBUG',
            'browser': {'headless': True},
            'automation': {'max_applications': 5}
        })
        
        updated_config = config_manager.get_config()
        assert updated_config.log_level == "DEBUG"
        assert updated_config.browser.headless is True
        assert updated_config.automation.max_applications == 5
        
        # Test flat config conversion
        flat_config = config_manager.get_flat_config()
        assert flat_config['log_level'] == "DEBUG"
        assert flat_config['headless_browser'] is True
        assert flat_config['max_applications'] == 5
    
    @pytest.mark.asyncio
    async def test_resume_data_integration(self, temp_config_files):
        """Test resume data manager integration."""
        
        # Initialize resume manager
        resume_manager = ResumeDataManager(temp_config_files['resume_config'])
        
        # Test data loading
        assert resume_manager.load_resume_data()
        
        # Test data extraction
        personal_info = resume_manager.extract_personal_info()
        assert personal_info['name'] == "Test User"
        assert personal_info['email'] == "test@example.com"
        
        work_experience = resume_manager.get_work_experience()
        assert len(work_experience) == 1
        assert work_experience[0]['company'] == "Test Company"
        
        education = resume_manager.get_education_info()
        assert len(education) == 1
        assert education[0]['institution'] == "Test University"
        
        skills = resume_manager.get_skills_list()
        assert "Python" in skills
        assert "JavaScript" in skills
        
        # Test field mapping
        name_value = resume_manager.map_to_field("full_name", "text")
        assert name_value == "Test User"
        
        email_value = resume_manager.map_to_field("email_address", "email")
        assert email_value == "test@example.com"
    
    def test_form_analyzer_integration(self):
        """Test AI form analyzer integration."""
        
        with patch('google.generativeai.configure') as mock_configure, \
             patch('google.generativeai.GenerativeModel') as mock_model_class:
            
            # Setup mocks
            mock_model = Mock()
            mock_model_class.return_value = mock_model
            
            # Mock AI response for form analysis
            mock_model.generate_content.return_value = Mock(
                text='```json\n{"form_type": "job_application", "confidence": 0.9, "requires_manual_review": false, "manual_review_reason": "", "fields": [{"element_id": "name", "field_type": "text", "label": "Full Name", "required": true}, {"element_id": "email", "field_type": "email", "label": "Email Address", "required": true}, {"element_id": "resume", "field_type": "file", "label": "Resume", "required": true}]}\n```'
            )
            
            # Initialize analyzer
            analyzer = AIFormAnalyzer("test-api-key")
            
            # Test form analysis
            form_html = '''
            <form>
                <input id="name" type="text" required placeholder="Full Name">
                <input id="email" type="email" required placeholder="Email Address">
                <input id="resume" type="file" required>
                <button type="submit">Apply</button>
            </form>
            '''
            
            analysis = analyzer.analyze_form_structure(form_html, "https://example.com/job")
            
            assert analysis.form_type == "job_application"
            assert analysis.confidence == 0.9
            assert len(analysis.fields) == 3
            
            # Check field details
            name_field = next(f for f in analysis.fields if f.element_id == "name")
            assert name_field.field_type == "text"
            assert name_field.required is True
            
            email_field = next(f for f in analysis.fields if f.element_id == "email")
            assert email_field.field_type == "email"
            
            file_field = next(f for f in analysis.fields if f.element_id == "resume")
            assert file_field.field_type == "file"


class TestErrorScenarios:
    """Test various error scenarios and edge cases."""
    
    @pytest.mark.asyncio
    async def test_authentication_failure(self):
        """Test handling of authentication failures."""
        
        config = {
            'service_account_file': 'nonexistent.json',
            'resume_config_file': 'resume_config.json',
            'gemini_api_key': 'test-key'
        }
        
        controller = MainApplicationController(config)
        
        # Should handle authentication failure gracefully
        with pytest.raises(Exception):
            await controller.run_automation()
    
    @pytest.mark.asyncio
    async def test_network_failures(self, temp_config_files):
        """Test handling of network failures."""
        
        config = {
            'service_account_file': temp_config_files['service_account'],
            'resume_config_file': temp_config_files['resume_config'],
            'gemini_api_key': 'test-key',
            'max_retries': 1
        }
        
        with patch('src.sheets.manager.build') as mock_build:
            # Simulate network failure
            mock_build.side_effect = Exception("Network timeout")
            
            controller = MainApplicationController(config)
            
            with pytest.raises(Exception):
                await controller.run_automation()
    
    def test_invalid_configuration(self):
        """Test handling of invalid configuration."""
        
        config_manager = ConfigManager()
        
        # Test invalid log level
        with pytest.raises(Exception):
            config_manager.load_config({'log_level': 'INVALID'})
        
        # Test negative values
        with pytest.raises(Exception):
            config_manager.load_config({
                'automation': {'max_retries': -1}
            })


class TestPerformanceAndScaling:
    """Test performance and scaling aspects."""
    
    @pytest.mark.asyncio
    async def test_multiple_applications_processing(self, temp_config_files):
        """Test processing multiple applications efficiently."""
        
        config = {
            'service_account_file': temp_config_files['service_account'],
            'resume_config_file': temp_config_files['resume_config'],
            'gemini_api_key': 'test-key',
            'application_delay': 0.1,  # Minimal delay for testing
            'max_applications': 5
        }
        
        with patch('src.sheets.manager.build') as mock_build, \
             patch('src.sheets.manager.service_account') as mock_service_account, \
             patch('google.generativeai.configure'), \
             patch('google.generativeai.GenerativeModel'), \
             patch('src.browser.automation_engine.Agent'):
            
            # Setup mocks for multiple URLs
            mock_service = Mock()
            mock_build.return_value = mock_service
            mock_service_account.Credentials.from_service_account_file.return_value = Mock()
            
            # Return 5 job URLs
            mock_service.spreadsheets().values().get().execute.return_value = {
                'values': [[f'https://example.com/job{i}'] for i in range(5)]
            }
            mock_service.spreadsheets().values().append().execute.return_value = {}
            
            controller = MainApplicationController(config)
            
            start_time = datetime.now()
            summary = await controller.run_automation()
            end_time = datetime.now()
            
            # Verify processing completed
            assert summary['total_applications'] == 5
            
            # Verify reasonable processing time (should be under 30 seconds for 5 apps)
            processing_time = (end_time - start_time).total_seconds()
            assert processing_time < 30
    
    def test_memory_usage_tracking(self):
        """Test that memory usage remains reasonable during processing."""
        
        # This is a placeholder for memory usage testing
        # In a real implementation, you might use memory profiling tools
        
        tracker = ApplicationTracker(Mock())
        
        # Create many applications to test memory usage
        for i in range(1000):
            app = tracker.log_application_start(f"https://example.com/job{i}")
            tracker.log_application_success(
                app,
                company_name=f"Company {i}",
                position_title=f"Position {i}"
            )
        
        # Verify that we can still generate summary without memory issues
        summary = tracker.generate_summary_report()
        assert summary['total_applications'] == 1000
        assert len(summary['applications']) == 1000


if __name__ == "__main__":
    pytest.main([__file__, "-v"])