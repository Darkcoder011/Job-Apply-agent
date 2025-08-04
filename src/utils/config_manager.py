"""Configuration management for the job application automation system."""

import json
import os
from typing import Dict, Any, Optional
from dataclasses import dataclass, asdict
from src.utils.error_handling import ValidationError, validate_file_exists
from src.utils.logging_config import get_logger

logger = get_logger(__name__)

@dataclass
class BrowserSettings:
    """Browser configuration settings."""
    headless: bool = False
    timeout: int = 30000
    slow_mo: int = 100
    viewport_width: int = 1920
    viewport_height: int = 1080
    user_agent: str = ""

@dataclass
class AISettings:
    """AI configuration settings."""
    openrouter_api_key: str = ""
    model_name: str = "z-ai/glm-4.5-air:free"
    thinking_budget: int = -1
    temperature: float = 0.7

@dataclass
class QuestionResponses:
    """Default responses to common job application questions."""
    visa_sponsorship_required: str = "Yes"  # "Do you require visa sponsorship?"
    legally_authorized_to_work: str = "Yes"  # "Are you legally authorized to work in the US?"
    willing_to_relocate: str = "Yes"  # "Are you willing to relocate?"
    willing_to_travel: str = "Yes"  # "Are you willing to travel?"
    background_check_consent: str = "Yes"  # "Do you consent to a background check?"
    drug_test_consent: str = "Yes"  # "Do you consent to a drug test?"
    over_18_years_old: str = "Yes"  # "Are you over 18 years old?"
    us_citizen_or_permanent_resident: str = "No"  # "Are you a US citizen or permanent resident?"

@dataclass
class AutomationSettings:
    """Automation behavior settings."""
    max_retries: int = 2
    retry_delay: float = 5.0
    application_delay: int = 10
    skip_processed_urls: bool = True
    max_applications: Optional[int] = None
    dry_run_mode: bool = False
    question_responses: QuestionResponses = None
    
    def __post_init__(self):
        """Initialize nested dataclasses if not provided."""
        if self.question_responses is None:
            self.question_responses = QuestionResponses()

@dataclass
class FileSettings:
    """File path settings."""
    service_account_file: str = "new.json"
    resume_config_file: str = "resume_config.json"
    log_directory: str = "logs"
    screenshots_directory: str = "screenshots"

@dataclass
class SystemConfig:
    """Complete system configuration."""
    log_level: str = "INFO"
    browser: BrowserSettings = None
    ai: AISettings = None
    automation: AutomationSettings = None
    files: FileSettings = None
    
    def __post_init__(self):
        """Initialize nested dataclasses if not provided."""
        if self.browser is None:
            self.browser = BrowserSettings()
        if self.ai is None:
            self.ai = AISettings()
        if self.automation is None:
            self.automation = AutomationSettings()
        if self.files is None:
            self.files = FileSettings()

class ConfigManager:
    """Manages system configuration loading, validation, and saving."""
    
    def __init__(self, config_file: str = "config.json"):
        """Initialize the Configuration Manager.
        
        Args:
            config_file: Path to the configuration file
        """
        self.config_file = config_file
        self.config: Optional[SystemConfig] = None
    
    def load_config(self, config_dict: Dict[str, Any] = None) -> SystemConfig:
        """Load configuration from file or dictionary.
        
        Args:
            config_dict: Optional configuration dictionary to use instead of file
            
        Returns:
            SystemConfig: Loaded configuration
            
        Raises:
            ValidationError: If configuration is invalid
        """
        try:
            if config_dict:
                # Use provided dictionary
                config_data = config_dict
            elif os.path.exists(self.config_file):
                # Load from file
                with open(self.config_file, 'r', encoding='utf-8') as f:
                    config_data = json.load(f)
            else:
                # Use default configuration
                logger.info(f"Config file {self.config_file} not found, using defaults")
                config_data = {}
            
            # Create configuration object
            self.config = self._create_config_from_dict(config_data)
            
            # Validate configuration
            self._validate_config()
            
            logger.info("Configuration loaded successfully")
            return self.config
            
        except json.JSONDecodeError as e:
            raise ValidationError(f"Invalid JSON in config file: {e}")
        except Exception as e:
            raise ValidationError(f"Failed to load configuration: {e}")
    
    def save_config(self, config: SystemConfig = None) -> bool:
        """Save configuration to file.
        
        Args:
            config: Configuration to save (uses current config if None)
            
        Returns:
            bool: True if save successful
        """
        try:
            config_to_save = config or self.config
            if not config_to_save:
                raise ValueError("No configuration to save")
            
            # Convert to dictionary
            config_dict = asdict(config_to_save)
            
            # Save to file
            with open(self.config_file, 'w', encoding='utf-8') as f:
                json.dump(config_dict, f, indent=2, ensure_ascii=False)
            
            logger.info(f"Configuration saved to {self.config_file}")
            return True
            
        except Exception as e:
            logger.error(f"Failed to save configuration: {e}")
            return False
    
    def create_sample_config(self) -> bool:
        """Create a sample configuration file.
        
        Returns:
            bool: True if creation successful
        """
        try:
            sample_config = SystemConfig()
            
            # Set some example values
            sample_config.ai.gemini_api_key = "your_gemini_api_key_here"
            sample_config.browser.headless = False
            sample_config.automation.max_applications = 10
            
            return self.save_config(sample_config)
            
        except Exception as e:
            logger.error(f"Failed to create sample config: {e}")
            return False
    
    def get_config(self) -> SystemConfig:
        """Get the current configuration.
        
        Returns:
            SystemConfig: Current configuration
            
        Raises:
            RuntimeError: If configuration not loaded
        """
        if not self.config:
            raise RuntimeError("Configuration not loaded. Call load_config() first.")
        return self.config
    
    def update_config(self, updates: Dict[str, Any]) -> None:
        """Update configuration with new values.
        
        Args:
            updates: Dictionary of configuration updates
        """
        if not self.config:
            raise RuntimeError("Configuration not loaded. Call load_config() first.")
        
        # Apply updates to configuration
        self._apply_updates(self.config, updates)
        
        # Re-validate configuration
        self._validate_config()
        
        logger.info("Configuration updated")
    
    def _create_config_from_dict(self, config_data: Dict[str, Any]) -> SystemConfig:
        """Create SystemConfig from dictionary data.
        
        Args:
            config_data: Configuration dictionary
            
        Returns:
            SystemConfig: Created configuration object
        """
        # Extract nested configurations
        browser_data = config_data.get('browser', {})
        ai_data = config_data.get('ai', {})
        automation_data = config_data.get('automation', {})
        files_data = config_data.get('files', {})
        
        # Handle question_responses nested structure
        if 'question_responses' in automation_data:
            question_responses_data = automation_data['question_responses']
            automation_data['question_responses'] = QuestionResponses(**question_responses_data)
        
        # Handle flat structure (for backward compatibility)
        if not any([browser_data, ai_data, automation_data, files_data]):
            # Map flat keys to nested structure
            browser_data = {
                'headless': config_data.get('headless_browser', False),
                'timeout': config_data.get('browser_timeout', 30000),
                'slow_mo': config_data.get('browser_slow_mo', 100)
            }
            
            ai_data = {
                'openrouter_api_key': config_data.get('openrouter_api_key', ''),
                'model_name': config_data.get('model_name', 'z-ai/glm-4.5-air:free')
            }
            
            automation_data = {
                'max_retries': config_data.get('max_retries', 2),
                'retry_delay': config_data.get('retry_delay', 5.0),
                'application_delay': config_data.get('application_delay', 10),
                'skip_processed_urls': config_data.get('skip_processed_urls', True),
                'max_applications': config_data.get('max_applications'),
                'dry_run_mode': config_data.get('dry_run_mode', False),
                'question_responses': config_data.get('question_responses', {})
            }
            
            files_data = {
                'service_account_file': config_data.get('service_account_file', 'new.json'),
                'resume_config_file': config_data.get('resume_config_file', 'resume_config.json')
            }
        
        # Create configuration object
        return SystemConfig(
            log_level=config_data.get('log_level', 'INFO'),
            browser=BrowserSettings(**browser_data),
            ai=AISettings(**ai_data),
            automation=AutomationSettings(**automation_data),
            files=FileSettings(**files_data)
        )
    
    def _validate_config(self) -> None:
        """Validate the current configuration.
        
        Raises:
            ValidationError: If configuration is invalid
        """
        if not self.config:
            raise ValidationError("No configuration to validate")
        
        # Validate file paths
        if self.config.files.service_account_file:
            if not os.path.exists(self.config.files.service_account_file):
                logger.warning(f"Service account file not found: {self.config.files.service_account_file}")
        
        if self.config.files.resume_config_file:
            if not os.path.exists(self.config.files.resume_config_file):
                logger.warning(f"Resume config file not found: {self.config.files.resume_config_file}")
        
        # Validate AI settings
        if not self.config.ai.openrouter_api_key:
            # Check environment variable
            env_key = os.getenv('OPENROUTER_API_KEY')
            if env_key:
                self.config.ai.openrouter_api_key = env_key
            else:
                logger.warning("OpenRouter API key not configured")
        
        # Validate numeric ranges
        if self.config.browser.timeout <= 0:
            raise ValidationError("Browser timeout must be positive")
        
        if self.config.automation.max_retries < 0:
            raise ValidationError("Max retries cannot be negative")
        
        if self.config.automation.retry_delay < 0:
            raise ValidationError("Retry delay cannot be negative")
        
        if self.config.automation.application_delay < 0:
            raise ValidationError("Application delay cannot be negative")
        
        # Validate log level
        valid_log_levels = ['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']
        if self.config.log_level.upper() not in valid_log_levels:
            raise ValidationError(f"Invalid log level: {self.config.log_level}")
    
    def _apply_updates(self, config: SystemConfig, updates: Dict[str, Any]) -> None:
        """Apply updates to configuration object.
        
        Args:
            config: Configuration object to update
            updates: Dictionary of updates to apply
        """
        for key, value in updates.items():
            if hasattr(config, key):
                if isinstance(getattr(config, key), (BrowserSettings, AISettings, 
                                                   AutomationSettings, FileSettings)):
                    # Handle nested updates
                    if isinstance(value, dict):
                        nested_obj = getattr(config, key)
                        for nested_key, nested_value in value.items():
                            if hasattr(nested_obj, nested_key):
                                setattr(nested_obj, nested_key, nested_value)
                else:
                    setattr(config, key, value)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert current configuration to dictionary.
        
        Returns:
            Dict[str, Any]: Configuration as dictionary
        """
        if not self.config:
            raise RuntimeError("Configuration not loaded")
        
        return asdict(self.config)
    
    def get_flat_config(self) -> Dict[str, Any]:
        """Get configuration as flat dictionary for backward compatibility.
        
        Returns:
            Dict[str, Any]: Flat configuration dictionary
        """
        if not self.config:
            raise RuntimeError("Configuration not loaded")
        
        flat_config = {
            'log_level': self.config.log_level,
            'headless_browser': self.config.browser.headless,
            'browser_timeout': self.config.browser.timeout,
            'browser_slow_mo': self.config.browser.slow_mo,
            'openrouter_api_key': self.config.ai.openrouter_api_key,
            'model_name': self.config.ai.model_name,
            'max_retries': self.config.automation.max_retries,
            'retry_delay': self.config.automation.retry_delay,
            'application_delay': self.config.automation.application_delay,
            'skip_processed_urls': self.config.automation.skip_processed_urls,
            'max_applications': self.config.automation.max_applications,
            'dry_run_mode': self.config.automation.dry_run_mode,
            'service_account_file': self.config.files.service_account_file,
            'resume_config_file': self.config.files.resume_config_file
        }
        
        # Add automation section with question responses
        flat_config['automation'] = {
            'max_retries': self.config.automation.max_retries,
            'retry_delay': self.config.automation.retry_delay,
            'application_delay': self.config.automation.application_delay,
            'skip_processed_urls': self.config.automation.skip_processed_urls,
            'max_applications': self.config.automation.max_applications,
            'dry_run_mode': self.config.automation.dry_run_mode,
            'question_responses': self.config.automation.question_responses
        }
        
        return flat_config