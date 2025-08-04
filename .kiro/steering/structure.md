# Project Structure

## Root Directory Layout

```
├── main.py                 # Main entry point with CLI interface
├── requirements.txt        # Python dependencies
├── config.json            # Main configuration file
├── config.sample.json     # Sample configuration template
├── resume_config.json     # Resume data configuration
├── new.json              # Google service account credentials
├── README.md             # Project documentation
└── example_usage.py      # Usage examples
```

## Source Code Organization (`src/`)

The main application code is organized into focused modules:

```
src/
├── main_controller.py     # Main orchestration controller
├── __init__.py           # Package initialization
├── ai/                   # AI-powered form analysis
│   ├── form_analyzer.py  # Google Gemini integration
│   └── models.py         # AI-related data models
├── browser/              # Browser automation
│   ├── automation_engine.py  # Core browser automation
│   └── models.py         # Browser-related models
├── sheets/               # Google Sheets integration
│   ├── manager.py        # Sheets API operations
│   └── models.py         # Sheet data models
├── resume/               # Resume data management
│   ├── manager.py        # Resume data loading/mapping
│   └── models.py         # Resume data structures
├── tracking/             # Application tracking
│   ├── application_tracker.py  # Result tracking
│   └── models.py         # Tracking data models
└── utils/                # Shared utilities
    ├── config_manager.py # Configuration management
    ├── logging_config.py # Logging setup
    └── error_handling.py # Error handling utilities
```

## Testing Structure (`tests/`)

Comprehensive test suite with component and integration tests:

```
tests/
├── __init__.py
├── test_ai_form_analyzer.py    # AI component tests
├── test_browser_automation.py  # Browser automation tests
├── test_sheets_manager.py      # Google Sheets tests
├── test_resume_manager.py      # Resume management tests
└── test_integration.py         # End-to-end integration tests
```

## Debug and Development Scripts

Root-level scripts for debugging and development:

```
├── debug_ai_responses.py      # Debug AI form analysis
├── debug_captcha_detection.py # Debug CAPTCHA handling
├── debug_sheet.py            # Debug Google Sheets integration
├── test_*.py                 # Various component test scripts
└── simple_captcha_test.py    # Simple CAPTCHA testing
```

## Runtime Directories

Generated during execution:

```
├── logs/                     # Application logs with rotation
│   ├── job_automation_*.log  # Session-based log files
│   └── application_summary_*.json  # Summary reports
├── screenshots/              # Browser screenshots for debugging
│   ├── navigation_*.png      # Navigation screenshots
│   ├── captcha_test_*.png    # CAPTCHA detection screenshots
│   └── successful_submission_*.png  # Success verification
└── .pytest_cache/           # Pytest cache directory
```

## Configuration Files

- **`config.json`**: Main application configuration
- **`config.sample.json`**: Template for configuration setup
- **`resume_config.json`**: Personal resume data and field mappings
- **`new.json`**: Google service account credentials (sensitive)

## Architecture Principles

### Module Separation
- Each `src/` subdirectory represents a distinct functional area
- Clear separation between data models (`models.py`) and business logic
- Utilities are shared across modules via `src/utils/`

### Dependency Flow
- `main_controller.py` orchestrates all components
- Components depend on utilities but not on each other directly
- AI analyzer is injected into browser engine
- Sheets manager is shared between controller and tracker

### File Naming Conventions
- `manager.py`: Main business logic for each module
- `models.py`: Data structures and type definitions
- `test_*.py`: Test files matching the module they test
- `debug_*.py`: Development debugging scripts

### Import Patterns
- Use relative imports within the `src/` package
- Import from `src.utils` for shared functionality
- External dependencies imported at module level
- Type hints used throughout for better IDE support