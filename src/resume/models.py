"""Data models for resume information."""

from dataclasses import dataclass
from typing import Dict, List, Any


@dataclass
class ResumeData:
    """Data class for storing resume information."""
    
    personal_info: Dict[str, str]
    work_experience: List[Dict[str, str]]
    education: List[Dict[str, str]]
    skills: List[str]
    resume_file_path: str
    
    def get_personal_field(self, field_name: str) -> str:
        """Get a personal information field value.
        
        Args:
            field_name: Name of the field to retrieve
            
        Returns:
            str: Field value or empty string if not found
        """
        return self.personal_info.get(field_name, "")
    
    def get_latest_experience(self) -> Dict[str, str]:
        """Get the most recent work experience entry.
        
        Returns:
            Dict[str, str]: Latest work experience or empty dict
        """
        if self.work_experience:
            return self.work_experience[0]
        return {}
    
    def get_education_summary(self) -> str:
        """Get a summary of education information.
        
        Returns:
            str: Formatted education summary
        """
        if not self.education:
            return ""
        
        education_parts = []
        for edu in self.education:
            degree = edu.get('degree', '')
            institution = edu.get('institution', '')
            year = edu.get('year', '')
            
            if degree and institution:
                edu_str = f"{degree} from {institution}"
                if year:
                    edu_str += f" ({year})"
                education_parts.append(edu_str)
        
        return "; ".join(education_parts)
    
    def get_skills_string(self) -> str:
        """Get skills as a comma-separated string.
        
        Returns:
            str: Comma-separated skills
        """
        return ", ".join(self.skills)
    
    def get_years_of_experience(self) -> int:
        """Calculate total years of experience.
        
        Returns:
            int: Total years of experience
        """
        # Simple calculation based on number of work experiences
        # In a real implementation, this would parse dates
        return len(self.work_experience)