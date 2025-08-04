"""Application Tracker for detailed logging and Google Sheets integration."""

import logging
import json
import os
from datetime import datetime
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
from src.sheets.manager import GoogleSheetsManager
from src.utils.error_handling import handle_exceptions, ErrorContext
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

@dataclass
class JobApplication:
    """Represents a job application with all relevant details."""
    url: str
    company_name: str = ""
    position_title: str = ""
    application_date: datetime = None
    status: str = "pending"  # pending, success, failed
    error_message: str = ""
    screenshot_path: str = ""
    form_fields_filled: int = 0
    manual_intervention_required: bool = False
    
    def __post_init__(self):
        """Set default application date if not provided."""
        if self.application_date is None:
            self.application_date = datetime.now()
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary for serialization."""
        data = asdict(self)
        # Convert datetime to string for JSON serialization
        if isinstance(data['application_date'], datetime):
            data['application_date'] = data['application_date'].isoformat()
        return data
    
    def to_sheets_row(self) -> List[str]:
        """Convert to list format for Google Sheets."""
        return [
            self.url,
            self.company_name,
            self.position_title,
            self.application_date.strftime("%Y-%m-%d %H:%M:%S") if self.application_date else "",
            self.status,
            self.error_message
        ]

class ApplicationTracker:
    """Tracks application progress and maintains detailed logs."""
    
    def __init__(self, sheets_manager: GoogleSheetsManager, 
                 session_log_file: str = None):
        """Initialize the Application Tracker.
        
        Args:
            sheets_manager: Google Sheets manager instance
            session_log_file: Path to session log file
        """
        self.sheets_manager = sheets_manager
        self.session_log_file = session_log_file
        self.applications: List[JobApplication] = []
        self.screenshots_dir = "screenshots"
        
        # Ensure screenshots directory exists
        os.makedirs(self.screenshots_dir, exist_ok=True)
        
        # Initialize tracking sheet headers if needed
        self._initialize_tracking_sheet()
    
    @handle_exceptions(logger=logger, reraise=False, default_return=False)
    def _initialize_tracking_sheet(self) -> bool:
        """Initialize the tracking sheet with headers if empty."""
        try:
            # Check if sheet has headers
            existing_data = self.sheets_manager.get_sheet_data(
                self.sheets_manager.TRACKING_SHEET_ID, 
                "A1:F1"
            )
            
            if not existing_data:
                # Add headers
                headers = [
                    ["URL", "Company", "Position", "Date", "Status", "Error Message"]
                ]
                success = self.sheets_manager.append_sheet_data(
                    self.sheets_manager.TRACKING_SHEET_ID,
                    "A1:F1",
                    headers
                )
                if success:
                    logger.info("Initialized tracking sheet with headers")
                return success
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to initialize tracking sheet: {e}")
            return False
    
    def log_application_start(self, url: str) -> JobApplication:
        """Record when an application process begins.
        
        Args:
            url: Job application URL
            
        Returns:
            JobApplication: Created application record
        """
        with ErrorContext("Starting application tracking", logger):
            application = JobApplication(
                url=url,
                status="pending",
                application_date=datetime.now()
            )
            
            self.applications.append(application)
            logger.info(f"Started tracking application for: {url}")
            
            return application
    
    def log_application_success(self, application: JobApplication, 
                              company_name: str = "", position_title: str = "",
                              fields_filled: int = 0) -> bool:
        """Record successful application submission.
        
        Args:
            application: Application record to update
            company_name: Name of the company
            position_title: Job position title
            fields_filled: Number of form fields filled
            
        Returns:
            bool: True if logging successful
        """
        with ErrorContext("Logging application success", logger):
            # Update application record
            application.status = "success"
            application.company_name = company_name
            application.position_title = position_title
            application.form_fields_filled = fields_filled
            application.error_message = ""
            
            # Write to Google Sheets
            success = self._write_to_sheets(application)
            
            if success:
                logger.info(
                    f"Successfully logged application: {company_name} - {position_title}"
                )
            
            return success
    
    def log_application_failure(self, application: JobApplication, 
                              error_message: str, company_name: str = "",
                              position_title: str = "", screenshot_path: str = "") -> bool:
        """Record failed applications with error details.
        
        Args:
            application: Application record to update
            error_message: Description of the error
            company_name: Name of the company (if available)
            position_title: Job position title (if available)
            screenshot_path: Path to error screenshot
            
        Returns:
            bool: True if logging successful
        """
        with ErrorContext("Logging application failure", logger):
            # Update application record
            application.status = "failed"
            application.company_name = company_name
            application.position_title = position_title
            application.error_message = error_message
            application.screenshot_path = screenshot_path
            
            # Write to Google Sheets
            success = self._write_to_sheets(application)
            
            if success:
                logger.error(
                    f"Logged application failure: {application.url} - {error_message}"
                )
            
            return success
    
    def save_screenshot(self, filename: str, description: str = "") -> str:
        """Save screenshots for debugging purposes.
        
        Args:
            filename: Base filename for screenshot
            description: Description of the screenshot
            
        Returns:
            str: Path to saved screenshot
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            screenshot_filename = f"{filename}_{timestamp}.png"
            screenshot_path = os.path.join(self.screenshots_dir, screenshot_filename)
            
            # Log screenshot info (actual screenshot saving handled by browser)
            logger.info(f"Screenshot saved: {screenshot_path} - {description}")
            
            return screenshot_path
            
        except Exception as e:
            logger.error(f"Failed to save screenshot: {e}")
            return ""
    
    def generate_summary_report(self) -> Dict[str, Any]:
        """Create summary of all applications processed.
        
        Returns:
            Dict[str, Any]: Summary report data
        """
        with ErrorContext("Generating summary report", logger):
            total_applications = len(self.applications)
            successful_applications = len([app for app in self.applications if app.status == "success"])
            failed_applications = len([app for app in self.applications if app.status == "failed"])
            pending_applications = len([app for app in self.applications if app.status == "pending"])
            
            success_rate = (successful_applications / total_applications * 100) if total_applications > 0 else 0
            
            summary = {
                "session_start": min([app.application_date for app in self.applications]) if self.applications else None,
                "session_end": datetime.now(),
                "total_applications": total_applications,
                "successful_applications": successful_applications,
                "failed_applications": failed_applications,
                "pending_applications": pending_applications,
                "success_rate": round(success_rate, 2),
                "applications": [app.to_dict() for app in self.applications]
            }
            
            # Save summary to file
            self._save_summary_to_file(summary)
            
            logger.info(
                f"Summary: {successful_applications}/{total_applications} applications successful "
                f"({success_rate:.1f}% success rate)"
            )
            
            return summary
    
    def get_application_by_url(self, url: str) -> Optional[JobApplication]:
        """Get application record by URL.
        
        Args:
            url: Job application URL
            
        Returns:
            JobApplication: Application record if found, None otherwise
        """
        for application in self.applications:
            if application.url == url:
                return application
        return None
    
    def get_successful_applications(self) -> List[JobApplication]:
        """Get all successful applications.
        
        Returns:
            List[JobApplication]: List of successful applications
        """
        return [app for app in self.applications if app.status == "success"]
    
    def get_failed_applications(self) -> List[JobApplication]:
        """Get all failed applications.
        
        Returns:
            List[JobApplication]: List of failed applications
        """
        return [app for app in self.applications if app.status == "failed"]
    
    def _write_to_sheets(self, application: JobApplication) -> bool:
        """Write application data to Google Sheets.
        
        Args:
            application: Application record to write
            
        Returns:
            bool: True if write successful
        """
        try:
            application_data = {
                'url': application.url,
                'company_name': application.company_name,
                'position_title': application.position_title,
                'application_date': application.application_date.strftime("%Y-%m-%d %H:%M:%S"),
                'status': application.status,
                'error_message': application.error_message
            }
            
            return self.sheets_manager.write_application_result(application_data)
            
        except Exception as e:
            logger.error(f"Failed to write to sheets: {e}")
            return False
    
    def _save_summary_to_file(self, summary: Dict[str, Any]) -> None:
        """Save summary report to JSON file.
        
        Args:
            summary: Summary data to save
        """
        try:
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            summary_file = f"logs/application_summary_{timestamp}.json"
            
            # Ensure logs directory exists
            os.makedirs("logs", exist_ok=True)
            
            # Convert datetime objects to strings for JSON serialization
            summary_copy = summary.copy()
            if summary_copy['session_start']:
                summary_copy['session_start'] = summary_copy['session_start'].isoformat()
            summary_copy['session_end'] = summary_copy['session_end'].isoformat()
            
            with open(summary_file, 'w', encoding='utf-8') as f:
                json.dump(summary_copy, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Summary report saved to: {summary_file}")
            
        except Exception as e:
            logger.error(f"Failed to save summary report: {e}")