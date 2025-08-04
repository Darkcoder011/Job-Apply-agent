"""
AI Form Analyzer for intelligent job application form analysis using OpenRouter API.
"""

import logging
import json
import requests
from typing import Dict, List, Optional, Any
from dataclasses import dataclass
from src.utils.error_handling import handle_api_error
from src.resume.models import ResumeData

logger = logging.getLogger(__name__)

@dataclass
class FormField:
    """Represents a form field with its properties and suggested value."""
    element_id: str
    field_type: str  # text, email, select, textarea, file, checkbox, radio
    label: str
    required: bool
    options: List[str] = None  # For select/radio fields
    current_value: str = ""
    suggested_value: str = ""
    confidence: float = 0.0

@dataclass
class FormAnalysis:
    """Results of form analysis."""
    fields: List[FormField]
    form_type: str  # job_application, contact_form, etc.
    confidence: float
    requires_manual_review: bool = False
    manual_review_reason: str = ""

class AIFormAnalyzer:
    """AI-powered form analyzer using OpenRouter API."""
    
    def __init__(self, api_key: str, model_name: str = "z-ai/glm-4.5-air:free"):
        """
        Initialize the AI Form Analyzer.
        
        Args:
            api_key: OpenRouter API key
            model_name: Model to use
        """
        self.api_key = api_key
        self.model_name = model_name
        self.base_url = "https://openrouter.ai/api/v1/chat/completions"
        logger.info(f"Initialized OpenRouter model: {self.model_name}")
        
    def _make_api_request(self, messages: List[Dict[str, str]]) -> str:
        """Make a request to OpenRouter API."""
        try:
            response = requests.post(
                url=self.base_url,
                headers={
                    "Authorization": f"Bearer {self.api_key}",
                    "Content-Type": "application/json",
                    "HTTP-Referer": "https://job-automation.local",
                    "X-Title": "Job Application Automation"
                },
                data=json.dumps({
                    "model": self.model_name,
                    "messages": messages
                })
            )
            
            if response.status_code == 200:
                result = response.json()
                return result['choices'][0]['message']['content']
            else:
                logger.error(f"OpenRouter API error: {response.status_code} - {response.text}")
                raise Exception(f"API request failed: {response.status_code}")
                
        except Exception as e:
            logger.error(f"Failed to make OpenRouter API request: {e}")
            raise
    
    @handle_api_error
    def analyze_form_structure(self, form_html: str, page_url: str = "") -> FormAnalysis:
        """
        Analyze form structure and identify field types and requirements.
        
        Args:
            form_html: HTML content of the form
            page_url: URL of the page containing the form
            
        Returns:
            FormAnalysis object with field details
        """
        logger.info(f"Analyzing form structure for URL: {page_url}")
        
        prompt = self._create_form_analysis_prompt(form_html, page_url)
        
        try:
            messages = [{"role": "user", "content": prompt}]
            response_text = self._make_api_request(messages)
            analysis_data = self._parse_analysis_response(response_text)
            
            form_analysis = FormAnalysis(
                fields=self._create_form_fields(analysis_data.get('fields', [])),
                form_type=analysis_data.get('form_type', 'unknown'),
                confidence=analysis_data.get('confidence', 0.0),
                requires_manual_review=analysis_data.get('requires_manual_review', False),
                manual_review_reason=analysis_data.get('manual_review_reason', '')
            )
            
            logger.info(f"Form analysis completed. Found {len(form_analysis.fields)} fields")
            return form_analysis
            
        except Exception as e:
            logger.error(f"Form analysis failed: {e}")
            raise
    
    @handle_api_error
    def generate_field_responses(self, form_analysis: FormAnalysis, resume_data: ResumeData, question_responses=None) -> Dict[str, str]:
        """
        Generate appropriate responses for form fields based on resume data.
        
        Args:
            form_analysis: Results from form structure analysis
            resume_data: User's resume information
            question_responses: Default responses to common questions
            
        Returns:
            Dictionary mapping field IDs to suggested values
        """
        logger.info("Generating field responses based on resume data")
        
        prompt = self._create_response_generation_prompt(form_analysis, resume_data, question_responses)
        
        try:
            messages = [{"role": "user", "content": prompt}]
            response_text = self._make_api_request(messages)
            responses = self._parse_response_generation(response_text)
            
            # Update form fields with suggested values
            for field in form_analysis.fields:
                if field.element_id in responses:
                    field.suggested_value = responses[field.element_id]['value']
                    field.confidence = responses[field.element_id].get('confidence', 0.0)
            
            logger.info(f"Generated responses for {len(responses)} fields")
            return {field_id: data['value'] for field_id, data in responses.items()}
            
        except Exception as e:
            logger.error(f"Response generation failed: {e}")
            raise
    
    def classify_field_type(self, field_html: str, field_label: str) -> str:
        """
        Classify the type of information required for a form field.
        
        Args:
            field_html: HTML of the field element
            field_label: Label or placeholder text
            
        Returns:
            Field type classification
        """
        field_html_lower = field_html.lower()
        field_label_lower = field_label.lower()
        
        # Email fields
        if 'email' in field_html_lower or 'email' in field_label_lower:
            return 'email'
        
        # Phone fields
        if any(term in field_label_lower for term in ['phone', 'mobile', 'tel']):
            return 'phone'
        
        # Name fields
        if any(term in field_label_lower for term in ['name', 'first', 'last']):
            return 'name'
        
        # Address fields
        if any(term in field_label_lower for term in ['address', 'city', 'state', 'zip', 'country']):
            return 'address'
        
        # Experience fields
        if any(term in field_label_lower for term in ['experience', 'years', 'work', 'employment']):
            return 'experience'
        
        # Education fields
        if any(term in field_label_lower for term in ['education', 'degree', 'university', 'school']):
            return 'education'
        
        # Skills fields
        if any(term in field_label_lower for term in ['skill', 'competenc', 'technolog']):
            return 'skills'
        
        # Cover letter / motivation
        if any(term in field_label_lower for term in ['cover', 'letter', 'motivation', 'why', 'interest']):
            return 'cover_letter'
        
        # Yes/No questions (common in job applications)
        if any(term in field_label_lower for term in [
            'visa sponsorship', 'work authorization', 'legally authorized', 
            'require sponsorship', 'eligible to work', 'citizen', 'permanent resident',
            'background check', 'drug test', 'willing to relocate', 'travel required'
        ]):
            return 'yes_no_question'
        
        # File upload
        if 'file' in field_html_lower or 'upload' in field_label_lower:
            return 'file'
        
        return 'text'
    
    def validate_responses(self, responses: Dict[str, str], form_analysis: FormAnalysis) -> Dict[str, bool]:
        """
        Validate generated responses against field constraints.
        
        Args:
            responses: Generated field responses
            form_analysis: Form analysis results
            
        Returns:
            Dictionary mapping field IDs to validation results
        """
        validation_results = {}
        
        for field in form_analysis.fields:
            field_id = field.element_id
            if field_id not in responses:
                validation_results[field_id] = not field.required
                continue
            
            value = responses[field_id]
            is_valid = True
            
            # Basic validation based on field type
            if field.field_type == 'email':
                is_valid = '@' in value and '.' in value
            elif field.field_type == 'phone':
                is_valid = any(char.isdigit() for char in value)
            elif field.required and not value.strip():
                is_valid = False
            
            validation_results[field_id] = is_valid
        
        return validation_results
    
    def _create_form_analysis_prompt(self, form_html: str, page_url: str) -> str:
        """Create prompt for form structure analysis."""
        return f"""
        Analyze the following HTML form and provide a structured analysis in JSON format.
        
        Page URL: {page_url}
        
        Form HTML:
        {form_html}
        
        Please provide analysis in this JSON format:
        {{
            "form_type": "job_application|contact_form|other",
            "confidence": 0.0-1.0,
            "requires_manual_review": boolean,
            "manual_review_reason": "reason if manual review needed",
            "fields": [
                {{
                    "element_id": "field_id_or_name",
                    "field_type": "text|email|select|textarea|file|checkbox|radio",
                    "label": "field_label_or_placeholder",
                    "required": boolean,
                    "options": ["option1", "option2"] // for select/radio fields only
                }}
            ]
        }}
        
        Focus on identifying:
        1. Input fields, textareas, select dropdowns, file uploads
        2. Required vs optional fields
        3. Field labels and purposes
        4. Any complex validation requirements
        """
    
    def _create_response_generation_prompt(self, form_analysis: FormAnalysis, resume_data: ResumeData, question_responses=None) -> str:
        """Create prompt for generating field responses."""
        resume_summary = {
            "personal": resume_data.personal_info,
            "experience": resume_data.work_experience[:3],  # Top 3 experiences
            "education": resume_data.education,
            "skills": resume_data.skills[:10]  # Top 10 skills
        }
        
        fields_info = []
        for field in form_analysis.fields:
            fields_info.append({
                "id": field.element_id,
                "type": field.field_type,
                "label": field.label,
                "required": field.required,
                "options": field.options
            })
        
        # Default question responses if not provided
        default_responses = {
            "visa_sponsorship": "Yes",
            "work_authorization": "Yes", 
            "background_check": "Yes",
            "drug_test": "Yes",
            "relocate": "Yes",
            "travel": "Yes",
            "over_18": "Yes",
            "us_citizen": "No"
        }
        
        if question_responses:
            default_responses.update({
                "visa_sponsorship": question_responses.visa_sponsorship_required,
                "work_authorization": question_responses.legally_authorized_to_work,
                "background_check": question_responses.background_check_consent,
                "drug_test": question_responses.drug_test_consent,
                "relocate": question_responses.willing_to_relocate,
                "travel": question_responses.willing_to_travel,
                "over_18": question_responses.over_18_years_old,
                "us_citizen": question_responses.us_citizen_or_permanent_resident
            })
        
        return f"""
        Generate appropriate responses for job application form fields based on the provided resume data.
        
        Resume Data:
        {json.dumps(resume_summary, indent=2)}
        
        Form Fields:
        {json.dumps(fields_info, indent=2)}
        
        Default Question Responses:
        {json.dumps(default_responses, indent=2)}
        
        Please provide responses in this JSON format:
        {{
            "field_id": {{
                "value": "suggested_value",
                "confidence": 0.0-1.0,
                "reasoning": "why this value was chosen"
            }}
        }}
        
        Guidelines:
        1. Use exact information from resume data when available
        2. For experience fields, provide concise summaries
        3. For motivation/cover letter fields, create brief, relevant responses
        4. For select fields, choose the most appropriate option
        5. Leave file upload fields empty (handled separately)
        6. For Yes/No questions, use the provided default responses:
           - Visa sponsorship questions: "{default_responses['visa_sponsorship']}"
           - Work authorization questions: "{default_responses['work_authorization']}"
           - Background check questions: "{default_responses['background_check']}"
           - Drug test questions: "{default_responses['drug_test']}"
           - Relocation questions: "{default_responses['relocate']}"
           - Travel questions: "{default_responses['travel']}"
           - Age verification (over 18): "{default_responses['over_18']}"
           - US citizenship questions: "{default_responses['us_citizen']}"
        7. For radio buttons with Yes/No options, select the appropriate option based on the question type
        8. For checkbox fields, check them if they represent agreement or positive responses
        9. Ensure responses match field types and constraints
        10. Match questions to the appropriate default response based on keywords in the field label
        """
    
    def _parse_analysis_response(self, response_text: str) -> Dict[str, Any]:
        """Parse the AI response for form analysis."""
        try:
            # Extract JSON from response (handle markdown code blocks)
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                json_text = response_text[start:end].strip()
            elif '```' in response_text:
                # Handle cases where JSON is in code blocks without 'json' label
                start = response_text.find('```') + 3
                end = response_text.find('```', start)
                json_text = response_text[start:end].strip()
            else:
                json_text = response_text.strip()
            
            # Try to find JSON object in the text if direct parsing fails
            if not json_text.startswith('{'):
                # Look for JSON object in the text
                start_brace = json_text.find('{')
                if start_brace != -1:
                    # Find the matching closing brace
                    brace_count = 0
                    end_brace = start_brace
                    for i, char in enumerate(json_text[start_brace:], start_brace):
                        if char == '{':
                            brace_count += 1
                        elif char == '}':
                            brace_count -= 1
                            if brace_count == 0:
                                end_brace = i + 1
                                break
                    json_text = json_text[start_brace:end_brace]
            
            parsed_data = json.loads(json_text)
            
            # Validate the parsed data has required fields
            if 'fields' not in parsed_data:
                logger.warning("Parsed response missing 'fields' key, adding empty fields")
                parsed_data['fields'] = []
            
            return parsed_data
            
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse analysis response: {e}")
            logger.debug(f"Response text: {response_text[:500]}...")  # Log first 500 chars for debugging
            return {"fields": [], "form_type": "unknown", "confidence": 0.0}
        except Exception as e:
            logger.error(f"Unexpected error parsing analysis response: {e}")
            return {"fields": [], "form_type": "unknown", "confidence": 0.0}
    
    def _parse_response_generation(self, response_text: str) -> Dict[str, Dict[str, Any]]:
        """Parse the AI response for field value generation."""
        try:
            # Extract JSON from response (handle markdown code blocks)
            if '```json' in response_text:
                start = response_text.find('```json') + 7
                end = response_text.find('```', start)
                json_text = response_text[start:end].strip()
            else:
                json_text = response_text.strip()
            
            return json.loads(json_text)
        except json.JSONDecodeError as e:
            logger.error(f"Failed to parse response generation: {e}")
            return {}
    
    def _create_form_fields(self, fields_data: List[Dict[str, Any]]) -> List[FormField]:
        """Create FormField objects from analysis data."""
        form_fields = []
        
        for field_data in fields_data:
            form_field = FormField(
                element_id=field_data.get('element_id', ''),
                field_type=field_data.get('field_type', 'text'),
                label=field_data.get('label', ''),
                required=field_data.get('required', False),
                options=field_data.get('options', [])
            )
            form_fields.append(form_field)
        
        return form_fields