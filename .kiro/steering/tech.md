# Technology Stack

## Core Technologies

- **Python 3.8+**: Primary programming language
- **browser-use**: Browser automation framework built on Playwright
- **Playwright**: Web browser automation engine
- **Google Gemini AI**: AI model for form analysis and response generation
- **Google Sheets API**: Data storage and tracking integration

## Key Libraries

```
browser-use>=0.1.0          # Browser automation framework
playwright>=1.40.0          # Browser automation engine
google-api-python-client    # Google Sheets API
google-generativeai         # Google Gemini AI
python-dotenv              # Environment variable management
requests>=2.31.0           # HTTP requests
beautifulsoup4>=4.12.0     # HTML parsing
pillow>=10.0.0             # Image processing
pandas>=2.0.0              # Data manipulation
```

## Development Dependencies

```
pytest>=7.4.0              # Testing framework
pytest-mock>=3.11.0        # Mocking for tests
pytest-asyncio>=0.21.0     # Async testing support
black>=23.0.0              # Code formatting
flake8>=6.0.0              # Code linting
```

## Configuration Management

- **JSON-based config**: Primary configuration in `config.json` and `config.sample.json`
- **Environment variables**: API keys and sensitive data via `.env` or environment
- **Command-line arguments**: Runtime configuration overrides
- **Resume config**: Separate JSON file for resume data (`resume_config.json`)

## Common Commands

### Setup and Installation
```bash
# Install dependencies
pip install -r requirements.txt

# Install Playwright browsers (automatic via browser-use)
playwright install
```

### Running the Application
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

### Testing
```bash
# Run all tests
python -m pytest tests/ -v

# Run specific test files
python -m pytest tests/test_browser_automation.py -v
python -m pytest tests/test_ai_form_analyzer.py -v

# Run with coverage
python -m pytest tests/ --cov=src --cov-report=html
```

### Development Tools
```bash
# Format code
black src/ tests/

# Lint code
flake8 src/ tests/

# Debug specific components
python debug_ai_responses.py
python debug_captcha_detection.py
python debug_sheet.py
```

## Architecture Patterns

- **Async/Await**: Extensive use of asyncio for browser automation
- **Dependency Injection**: Components receive dependencies via constructor
- **Error Handling**: Centralized error handling with retry mechanisms
- **Configuration Management**: Hierarchical config with CLI overrides
- **Logging**: Structured logging with session-based log files