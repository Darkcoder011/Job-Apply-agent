# Design Document

## Overview

The Job Application Automation system is a Python-based AI agent that automates the job application process by reading job URLs from Google Sheets, intelligently filling out application forms using browser automation, and tracking submissions. The system integrates browser-use library for web automation, Google Gemini API for intelligent form analysis, and Google Sheets API for data management.

## Architecture

The system follows a modular architecture with clear separation of concerns:

```mermaid
graph TB
    A[Main Application] --> B[Google Sheets Manager]
    A --> C[Browser Automation Engine]
    A --> D[AI Form Analyzer]
    A --> E[Resume Data Manager]
    A --> F[Application Tracker]
    
    B --> G[Google Sheets API]
    C --> H[browser-use Library]
    C --> I[Playwright/Chromium]
    D --> J[Google Gemini API]
    F --> K[Logging System]
    
    subgraph "External Services"
        G
        J
        L[Job Application Sites]
    end
    
    C --> L
```

## Components and Interfaces

### 1. Main Application Controller
**Purpose:** Orchestrates the entire job application process
**Key Methods:**
- `run_automation()`: Main entry point that coordinates all components
- `process_job_urls()`: Iterates through job URLs and processes each application
- `handle_errors()`: Centralized error handling and recovery

### 2. Google Sheets Manager
**Purpose:** Handles all Google Sheets operations for reading job URLs and writing application results
**Key Methods:**
- `authenticate()`: Authenticates using service account credentials
- `read_job_urls()`: Reads job URLs from the source spreadsheet
- `write_application_result()`: Records application results to tracking spreadsheet
- `get_sheet_data()`: Generic method for reading sheet data
- `append_sheet_data()`: Generic method for appending data to sheets

**Configuration:**
- Source Sheet ID: `1EAvjACBdudDdHyq5yXBa3WyrRqYwMR8MBzbtRo9w1Qo`
- Tracking Sheet ID: `1JbJYOBLlPgHn29RDFncTTUIw9Rk39B7Rs4PRPGNKgLQ`
- Service Account: `new.json`

### 3. Browser Automation Engine
**Purpose:** Handles web navigation and form interaction using browser-use library
**Key Methods:**
- `initialize_browser()`: Sets up browser instance with appropriate configuration
- `navigate_to_url()`: Navigates to job application pages
- `find_application_form()`: Locates job application forms on pages
- `fill_form_fields()`: Fills form fields based on AI analysis
- `submit_application()`: Submits the completed application
- `handle_file_uploads()`: Manages resume file uploads
- `take_screenshot()`: Captures screenshots for debugging

**Browser Configuration:**
- Engine: Playwright with Chromium
- Headless: Configurable (default: False for debugging)
- User Agent: Randomized to avoid detection
- Delays: Human-like timing between actions

### 4. AI Form Analyzer
**Purpose:** Uses Google Gemini API to analyze forms and determine appropriate field values
**Key Methods:**
- `analyze_form_structure()`: Analyzes form HTML to identify field types and requirements
- `generate_field_responses()`: Creates appropriate responses for form fields based on resume data
- `classify_field_type()`: Determines the type of information required for each field
- `validate_responses()`: Ensures generated responses are appropriate for field constraints

**AI Integration:**
- Model: Gemini 2.5 Flash
- API Key: `AIzaSyCmzKR1lhC7eL0mOCLOl_nZrT7CTcbZBYE`
- Thinking Budget: Unlimited (-1)
- Temperature: Configurable for response creativity

### 5. Resume Data Manager
**Purpose:** Manages user resume information and maps it to application fields
**Key Methods:**
- `load_resume_data()`: Loads resume information from configuration
- `extract_personal_info()`: Extracts basic personal information
- `get_work_experience()`: Retrieves formatted work experience
- `get_education_info()`: Retrieves education details
- `get_skills_list()`: Retrieves skills and competencies
- `map_to_field()`: Maps resume data to specific form fields

**Data Structure:**
```python
{
    "personal": {
        "name": str,
        "email": str,
        "phone": str,
        "address": str,
        "linkedin": str
    },
    "experience": [
        {
            "company": str,
            "position": str,
            "duration": str,
            "description": str
        }
    ],
    "education": [
        {
            "institution": str,
            "degree": str,
            "year": str
        }
    ],
    "skills": [str],
    "resume_file_path": str
}
```

### 6. Application Tracker
**Purpose:** Tracks application progress and maintains detailed logs
**Key Methods:**
- `log_application_start()`: Records when an application process begins
- `log_application_success()`: Records successful application submission
- `log_application_failure()`: Records failed applications with error details
- `generate_summary_report()`: Creates summary of all applications processed
- `save_screenshot()`: Saves screenshots for debugging purposes

## Data Models

### JobApplication
```python
@dataclass
class JobApplication:
    url: str
    company_name: str = ""
    position_title: str = ""
    application_date: datetime = None
    status: str = "pending"  # pending, success, failed
    error_message: str = ""
    screenshot_path: str = ""
```

### ResumeData
```python
@dataclass
class ResumeData:
    personal_info: Dict[str, str]
    work_experience: List[Dict[str, str]]
    education: List[Dict[str, str]]
    skills: List[str]
    resume_file_path: str
```

### FormField
```python
@dataclass
class FormField:
    element_id: str
    field_type: str  # text, email, select, textarea, file
    label: str
    required: bool
    current_value: str = ""
    suggested_value: str = ""
```

## Error Handling

### Error Categories
1. **Network Errors**: Connection timeouts, DNS failures
2. **Authentication Errors**: Google API authentication failures
3. **Browser Errors**: Page load failures, element not found
4. **AI API Errors**: Gemini API rate limits, invalid responses
5. **Form Submission Errors**: Validation failures, CAPTCHA challenges

### Error Recovery Strategies
- **Retry Logic**: Exponential backoff for transient failures
- **Graceful Degradation**: Continue with next application if one fails
- **Manual Intervention Points**: Pause for CAPTCHA or complex forms
- **State Persistence**: Save progress to allow resumption after failures

### Logging Strategy
- **Structured Logging**: JSON format with consistent fields
- **Log Levels**: DEBUG, INFO, WARNING, ERROR, CRITICAL
- **Screenshot Capture**: Automatic screenshots on errors
- **Progress Tracking**: Detailed progress information for monitoring

## Testing Strategy

### Unit Testing
- **Google Sheets Manager**: Mock Google Sheets API responses
- **Resume Data Manager**: Test data parsing and field mapping
- **AI Form Analyzer**: Mock Gemini API responses
- **Application Tracker**: Test logging and data persistence

### Integration Testing
- **End-to-End Flow**: Test complete application process with test job URLs
- **Google Sheets Integration**: Test reading from and writing to actual sheets
- **Browser Automation**: Test form filling on sample job application pages
- **AI Integration**: Test form analysis with real Gemini API calls

### Test Data Management
- **Mock Job URLs**: Create test URLs that don't submit real applications
- **Sample Forms**: HTML forms with various field types for testing
- **Test Resume Data**: Sanitized resume information for testing
- **Test Sheets**: Separate Google Sheets for testing purposes

### Performance Testing
- **Concurrent Applications**: Test handling multiple applications
- **Rate Limiting**: Test API rate limit handling
- **Memory Usage**: Monitor memory consumption during long runs
- **Browser Resource Management**: Test browser instance cleanup

## Security Considerations

### Credential Management
- **Service Account Key**: Secure storage of Google service account credentials
- **API Keys**: Environment variable storage for API keys
- **Resume Data**: Secure handling of personal information
- **Access Scopes**: Minimal required permissions for Google Sheets access

### Data Privacy
- **PII Handling**: Secure processing of personally identifiable information
- **Log Sanitization**: Remove sensitive data from logs
- **Temporary Files**: Secure cleanup of temporary files and screenshots
- **Data Retention**: Configurable retention policies for application data

### Anti-Detection Measures
- **Human-like Behavior**: Random delays and mouse movements
- **User Agent Rotation**: Vary browser fingerprints
- **Rate Limiting**: Respect site rate limits and robots.txt
- **Session Management**: Proper cookie and session handling