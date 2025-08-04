# 🤖 AI-Powered Job Application Automation System

An intelligent, end-to-end job application automation system that uses AI to analyze and fill job application forms automatically. The system reads job URLs from Google Sheets, navigates to job sites, analyzes forms using AI, fills them with personalized resume data, and tracks results.

## 🌟 Key Features

- **🧠 AI-Powered Form Analysis**: Uses OpenRouter API with GLM-4.5-Air model for intelligent form understanding
- **🔄 End-to-End Automation**: Complete workflow from URL reading to application submission
- **📊 Google Sheets Integration**: Reads job URLs and writes results to Google Sheets
- **🎯 Smart Form Handling**: Handles complex forms including radio buttons, dropdowns, file uploads, and CAPTCHAs
- **🕵️ Anti-Detection**: Human-like behavior with randomized delays and user agent rotation
- **📈 Comprehensive Tracking**: Detailed logging and success/failure analysis
- **🔧 Robust Error Handling**: Retry mechanisms and graceful degradation

## 🏗️ System Architecture

```mermaid
graph TB
    subgraph "Data Sources"
        GS[Google Sheets<br/>Job URLs]
        RC[Resume Config<br/>Personal Data]
    end
    
    subgraph "Core System"
        MC[Main Controller<br/>Orchestration]
        SM[Sheets Manager<br/>Data I/O]
        RM[Resume Manager<br/>Data Mapping]
        BAE[Browser Automation Engine<br/>Web Interaction]
        AFA[AI Form Analyzer<br/>OpenRouter GLM-4.5-Air]
        AT[Application Tracker<br/>Result Logging]
    end
    
    subgraph "External Services"
        OR[OpenRouter API<br/>GLM-4.5-Air Model]
        WS[Job Websites<br/>Application Forms]
        GSA[Google Sheets API<br/>Result Storage]
    end
    
    GS --> SM
    RC --> RM
    SM --> MC
    RM --> MC
    MC --> BAE
    BAE --> AFA
    AFA --> OR
    BAE --> WS
    MC --> AT
    AT --> GSA
    
    style MC fill:#e1f5fe
    style AFA fill:#f3e5f5
    style BAE fill:#e8f5e8
    style OR fill:#fff3e0
```

## 🔄 Detailed Application Workflow

```mermaid
sequenceDiagram
    participant GS as Google Sheets
    participant MC as Main Controller
    participant SM as Sheets Manager
    participant RM as Resume Manager
    participant BAE as Browser Engine
    participant AFA as AI Analyzer
    participant OR as OpenRouter API
    participant WS as Job Website
    participant AT as App Tracker
    
    Note over MC: System Initialization
    MC->>SM: Initialize Google Sheets connection
    MC->>RM: Load resume data from config
    MC->>BAE: Initialize browser automation
    MC->>AFA: Initialize AI form analyzer
    
    Note over MC: Job Processing Loop
    MC->>SM: Read job URLs from sheet
    SM->>GS: Fetch unprocessed URLs
    GS-->>SM: Return job URLs list
    SM-->>MC: Job URLs ready
    
    loop For each job URL
        Note over MC,WS: Navigation & Form Discovery
        MC->>BAE: Navigate to job URL
        BAE->>WS: Open job application page
        WS-->>BAE: Page loaded
        BAE->>BAE: Search for application form
        BAE->>BAE: Click "Apply" button if needed
        BAE-->>MC: Form discovered
        
        Note over MC,OR: AI-Powered Form Analysis
        MC->>BAE: Extract form structure
        BAE->>AFA: Analyze form fields
        AFA->>OR: Send form analysis request
        Note over OR: GLM-4.5-Air processes<br/>form structure
        OR-->>AFA: Return field mappings
        AFA->>RM: Map fields to resume data
        RM-->>AFA: Provide personalized responses
        AFA-->>BAE: Return filled form data
        
        Note over BAE,WS: Form Filling & Submission
        BAE->>WS: Fill text fields
        BAE->>WS: Handle radio buttons (2 types)
        BAE->>WS: Select dropdown options
        BAE->>WS: Upload resume files
        BAE->>BAE: Detect and handle CAPTCHAs
        BAE->>WS: Submit application
        WS-->>BAE: Submission response
        
        Note over MC,GS: Result Tracking
        BAE-->>MC: Application result
        MC->>AT: Log application details
        AT->>SM: Write result to tracking sheet
        SM->>GS: Update tracking data
        
        Note over MC: Delay between applications
        MC->>MC: Wait 10 seconds (configurable)
    end
    
    Note over MC: Cleanup & Summary
    MC->>AT: Generate session summary
    MC->>BAE: Close browser
    MC-->>MC: Process complete
```

## 🎯 Animated Application Flow

```mermaid
flowchart TD
    Start([🚀 Start Application]) --> Init{Initialize Components}
    Init -->|✅ Success| ReadURLs[📖 Read Job URLs<br/>from Google Sheets]
    Init -->|❌ Fail| Error1[❌ Initialization Error]
    
    ReadURLs --> CheckURLs{URLs Available?}
    CheckURLs -->|No URLs| NoWork[ℹ️ No URLs to Process]
    CheckURLs -->|URLs Found| ProcessLoop{Process Next URL}
    
    ProcessLoop --> Navigate[🌐 Navigate to Job Site]
    Navigate --> FindForm[🔍 Find Application Form]
    FindForm -->|Form Found| AnalyzeForm[🧠 AI Analyze Form<br/>OpenRouter GLM-4.5-Air]
    FindForm -->|No Form| SkipJob[⏭️ Skip Job - No Form]
    
    AnalyzeForm --> MapData[🗂️ Map Resume Data<br/>to Form Fields]
    MapData --> FillForm[✍️ Fill Form Fields]
    
    FillForm --> HandleElements{Handle Special Elements}
    HandleElements --> TextFields[📝 Fill Text Fields]
    HandleElements --> RadioButtons[🔘 Handle Radio Buttons<br/>Type 1 & Type 2]
    HandleElements --> Dropdowns[📋 Select Dropdowns]
    HandleElements --> FileUploads[📎 Upload Resume Files]
    
    TextFields --> CheckCaptcha{CAPTCHA Detected?}
    RadioButtons --> CheckCaptcha
    Dropdowns --> CheckCaptcha
    FileUploads --> CheckCaptcha
    
    CheckCaptcha -->|Yes| HandleCaptcha[🤖 Handle CAPTCHA<br/>Manual Intervention]
    CheckCaptcha -->|No| SubmitForm[📤 Submit Application]
    HandleCaptcha --> SubmitForm
    
    SubmitForm --> VerifySubmission{Submission Successful?}
    VerifySubmission -->|✅ Success| LogSuccess[📊 Log Success Result]
    VerifySubmission -->|❌ Failed| LogFailure[📊 Log Failure Result]
    
    LogSuccess --> UpdateSheets[📈 Update Google Sheets]
    LogFailure --> UpdateSheets
    UpdateSheets --> Delay[⏱️ Wait 10 Seconds]
    
    Delay --> MoreURLs{More URLs?}
    MoreURLs -->|Yes| ProcessLoop
    MoreURLs -->|No| Summary[📋 Generate Summary Report]
    
    Summary --> Cleanup[🧹 Cleanup Resources]
    Cleanup --> End([✅ Process Complete])
    
    SkipJob --> UpdateSheets
    NoWork --> End
    Error1 --> End
    
    style Start fill:#e8f5e8
    style AnalyzeForm fill:#f3e5f5
    style HandleElements fill:#fff3e0
    style End fill:#e1f5fe
    style Error1 fill:#ffebee
```

## 🛠️ Technology Stack

### Core Technologies
- **Python 3.8+**: Primary programming language
- **browser-use**: Browser automation framework built on Playwright
- **Playwright**: Web browser automation engine
- **OpenRouter API**: AI model access with GLM-4.5-Air model
- **Google Sheets API**: Data storage and tracking integration

### Key Dependencies
```
browser-use>=0.1.0          # Browser automation framework
playwright>=1.40.0          # Browser automation engine
google-api-python-client    # Google Sheets API
requests>=2.31.0           # HTTP requests for OpenRouter API
python-dotenv              # Environment variable management
beautifulsoup4>=4.12.0     # HTML parsing
pillow>=10.0.0             # Image processing
pandas>=2.0.0              # Data manipulation
```

## 📁 Project Structure

```
├── main.py                 # Main entry point with CLI interface
├── requirements.txt        # Python dependencies
├── config.json            # Main configuration file
├── resume_config.json     # Resume data configuration
├── new.json              # Google service account credentials
├── README.md             # This documentation
│
├── src/                   # Main application source code
│   ├── main_controller.py     # Main orchestration controller
│   ├── ai/                   # AI-powered form analysis
│   │   ├── form_analyzer.py  # OpenRouter GLM-4.5-Air integration
│   │   └── models.py         # AI-related data models
│   ├── browser/              # Browser automation
│   │   ├── automation_engine.py  # Core browser automation
│   │   └── models.py         # Browser-related models
│   ├── sheets/               # Google Sheets integration
│   │   ├── manager.py        # Sheets API operations
│   │   └── models.py         # Sheet data models
│   ├── resume/               # Resume data management
│   │   ├── manager.py        # Resume data loading/mapping
│   │   └── models.py         # Resume data structures
│   ├── tracking/             # Application tracking
│   │   ├── application_tracker.py  # Result tracking
│   │   └── models.py         # Tracking data models
│   └── utils/                # Shared utilities
│       ├── config_manager.py # Configuration management
│       ├── logging_config.py # Logging setup
│       └── error_handling.py # Error handling utilities
│
├── tests/                 # Comprehensive test suite
│   ├── test_ai_form_analyzer.py    # AI component tests
│   ├── test_browser_automation.py  # Browser automation tests
│   ├── test_sheets_manager.py      # Google Sheets tests
│   ├── test_resume_manager.py      # Resume management tests
│   └── test_integration.py         # End-to-end integration tests
│
├── logs/                  # Application logs (generated)
├── screenshots/           # Browser screenshots (generated)
└── examples/             # Usage examples and demos
```

## 🚀 Quick Start

### 1. Installation

```bash
# Clone the repository
git clone <repository-url>
cd job-application-automation

# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (automatic via browser-use)
playwright install
```

### 2. Configuration Setup

1. **Google Sheets Setup**:
   - Create a Google Cloud project and enable Sheets API
   - Download service account credentials as `new.json`
   - Create source spreadsheet with job URLs
   - Create tracking spreadsheet for results

2. **OpenRouter API Setup**:
   - Sign up at [OpenRouter](https://openrouter.ai/)
   - Get your API key
   - Add to `config.json` or environment variables

3. **Configuration Files**:
   ```bash
   # Copy sample configuration
   cp config.sample.json config.json
   
   # Edit configuration with your details
   nano config.json
   
   # Setup resume data
   nano resume_config.json
   ```

### 3. Running the Application

```bash
# Basic run
python main.py

# Run with custom config
python main.py --config custom_config.json

# Run in headless mode
python main.py --headless

# Dry run (test without submitting)
python main.py --dry-run

# Debug mode with verbose logging
python main.py --log-level DEBUG
```

## ⚙️ Configuration

### Main Configuration (`config.json`)
```json
{
  "openrouter": {
    "api_key": "your-openrouter-api-key",
    "model": "z-ai/glm-4.5-air:free"
  },
  "google_sheets": {
    "service_account_file": "new.json",
    "source_spreadsheet_id": "your-source-sheet-id",
    "tracking_spreadsheet_id": "your-tracking-sheet-id"
  },
  "browser": {
    "headless": false,
    "user_agent_rotation": true,
    "anti_detection": true
  },
  "automation": {
    "application_delay": 10,
    "max_retries": 3,
    "timeout": 30
  }
}
```

### Resume Configuration (`resume_config.json`)
```json
{
  "personal_info": {
    "name": "Your Name",
    "email": "your.email@example.com",
    "phone": "+1-555-0123",
    "address": "Your Address"
  },
  "experience": [
    {
      "title": "Software Engineer",
      "company": "Tech Company Inc.",
      "duration": "2020-2023",
      "description": "Led development teams..."
    }
  ],
  "education": [
    {
      "degree": "Bachelor of Science in Computer Science",
      "school": "University Name",
      "year": "2020"
    }
  ],
  "skills": ["Python", "JavaScript", "React", "Node.js"]
}
```

## 🧪 Testing

```bash
# Run all tests
python -m pytest tests/ -v

# Run specific component tests
python -m pytest tests/test_browser_automation.py -v
python -m pytest tests/test_ai_form_analyzer.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html

# Debug specific components
python debug_ai_responses.py
python debug_captcha_detection.py
python test_live_captcha.py
```

## 🔧 Advanced Features

### Smart Form Handling
- **Dual Radio Button Support**: Handles both simple Yes/No and complex UUID-based radio button groups
- **Dynamic Field Detection**: AI-powered field type detection and mapping
- **File Upload Management**: Automatic resume file uploads with format validation
- **CAPTCHA Detection**: Intelligent CAPTCHA detection with manual intervention support

### Anti-Detection Measures
- **Human-like Delays**: Randomized delays between actions (0.5-2 seconds)
- **User Agent Rotation**: Dynamic user agent switching
- **Behavioral Simulation**: Mouse movements and realistic interaction patterns
- **Session Management**: Fresh browser sessions for each application

### Error Handling & Recovery
- **Retry Mechanisms**: Automatic retry for failed operations
- **Graceful Degradation**: Continues processing even if some fields fail
- **Comprehensive Logging**: Detailed logs with session-based file rotation
- **Screenshot Capture**: Automatic screenshots for debugging and verification

## 📊 Monitoring & Analytics

### Real-time Logging
- Session-based log files in `logs/` directory
- Structured logging with different levels (DEBUG, INFO, WARNING, ERROR)
- Real-time progress tracking with field-by-field status

### Success Metrics
- Application success/failure rates
- Field filling accuracy
- CAPTCHA detection rates
- Processing time per application

### Google Sheets Integration
- Automatic result tracking in dedicated spreadsheet
- Success/failure status with detailed error messages
- Timestamp tracking for audit trails
- Summary reports with statistics

## 🤝 Contributing

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

## 📄 License

This project is licensed under the MIT License - see the [LICENSE](LICENSE) file for details.

## 🆘 Support

For support, please:
1. Check the [Issues](../../issues) page for existing solutions
2. Create a new issue with detailed description
3. Include logs and configuration (remove sensitive data)
4. Provide steps to reproduce the problem

## 🔮 Future Enhancements

- [ ] Multi-platform job site support (LinkedIn, Indeed, etc.)
- [ ] Advanced CAPTCHA solving integration
- [ ] Machine learning for form field prediction
- [ ] Mobile application support
- [ ] Real-time dashboard for monitoring
- [ ] Integration with job search APIs
- [ ] Advanced analytics and reporting

---

**⚠️ Disclaimer**: This tool is for educational and personal use only. Always respect website terms of service and rate limits. Use responsibly and ethically.