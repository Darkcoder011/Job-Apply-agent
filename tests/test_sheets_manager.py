"""Unit tests for Google Sheets Manager."""

import pytest
from unittest.mock import Mock, patch, MagicMock
import json
import tempfile
import os

from src.sheets.manager import GoogleSheetsManager
from src.utils.error_handling import AuthenticationError


class TestGoogleSheetsManager:
    """Test cases for GoogleSheetsManager class."""
    
    def setup_method(self):
        """Set up test fixtures."""
        self.manager = GoogleSheetsManager("test_service_account.json")
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_authenticate_success(self, mock_build, mock_credentials):
        """Test successful authentication."""
        # Mock credentials and service
        mock_creds = Mock()
        mock_credentials.return_value = mock_creds
        mock_service = Mock()
        mock_build.return_value = mock_service
        
        # Test authentication
        result = self.manager.authenticate()
        
        # Assertions
        assert result is True
        assert self.manager.service == mock_service
        mock_credentials.assert_called_once()
        mock_build.assert_called_once_with('sheets', 'v4', credentials=mock_creds)
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    def test_authenticate_file_not_found(self, mock_credentials):
        """Test authentication with missing service account file."""
        mock_credentials.side_effect = FileNotFoundError("File not found")
        
        result = self.manager.authenticate()
        
        assert result is False
        assert self.manager.service is None
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_read_job_urls_success(self, mock_build, mock_credentials):
        """Test successful reading of job URLs."""
        # Set up authentication
        mock_service = Mock()
        self.manager.service = mock_service
        
        # Mock the API response
        mock_response = {
            'values': [
                ['https://example.com/job1'],
                ['https://example.com/job2'],
                [''],  # Empty cell
                ['invalid-url'],  # Invalid URL
                ['https://example.com/job3']
            ]
        }
        mock_service.spreadsheets().values().get().execute.return_value = mock_response
        
        # Test reading URLs
        urls = self.manager.read_job_urls()
        
        # Assertions
        expected_urls = [
            'https://example.com/job1',
            'https://example.com/job2',
            'https://example.com/job3'
        ]
        assert urls == expected_urls
    
    def test_read_job_urls_not_authenticated(self):
        """Test reading URLs without authentication."""
        urls = self.manager.read_job_urls()
        
        assert urls == []
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_read_job_urls_empty_sheet(self, mock_build, mock_credentials):
        """Test reading from empty sheet."""
        # Set up authentication
        mock_service = Mock()
        self.manager.service = mock_service
        
        # Mock empty response
        mock_response = {'values': []}
        mock_service.spreadsheets().values().get().execute.return_value = mock_response
        
        urls = self.manager.read_job_urls()
        
        assert urls == []
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_write_application_result_success(self, mock_build, mock_credentials):
        """Test successful writing of application result."""
        # Set up authentication
        mock_service = Mock()
        self.manager.service = mock_service
        
        # Mock the chain of calls
        mock_append = Mock()
        mock_append.execute.return_value = {}
        mock_service.spreadsheets().values().append.return_value = mock_append
        
        # Test data
        application_data = {
            'url': 'https://example.com/job1',
            'company_name': 'Test Company',
            'position_title': 'Software Engineer',
            'application_date': '2023-12-01',
            'status': 'success',
            'error_message': ''
        }
        
        result = self.manager.write_application_result(application_data)
        
        assert result is True
        mock_service.spreadsheets().values().append.assert_called_once()
    
    def test_write_application_result_not_authenticated(self):
        """Test writing result without authentication."""
        application_data = {
            'url': 'https://example.com/job1',
            'status': 'success'
        }
        
        result = self.manager.write_application_result(application_data)
        
        assert result is False
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_get_sheet_data_success(self, mock_build, mock_credentials):
        """Test successful generic sheet data reading."""
        # Set up authentication
        mock_service = Mock()
        self.manager.service = mock_service
        
        # Mock response
        mock_response = {
            'values': [
                ['Header1', 'Header2'],
                ['Data1', 'Data2'],
                ['Data3', 'Data4']
            ]
        }
        mock_service.spreadsheets().values().get().execute.return_value = mock_response
        
        data = self.manager.get_sheet_data('test_sheet_id', 'A1:B3')
        
        expected_data = [
            ['Header1', 'Header2'],
            ['Data1', 'Data2'],
            ['Data3', 'Data4']
        ]
        assert data == expected_data
    
    @patch('src.sheets.manager.service_account.Credentials.from_service_account_file')
    @patch('src.sheets.manager.build')
    def test_append_sheet_data_success(self, mock_build, mock_credentials):
        """Test successful generic sheet data appending."""
        # Set up authentication
        mock_service = Mock()
        self.manager.service = mock_service
        
        # Mock the chain of calls
        mock_append = Mock()
        mock_append.execute.return_value = {}
        mock_service.spreadsheets().values().append.return_value = mock_append
        
        test_data = [
            ['Row1Col1', 'Row1Col2'],
            ['Row2Col1', 'Row2Col2']
        ]
        
        result = self.manager.append_sheet_data('test_sheet_id', 'A:B', test_data)
        
        assert result is True
        mock_service.spreadsheets().values().append.assert_called_once()
    
    def test_sheet_ids_constants(self):
        """Test that sheet ID constants are correctly defined."""
        assert self.manager.JOB_URLS_SHEET_ID == "1EAvjACBdudDdHyq5yXBa3WyrRqYwMR8MBzbtRo9w1Qo"
        assert self.manager.TRACKING_SHEET_ID == "1JbJYOBLlPgHn29RDFncTTUIw9Rk39B7Rs4PRPGNKgLQ"