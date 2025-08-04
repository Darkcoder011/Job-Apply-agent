"""Resume Data Manager for loading and managing resume information."""

import json
import logging
import os
from typing import Dict, List, Any, Optional
from .models import ResumeData


class ResumeDataManager:
    """Manages loading and processing of resume data."""
    
    def __init__(self, config_file: str = "resume_config.json"):
        """Initialize the Resume Data Manager.
        
        Args:
            config_file: Path to the resume configuration file
        """
        self.config_file = config_file
        self.resume_data: Optional[ResumeData] = None
        self.logger = logging.getLogger(__name__)
        
        # Field mapping for common form fields
        self.field_mapping = {
            'name': ['name', 'full_name', 'fullname', 'first_name', 'last_name'],
            'email': ['email', 'email_address', 'e_mail'],
            'phone': ['phone', 'phone_number', 'telephone', 'mobile'],
            'address': ['address', 'location', 'city', 'state', 'country'],
            'linkedin': ['linkedin', 'linkedin_url', 'linkedin_profile'],
            'experience': ['experience', 'work_experience', 'employment'],
            'education': ['education', 'degree', 'university', 'school'],
            'skills': ['skills', 'technical_skills', 'competencies']
        }
    
    def load_resume_data(self) -> bool:
        """Load resume information from configuration file.
        
        Returns:
            bool: True if loading successful, False otherwise
        """
        try:
            if not os.path.exists(self.config_file):
                self.logger.error(f"Resume config file not found: {self.config_file}")
                self._create_sample_config()
                return False
            
            with open(self.config_file, 'r', encoding='utf-8') as f:
                config_data = json.load(f)
            
            # Validate required fields
            required_fields = ['personal', 'experience', 'education', 'skills', 'resume_file_path']
            for field in required_fields:
                if field not in config_data:
                    self.logger.error(f"Missing required field in config: {field}")
                    return False
            
            # Create ResumeData object
            self.resume_data = ResumeData(
                personal_info=config_data['personal'],
                work_experience=config_data['experience'],
                education=config_data['education'],
                skills=config_data['skills'],
                resume_file_path=config_data['resume_file_path']
            )
            
            self.logger.info("Successfully loaded resume data")
            return True
            
        except json.JSONDecodeError as e:
            self.logger.error(f"Invalid JSON in config file: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Error loading resume data: {e}")
            return False
    
    def extract_personal_info(self) -> Dict[str, str]:
        """Extract basic personal information.
        
        Returns:
            Dict[str, str]: Personal information dictionary
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return {}
        
        return self.resume_data.personal_info.copy()
    
    def get_work_experience(self) -> List[Dict[str, str]]:
        """Retrieve formatted work experience.
        
        Returns:
            List[Dict[str, str]]: List of work experience entries
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return []
        
        return self.resume_data.work_experience.copy()
    
    def get_education_info(self) -> List[Dict[str, str]]:
        """Retrieve education details.
        
        Returns:
            List[Dict[str, str]]: List of education entries
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return []
        
        return self.resume_data.education.copy()
    
    def get_skills_list(self) -> List[str]:
        """Retrieve skills and competencies.
        
        Returns:
            List[str]: List of skills
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return []
        
        return self.resume_data.skills.copy()
    
    def map_to_field(self, field_name: str, field_type: str = "text") -> str:
        """Map resume data to specific form fields.
        
        Args:
            field_name: Name or identifier of the form field
            field_type: Type of the form field
            
        Returns:
            str: Appropriate value for the field
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return ""
        
        field_name_lower = field_name.lower()
        
        # Check personal information fields
        for key, variations in self.field_mapping.items():
            if any(variation in field_name_lower for variation in variations):
                if key == 'name':
                    return self.resume_data.get_personal_field('name')
                elif key == 'email':
                    return self.resume_data.get_personal_field('email')
                elif key == 'phone':
                    return self.resume_data.get_personal_field('phone')
                elif key == 'address':
                    return self.resume_data.get_personal_field('address')
                elif key == 'linkedin':
                    return self.resume_data.get_personal_field('linkedin')
                elif key == 'experience':
                    latest_exp = self.resume_data.get_latest_experience()
                    return latest_exp.get('description', '')
                elif key == 'education':
                    return self.resume_data.get_education_summary()
                elif key == 'skills':
                    return self.resume_data.get_skills_string()
        
        # If no mapping found, return empty string
        self.logger.warning(f"No mapping found for field: {field_name}")
        return ""
    
    def get_resume_file_path(self) -> str:
        """Get the path to the resume file.
        
        Returns:
            str: Path to resume file
        """
        if not self.resume_data:
            self.logger.error("Resume data not loaded. Call load_resume_data() first.")
            return ""
        
        return self.resume_data.resume_file_path
    
    def _create_sample_config(self):
        """Create a sample configuration file for reference."""
        sample_config = {
            "personal": {
                "name": "John Doe",
                "email": "john.doe@email.com",
                "phone": "+1-555-0123",
                "address": "123 Main St, City, State 12345",
                "linkedin": "https://linkedin.com/in/johndoe"
            },
            "experience": [
                {
                    "company": "Tech Company Inc.",
                    "position": "Software Engineer",
                    "duration": "2020-2023",
                    "description": "Developed web applications using Python and JavaScript"
                },
                {
                    "company": "Previous Company",
                    "position": "Junior Developer",
                    "duration": "2018-2020",
                    "description": "Worked on mobile applications and APIs"
                }
            ],
            "education": [
                {
                    "institution": "University of Technology",
                    "degree": "Bachelor of Science in Computer Science",
                    "year": "2018"
                }
            ],
            "skills": [
                "Python",
                "JavaScript",
                "React",
                "Node.js",
                "SQL",
                "Git"
            ],
            "resume_file_path": "resume.pdf"
        }
        
        try:
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(sample_config, f, indent=2)
            self.logger.info(f"Created sample config file: {self.config_file}")
        except Exception as e:
            self.logger.error(f"Error creating sample config: {e}")