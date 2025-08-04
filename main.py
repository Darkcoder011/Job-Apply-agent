#!/usr/bin/env python3
"""
Main entry point for the Job Application Automation system.
Command-line interface for running the automation process.
"""

import argparse
import asyncio
import json
import os
import sys
from typing import Dict, Any

from src.main_controller import MainApplicationController
from src.utils.logging_config import setup_logging, get_logger
from src.utils.error_handling import validate_file_exists, ValidationError

def parse_arguments() -> argparse.Namespace:
    """Parse command-line arguments.
    
    Returns:
        argparse.Namespace: Parsed arguments
    """
    parser = argparse.ArgumentParser(
        description="AI-powered job application automation system",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  python main.py                           # Run with default settings
  python main.py --headless               # Run in headless mode
  python main.py --config config.json    # Use custom configuration
  python main.py --dry-run                # Test mode without submissions
  python main.py --resume resume.json    # Use custom resume file
        """
    )
    
    parser.add_argument(
        '--config', '-c',
        type=str,
        help='Path to configuration file (JSON format)'
    )
    
    parser.add_argument(
        '--resume', '-r',
        type=str,
        default='resume_config.json',
        help='Path to resume configuration file (default: resume_config.json)'
    )
    
    parser.add_argument(
        '--service-account', '-s',
        type=str,
        default='new.json',
        help='Path to Google service account file (default: new.json)'
    )
    
    parser.add_argument(
        '--headless',
        action='store_true',
        help='Run browser in headless mode'
    )
    
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help='Test mode - analyze forms but do not submit applications'
    )
    
    parser.add_argument(
        '--log-level',
        choices=['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL'],
        default='INFO',
        help='Set logging level (default: INFO)'
    )
    
    parser.add_argument(
        '--max-applications', '-n',
        type=int,
        help='Maximum number of applications to process'
    )
    
    parser.add_argument(
        '--delay',
        type=int,
        default=10,
        help='Delay between applications in seconds (default: 10)'
    )
    
    parser.add_argument(
        '--skip-processed',
        action='store_true',
        default=True,
        help='Skip URLs that have already been processed (default: True)'
    )
    
    parser.add_argument(
        '--no-skip-processed',
        action='store_true',
        help='Process all URLs even if already processed'
    )
    
    parser.add_argument(
        '--gemini-api-key',
        type=str,
        help='Google Gemini API key (overrides config file)'
    )
    
    parser.add_argument(
        '--version', '-v',
        action='version',
        version='Job Application Automation v1.0.0'
    )
    
    return parser.parse_args()

def load_config_file(config_path: str) -> Dict[str, Any]:
    """Load configuration from JSON file.
    
    Args:
        config_path: Path to configuration file
        
    Returns:
        Dict[str, Any]: Configuration data
        
    Raises:
        ValidationError: If config file is invalid
    """
    try:
        validate_file_exists(config_path)
        
        with open(config_path, 'r', encoding='utf-8') as f:
            config = json.load(f)
        
        return config
        
    except json.JSONDecodeError as e:
        raise ValidationError(f"Invalid JSON in config file {config_path}: {e}")
    except Exception as e:
        raise ValidationError(f"Failed to load config file {config_path}: {e}")

def create_config_from_args(args: argparse.Namespace) -> Dict[str, Any]:
    """Create configuration dictionary from command-line arguments.
    
    Args:
        args: Parsed command-line arguments
        
    Returns:
        Dict[str, Any]: Configuration dictionary
    """
    # Start with default configuration that includes the API key
    config = {
        'log_level': 'INFO',
        'service_account_file': 'new.json',
        'resume_config_file': 'resume_config.json',
        'gemini_api_key': 'AIzaSyCmzKR1lhC7eL0mOCLOl_nZrT7CTcbZBYE',
        'gemini_model': 'gemini-2.0-flash-exp',
        'headless_browser': False,
        'browser_timeout': 30000,
        'browser_slow_mo': 100,
        'max_retries': 2,
        'retry_delay': 5.0,
        'application_delay': 10,
        'skip_processed_urls': True
    }
    
    # Load base config from file if provided (this will override defaults)
    if args.config:
        file_config = load_config_file(args.config)
        config.update(file_config)
    
    # Override with command-line arguments
    skip_processed = args.skip_processed and not args.no_skip_processed
    config.update({
        'log_level': args.log_level,
        'service_account_file': args.service_account,
        'resume_config_file': args.resume,
        'headless_browser': args.headless,
        'dry_run_mode': args.dry_run,
        'application_delay': args.delay,
        'skip_processed_urls': skip_processed
    })
    
    # Optional overrides
    if args.max_applications:
        config['max_applications'] = args.max_applications
    
    if args.gemini_api_key:
        config['gemini_api_key'] = args.gemini_api_key
    
    return config

def validate_environment(config: Dict[str, Any]) -> None:
    """Validate that required files and environment variables exist.
    
    Args:
        config: Configuration dictionary
        
    Raises:
        ValidationError: If validation fails
    """
    # Check required files
    required_files = [
        config.get('service_account_file', 'new.json'),
        config.get('resume_config_file', 'resume_config.json')
    ]
    
    for file_path in required_files:
        if not os.path.exists(file_path):
            raise ValidationError(f"Required file not found: {file_path}")
    
    # Check API key - try config first, then environment variable
    api_key = config.get('gemini_api_key')
    if not api_key:
        api_key = os.getenv('GEMINI_API_KEY')
        if api_key:
            config['gemini_api_key'] = api_key
    
    if not api_key:
        raise ValidationError(
            "Gemini API key not found. Set GEMINI_API_KEY environment variable "
            "or provide --gemini-api-key argument"
        )

def print_startup_info(config: Dict[str, Any]) -> None:
    """Print startup information and configuration summary.
    
    Args:
        config: Configuration dictionary
    """
    print("=" * 60)
    print("🤖 Job Application Automation System")
    print("=" * 60)
    print(f"Log Level: {config.get('log_level', 'INFO')}")
    print(f"Browser Mode: {'Headless' if config.get('headless_browser') else 'Visible'}")
    print(f"Dry Run: {'Yes' if config.get('dry_run_mode') else 'No'}")
    print(f"Application Delay: {config.get('application_delay', 10)} seconds")
    print(f"Skip Processed: {'Yes' if config.get('skip_processed_urls') else 'No'}")
    
    if config.get('max_applications'):
        print(f"Max Applications: {config['max_applications']}")
    
    print(f"Resume Config: {config.get('resume_config_file', 'resume_config.json')}")
    print(f"Service Account: {config.get('service_account_file', 'new.json')}")
    print("=" * 60)

def print_summary(summary: Dict[str, Any]) -> None:
    """Print automation summary results.
    
    Args:
        summary: Summary data from automation run
    """
    print("\n" + "=" * 60)
    print("📊 Automation Summary")
    print("=" * 60)
    print(f"Total Applications: {summary.get('total_applications', 0)}")
    print(f"Successful: {summary.get('successful_applications', 0)}")
    print(f"Failed: {summary.get('failed_applications', 0)}")
    print(f"Success Rate: {summary.get('success_rate', 0):.1f}%")
    
    if summary.get('applications'):
        print("\nApplication Details:")
        for app in summary['applications']:
            status_emoji = "✅" if app.get('status') == 'success' else "❌"
            company = app.get('company_name', 'Unknown')
            position = app.get('position_title', 'Unknown')
            print(f"  {status_emoji} {company} - {position}")
    
    print("=" * 60)

async def main() -> int:
    """Main entry point for the application.
    
    Returns:
        int: Exit code (0 for success, 1 for error)
    """
    try:
        # Parse command-line arguments
        args = parse_arguments()
        
        # Create configuration
        config = create_config_from_args(args)
        
        # Validate environment
        validate_environment(config)
        
        # Print startup information
        print_startup_info(config)
        
        # Initialize and run the automation
        controller = MainApplicationController(config)
        
        print("\n🚀 Starting automation process...")
        summary = await controller.run_automation()
        
        # Print results
        print_summary(summary)
        
        # Determine exit code based on results
        if summary.get('failed_applications', 0) > 0:
            print("\n⚠️  Some applications failed. Check logs for details.")
            return 1
        else:
            print("\n🎉 All applications processed successfully!")
            return 0
            
    except KeyboardInterrupt:
        print("\n\n⏹️  Automation interrupted by user")
        return 1
    except ValidationError as e:
        print(f"\n❌ Validation Error: {e}")
        return 1
    except Exception as e:
        print(f"\n💥 Unexpected Error: {e}")
        return 1

if __name__ == "__main__":
    # Set up basic logging for startup
    setup_logging(log_level="INFO")
    logger = get_logger(__name__)
    
    try:
        # Run the async main function
        exit_code = asyncio.run(main())
        sys.exit(exit_code)
    except Exception as e:
        logger.error(f"Fatal error: {e}", exc_info=True)
        sys.exit(1)