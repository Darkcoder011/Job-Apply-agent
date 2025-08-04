"""
Integration tests for AI Form Analyzer.
"""

import pytest
import json
from unittest.mock import Mock, patch, MagicMock
from src.ai.form_analyzer import AIFormAnalyzer, FormField, FormAnalysis
from src.resume.models import ResumeData

class TestAIFormAnalyzer:
    """Test cases for AI Form Analyzer."""
    
    @pytest.fixture
    def mock_api_key(self):
        """Mock API key for testing."""
        return "test_api_key_123"
    
    @pytest.fixture
    def sample_resume_data(self):
        """Sample resume data for testing."""
        return ResumeData(
            personal_info={
                "name": "John Doe",
                "email": "john.doe@email.com",
                "phone": "+1-555-0123",
                "address": "123 Main St, City, State 12345"
            },
            work_experience=[
                {
                    "company": "Tech Corp",
                    "position": "Software Engineer",
                    "duration": "2020-2023",
                    "description": "Developed web applications using Python and React"
                }
            ],
            education=[
                {
                    "institution": "University of Technology",
                    "degree": "Bachelor of Computer Science",
                    "year": "2020"
                }
            ],
            skills=["Python", "JavaScript", "React", "SQL"],
            resume_file_path="/path/to/resume.pdf"
        )
    
    @pytest.fixture
    def sample_form_html(self):
        """Sample form HTML for testing."""
        return """
        <form id="job-application-form">
            <input type="text" id="first_name" name="first_name" placeholder="First Name" required>
            <input type="text" id="last_name" name="last_name" placeholder="Last Name" required>
            <input type="email" id="email" name="email" placeholder="Email Address" required>
            <input type="tel" id="phone" name="phone" placeholder="Phone Number">
            <select id="experience_years" name="experience_years" required>
                <option value="">Select Experience</option>
                <option value="0-1">0-1 years</option>
                <option value="2-5">2-5 years</option>
                <option value="5+">5+ years</option>
            </select>
            <textarea id="cover_letter" name="cover_letter" placeholder="Cover Letter"></textarea>
            <input type="file" id="resume_upload" name="resume" accept=".pdf,.doc,.docx">
            <button type="submit">Submit Application</button>
        </form>
        """
    
    @pytest.fixture
    def mock_genai_response(self):
        """Mock response from Gemini API."""
        return {
            "form_type": "job_application",
            "confidence": 0.95,
            "requires_manual_review": False,
            "manual_review_reason": "",
            "fields": [
                {
                    "element_id": "first_name",
                    "field_type": "text",
                    "label": "First Name",
                    "required": True
                },
                {
                    "element_id": "last_name",
                    "field_type": "text",
                    "label": "Last Name",
                    "required": True
                },
                {
                    "element_id": "email",
                    "field_type": "email",
                    "label": "Email Address",
                    "required": True
                },
                {
                    "element_id": "phone",
                    "field_type": "phone",
                    "label": "Phone Number",
                    "required": False
                },
                {
                    "element_id": "experience_years",
                    "field_type": "select",
                    "label": "Experience Years",
                    "required": True,
                    "options": ["0-1", "2-5", "5+"]
                },
                {
                    "element_id": "cover_letter",
                    "field_type": "textarea",
                    "label": "Cover Letter",
                    "required": False
                },
                {
                    "element_id": "resume_upload",
                    "field_type": "file",
                    "label": "Resume Upload",
                    "required": False
                }
            ]
        }
    
    @patch('google.generativeai.configure')
    @patch('google.generativeai.GenerativeModel')
    def test_analyzer_initialization(self, mock_model, mock_configure, mock_api_key):
        """Test AI Form Analyzer initialization."""
        analyzer = AIFormAnalyzer(mock_api_key)
        
        mock_configure.assert_called_once_with(api_key=mock_api_key)
        mock_model.assert_called_once_with("gemini-2.0-flash-exp")
        assert analyzer.api_key == mock_api_key
    
    @patch('google.generativeai.configure')
    @patch('google.generativeai.GenerativeModel')
    def test_analyze_form_structure(self, mock_model_class, mock_configure, 
                                  mock_api_key, sample_form_html, mock_genai_response):
        """Test form structure analysis."""
        # Setup mock
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = json.dumps(mock_genai_response)
        mock_model.generate_content.return_value = mock_response
        mock_model_class.return_value = mock_model
        
        analyzer = AIFormAnalyzer(mock_api_key)
        
        # Test form analysis
        result = analyzer.analyze_form_structure(sample_form_html, "https://example.com/jobs/123")
        
        assert isinstance(result, FormAnalysis)
        assert result.form_type == "job_application"
        assert result.confidence == 0.95
        assert len(result.fields) == 7
        assert result.fields[0].element_id == "first_name"
        assert result.fields[0].required == True
    
    @patch('google.generativeai.configure')
    @patch('google.generativeai.GenerativeModel')
    def test_generate_field_responses(self, mock_model_class, mock_configure,
                                    mock_api_key, sample_resume_data, mock_genai_response):
        """Test field response generation."""
        # Setup mock
        mock_model = Mock()
        mock_response_data = {
            "first_name": {"value": "John", "confidence": 1.0},
            "last_name": {"value": "Doe", "confidence": 1.0},
            "email": {"value": "john.doe@email.com", "confidence": 1.0},
            "phone": {"value": "+1-555-0123", "confidence": 1.0},
            "experience_years": {"value": "2-5", "confidence": 0.9}
        }
        mock_response = Mock()
        mock_response.text = json.dumps(mock_response_data)
        mock_model.generate_content.return_value = mock_response
        mock_model_class.return_value = mock_model
        
        analyzer = AIFormAnalyzer(mock_api_key)
        
        # Create form analysis
        form_analysis = FormAnalysis(
            fields=[
                FormField("first_name", "text", "First Name", True),
                FormField("last_name", "text", "Last Name", True),
                FormField("email", "email", "Email", True),
                FormField("phone", "phone", "Phone", False),
                FormField("experience_years", "select", "Experience", True)
            ],
            form_type="job_application",
            confidence=0.95
        )
        
        # Test response generation
        responses = analyzer.generate_field_responses(form_analysis, sample_resume_data)
        
        assert responses["first_name"] == "John"
        assert responses["last_name"] == "Doe"
        assert responses["email"] == "john.doe@email.com"
        assert responses["phone"] == "+1-555-0123"
        assert responses["experience_years"] == "2-5"
    
    def test_classify_field_type(self, mock_api_key):
        """Test field type classification."""
        with patch('google.generativeai.configure'), \
             patch('google.generativeai.GenerativeModel'):
            analyzer = AIFormAnalyzer(mock_api_key)
            
            # Test email field
            assert analyzer.classify_field_type('<input type="email">', 'Email Address') == 'email'
            
            # Test phone field
            assert analyzer.classify_field_type('<input type="tel">', 'Phone Number') == 'phone'
            
            # Test name field
            assert analyzer.classify_field_type('<input type="text">', 'First Name') == 'name'
            
            # Test experience field
            assert analyzer.classify_field_type('<select>', 'Years of Experience') == 'experience'
            
            # Test file field
            assert analyzer.classify_field_type('<input type="file">', 'Upload Resume') == 'file'
            
            # Test default case
            assert analyzer.classify_field_type('<input type="text">', 'Other Field') == 'text'
    
    def test_validate_responses(self, mock_api_key):
        """Test response validation."""
        with patch('google.generativeai.configure'), \
             patch('google.generativeai.GenerativeModel'):
            analyzer = AIFormAnalyzer(mock_api_key)
            
            form_analysis = FormAnalysis(
                fields=[
                    FormField("email", "email", "Email", True),
                    FormField("phone", "phone", "Phone", False),
                    FormField("name", "text", "Name", True)
                ],
                form_type="job_application",
                confidence=0.95
            )
            
            responses = {
                "email": "john.doe@email.com",
                "phone": "555-0123",
                "name": "John Doe"
            }
            
            validation_results = analyzer.validate_responses(responses, form_analysis)
            
            assert validation_results["email"] == True  # Valid email
            assert validation_results["phone"] == True  # Valid phone
            assert validation_results["name"] == True   # Valid name
    
    def test_validate_responses_invalid(self, mock_api_key):
        """Test response validation with invalid data."""
        with patch('google.generativeai.configure'), \
             patch('google.generativeai.GenerativeModel'):
            analyzer = AIFormAnalyzer(mock_api_key)
            
            form_analysis = FormAnalysis(
                fields=[
                    FormField("email", "email", "Email", True),
                    FormField("required_field", "text", "Required", True)
                ],
                form_type="job_application",
                confidence=0.95
            )
            
            responses = {
                "email": "invalid-email",  # Invalid email format
                "required_field": ""       # Empty required field
            }
            
            validation_results = analyzer.validate_responses(responses, form_analysis)
            
            assert validation_results["email"] == False        # Invalid email
            assert validation_results["required_field"] == False  # Empty required field
    
    @patch('google.generativeai.configure')
    @patch('google.generativeai.GenerativeModel')
    def test_error_handling_invalid_json(self, mock_model_class, mock_configure, mock_api_key):
        """Test error handling for invalid JSON responses."""
        # Setup mock with invalid JSON
        mock_model = Mock()
        mock_response = Mock()
        mock_response.text = "Invalid JSON response"
        mock_model.generate_content.return_value = mock_response
        mock_model_class.return_value = mock_model
        
        analyzer = AIFormAnalyzer(mock_api_key)
        
        # Test should handle invalid JSON gracefully
        result = analyzer.analyze_form_structure("<form></form>", "https://example.com")
        
        assert isinstance(result, FormAnalysis)
        assert result.form_type == "unknown"
        assert result.confidence == 0.0
        assert len(result.fields) == 0