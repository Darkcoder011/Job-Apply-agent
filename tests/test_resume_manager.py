"""Unit tests for Resume Data Manager."""

import pytest
import json
import tempfile
import os
from unittest.mock import patch, mock_open

from src.resume.manager import ResumeDataManager
from src.resume.models import ResumeData


class TestResumeDataManager:
    """Test cases for ResumeDataManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.test_config_data = {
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
        self.manager = ResumeDataManager("test_resume_config.json")
    
    @patch("builtins.open", new_callable=mock_open)
    @patch("os.path.exists")
    def test_load_resume_data_success(self, mock_exists, mock_file):
        """Test successful loading of resume data."""
        mock_exists.return_value = True
        mock_file.return_value.read.return_value = json.dumps(self.test_config_data)
        
        result = self.manager.load_resume_data()
        
        assert result is True
        assert self.manager.resume_data is not None
        assert self.manager.resume_data.personal_info["name"] == "John Doe"
        assert len(self.manager.resume_data.work_experience) == 2
        assert len(self.manager.resume_data.education) == 1
        assert len(self.manager.resume_data.skills) == 6
    
    @patch("os.path.exists")
    def test_load_resume_data_file_not_found(self, mock_exists):
        """Test loading when config file doesn't exist."""
        mock_exists.return_value = False
        
        with patch.object(self.manager, '_create_sample_config') as mock_create:
            result = self.manager.load_resume_data()
            
            assert result is False
            mock_create.assert_called_once()
    
    @patch("builtins.open", new_callable=mock_open)
    @patch("os.path.exists")
    def test_load_resume_data_invalid_json(self, mock_exists, mock_file):
        """Test loading with invalid JSON."""
        mock_exists.return_value = True
        mock_file.return_value.read.return_value = "invalid json"
        
        result = self.manager.load_resume_data()
        
        assert result is False
        assert self.manager.resume_data is None
    
    @patch("builtins.open", new_callable=mock_open)
    @patch("os.path.exists")
    def test_load_resume_data_missing_required_fields(self, mock_exists, mock_file):
        """Test loading with missing required fields."""
        mock_exists.return_value = True
        incomplete_data = {"personal": {"name": "John"}}  # Missing other required fields
        mock_file.return_value.read.return_value = json.dumps(incomplete_data)
        
        result = self.manager.load_resume_data()
        
        assert result is False
        assert self.manager.resume_data is None
    
    def test_extract_personal_info_success(self):
        """Test successful extraction of personal info."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        personal_info = self.manager.extract_personal_info()
        
        assert personal_info["name"] == "John Doe"
        assert personal_info["email"] == "john.doe@email.com"
        assert personal_info["phone"] == "+1-555-0123"
    
    def test_extract_personal_info_not_loaded(self):
        """Test extraction when resume data not loaded."""
        personal_info = self.manager.extract_personal_info()
        
        assert personal_info == {}
    
    def test_get_work_experience_success(self):
        """Test successful retrieval of work experience."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        experience = self.manager.get_work_experience()
        
        assert len(experience) == 2
        assert experience[0]["company"] == "Tech Company Inc."
        assert experience[1]["company"] == "Previous Company"
    
    def test_get_education_info_success(self):
        """Test successful retrieval of education info."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        education = self.manager.get_education_info()
        
        assert len(education) == 1
        assert education[0]["institution"] == "University of Technology"
        assert education[0]["degree"] == "Bachelor of Science in Computer Science"
    
    def test_get_skills_list_success(self):
        """Test successful retrieval of skills list."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        skills = self.manager.get_skills_list()
        
        assert len(skills) == 6
        assert "Python" in skills
        assert "JavaScript" in skills
    
    def test_map_to_field_name(self):
        """Test field mapping for name field."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        result = self.manager.map_to_field("full_name")
        assert result == "John Doe"
        
        result = self.manager.map_to_field("name")
        assert result == "John Doe"
    
    def test_map_to_field_email(self):
        """Test field mapping for email field."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        result = self.manager.map_to_field("email_address")
        assert result == "john.doe@email.com"
    
    def test_map_to_field_skills(self):
        """Test field mapping for skills field."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        result = self.manager.map_to_field("technical_skills")
        expected = "Python, JavaScript, React, Node.js, SQL, Git"
        assert result == expected
    
    def test_map_to_field_unknown(self):
        """Test field mapping for unknown field."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        result = self.manager.map_to_field("unknown_field")
        assert result == ""
    
    def test_get_resume_file_path_success(self):
        """Test successful retrieval of resume file path."""
        # Set up resume data
        self.manager.resume_data = ResumeData(
            personal_info=self.test_config_data["personal"],
            work_experience=self.test_config_data["experience"],
            education=self.test_config_data["education"],
            skills=self.test_config_data["skills"],
            resume_file_path=self.test_config_data["resume_file_path"]
        )
        
        file_path = self.manager.get_resume_file_path()
        assert file_path == "resume.pdf"
    
    def test_get_resume_file_path_not_loaded(self):
        """Test retrieval when resume data not loaded."""
        file_path = self.manager.get_resume_file_path()
        assert file_path == ""


class TestResumeData:
    """Test cases for ResumeData dataclass."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.resume_data = ResumeData(
            personal_info={
                "name": "Jane Smith",
                "email": "jane@example.com",
                "phone": "+1-555-9876"
            },
            work_experience=[
                {
                    "company": "Current Company",
                    "position": "Senior Developer",
                    "duration": "2021-Present",
                    "description": "Leading development team"
                },
                {
                    "company": "Previous Company",
                    "position": "Developer",
                    "duration": "2019-2021",
                    "description": "Full-stack development"
                }
            ],
            education=[
                {
                    "institution": "Tech University",
                    "degree": "Master of Computer Science",
                    "year": "2019"
                },
                {
                    "institution": "State College",
                    "degree": "Bachelor of Science",
                    "year": "2017"
                }
            ],
            skills=["Python", "Java", "React", "Docker"],
            resume_file_path="jane_resume.pdf"
        )
    
    def test_get_personal_field_existing(self):
        """Test getting existing personal field."""
        result = self.resume_data.get_personal_field("name")
        assert result == "Jane Smith"
    
    def test_get_personal_field_missing(self):
        """Test getting missing personal field."""
        result = self.resume_data.get_personal_field("address")
        assert result == ""
    
    def test_get_latest_experience(self):
        """Test getting latest work experience."""
        latest = self.resume_data.get_latest_experience()
        assert latest["company"] == "Current Company"
        assert latest["position"] == "Senior Developer"
    
    def test_get_latest_experience_empty(self):
        """Test getting latest experience when none exists."""
        empty_resume = ResumeData(
            personal_info={},
            work_experience=[],
            education=[],
            skills=[],
            resume_file_path=""
        )
        
        latest = empty_resume.get_latest_experience()
        assert latest == {}
    
    def test_get_education_summary(self):
        """Test getting education summary."""
        summary = self.resume_data.get_education_summary()
        expected = "Master of Computer Science from Tech University (2019); Bachelor of Science from State College (2017)"
        assert summary == expected
    
    def test_get_education_summary_empty(self):
        """Test getting education summary when none exists."""
        empty_resume = ResumeData(
            personal_info={},
            work_experience=[],
            education=[],
            skills=[],
            resume_file_path=""
        )
        
        summary = empty_resume.get_education_summary()
        assert summary == ""
    
    def test_get_skills_string(self):
        """Test getting skills as string."""
        skills_str = self.resume_data.get_skills_string()
        assert skills_str == "Python, Java, React, Docker"
    
    def test_get_years_of_experience(self):
        """Test calculating years of experience."""
        years = self.resume_data.get_years_of_experience()
        assert years == 2  # Based on number of work experiences