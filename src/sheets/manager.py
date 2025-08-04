"""Google Sheets Manager for job application automation."""

import json
import logging
from typing import List, Dict, Any, Optional
from googleapiclient.discovery import build
from google.oauth2 import service_account
from google.auth.exceptions import GoogleAuthError


class GoogleSheetsManager:
    """Manages Google Sheets operations for job URLs and application tracking."""
    
    # Sheet IDs from requirements
    JOB_URLS_SHEET_ID = "1EAvjACBdudDdHyq5yXBa3WyrRqYwMR8MBzbtRo9w1Qo"
    TRACKING_SHEET_ID = "1JbJYOBLlPgHn29RDFncTTUIw9Rk39B7Rs4PRPGNKgLQ"
    
    def __init__(self, service_account_file: str = "new.json"):
        """Initialize the Google Sheets Manager.
        
        Args:
            service_account_file: Path to the service account JSON file
        """
        self.service_account_file = service_account_file
        self.service = None
        self.logger = logging.getLogger(__name__)
        
    def authenticate(self) -> bool:
        """Authenticate with Google Sheets API using service account credentials.
        
        Returns:
            bool: True if authentication successful, False otherwise
        """
        try:
            # Define the scopes
            scopes = ['https://www.googleapis.com/auth/spreadsheets']
            
            # Load credentials from service account file
            credentials = service_account.Credentials.from_service_account_file(
                self.service_account_file, scopes=scopes
            )
            
            # Build the service
            self.service = build('sheets', 'v4', credentials=credentials)
            self.logger.info("Successfully authenticated with Google Sheets API")
            return True
            
        except FileNotFoundError:
            self.logger.error(f"Service account file not found: {self.service_account_file}")
            return False
        except GoogleAuthError as e:
            self.logger.error(f"Google authentication error: {e}")
            return False
        except Exception as e:
            self.logger.error(f"Unexpected error during authentication: {e}")
            return False
    
    def read_job_urls(self, sheet_range: str = "B:B") -> List[str]:
        """Read job URLs from the source spreadsheet.
        
        Args:
            sheet_range: Range to read from (default: column A)
            
        Returns:
            List[str]: List of job URLs
        """
        if not self.service:
            self.logger.error("Not authenticated. Call authenticate() first.")
            return []
            
        try:
            # Read data from the sheet
            result = self.service.spreadsheets().values().get(
                spreadsheetId=self.JOB_URLS_SHEET_ID,
                range=sheet_range
            ).execute()
            
            values = result.get('values', [])
            
            if not values:
                self.logger.warning("No job URLs found in the spreadsheet")
                return []
            
            # Extract URLs and filter out empty cells
            urls = []
            for row in values:
                if row and row[0].strip():  # Check if cell is not empty
                    url = row[0].strip()
                    if url.startswith(('http://', 'https://')):
                        urls.append(url)
                    else:
                        self.logger.warning(f"Invalid URL format: {url}")
            
            self.logger.info(f"Successfully read {len(urls)} job URLs")
            return urls
            
        except Exception as e:
            self.logger.error(f"Error reading job URLs: {e}")
            return []
    
    def write_application_result(self, application_data: Dict[str, Any], 
                               sheet_range: str = "A:F") -> bool:
        """Write application result to the tracking spreadsheet.
        
        Args:
            application_data: Dictionary containing application details
            sheet_range: Range to write to
            
        Returns:
            bool: True if write successful, False otherwise
        """
        if not self.service:
            self.logger.error("Not authenticated. Call authenticate() first.")
            return False
            
        try:
            # Prepare the row data
            row_data = [
                application_data.get('url', ''),
                application_data.get('company_name', ''),
                application_data.get('position_title', ''),
                application_data.get('application_date', ''),
                application_data.get('status', ''),
                application_data.get('error_message', '')
            ]
            
            # Append the data to the sheet
            body = {
                'values': [row_data]
            }
            
            result = self.service.spreadsheets().values().append(
                spreadsheetId=self.TRACKING_SHEET_ID,
                range=sheet_range,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            self.logger.info(f"Successfully wrote application result for {application_data.get('url', 'unknown')}")
            return True
            
        except Exception as e:
            self.logger.error(f"Error writing application result: {e}")
            return False
    
    def get_sheet_data(self, sheet_id: str, sheet_range: str) -> List[List[str]]:
        """Generic method for reading sheet data.
        
        Args:
            sheet_id: ID of the spreadsheet
            sheet_range: Range to read from
            
        Returns:
            List[List[str]]: Sheet data as list of rows
        """
        if not self.service:
            self.logger.error("Not authenticated. Call authenticate() first.")
            return []
            
        try:
            result = self.service.spreadsheets().values().get(
                spreadsheetId=sheet_id,
                range=sheet_range
            ).execute()
            
            return result.get('values', [])
            
        except Exception as e:
            self.logger.error(f"Error reading sheet data: {e}")
            return []
    
    def append_sheet_data(self, sheet_id: str, sheet_range: str, 
                         data: List[List[str]]) -> bool:
        """Generic method for appending data to sheets.
        
        Args:
            sheet_id: ID of the spreadsheet
            sheet_range: Range to append to
            data: Data to append as list of rows
            
        Returns:
            bool: True if append successful, False otherwise
        """
        if not self.service:
            self.logger.error("Not authenticated. Call authenticate() first.")
            return False
            
        try:
            body = {
                'values': data
            }
            
            result = self.service.spreadsheets().values().append(
                spreadsheetId=sheet_id,
                range=sheet_range,
                valueInputOption='RAW',
                body=body
            ).execute()
            
            self.logger.info(f"Successfully appended {len(data)} rows to sheet")
            return True
            
        except Exception as e:
            self.logger.error(f"Error appending sheet data: {e}")
            return False