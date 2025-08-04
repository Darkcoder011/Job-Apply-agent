"""Error handling utilities for the job application automation system."""

import logging
import traceback
from typing import Any, Callable, Optional, Type
from functools import wraps


class JobAutomationError(Exception):
    """Base exception for job automation system."""
    pass


class AuthenticationError(JobAutomationError):
    """Raised when authentication fails."""
    pass


class DataLoadError(JobAutomationError):
    """Raised when data loading fails."""
    pass


class NetworkError(JobAutomationError):
    """Raised when network operations fail."""
    pass


class ValidationError(JobAutomationError):
    """Raised when data validation fails."""
    pass


def handle_exceptions(
    logger: Optional[logging.Logger] = None,
    reraise: bool = True,
    default_return: Any = None
):
    """Decorator to handle exceptions in functions.
    
    Args:
        logger: Logger instance to use for error logging
        reraise: Whether to reraise the exception after logging
        default_return: Default value to return if exception occurs and reraise=False
    """
    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs):
            try:
                return func(*args, **kwargs)
            except Exception as e:
                if logger:
                    logger.error(
                        f"Exception in {func.__name__}: {str(e)}",
                        exc_info=True
                    )
                
                if reraise:
                    raise
                else:
                    return default_return
        return wrapper
    return decorator


def safe_execute(
    func: Callable,
    *args,
    logger: Optional[logging.Logger] = None,
    error_message: str = "Operation failed",
    default_return: Any = None,
    **kwargs
) -> Any:
    """Safely execute a function with error handling.
    
    Args:
        func: Function to execute
        *args: Positional arguments for the function
        logger: Logger instance for error logging
        error_message: Custom error message
        default_return: Default value to return on error
        **kwargs: Keyword arguments for the function
        
    Returns:
        Any: Function result or default_return on error
    """
    try:
        return func(*args, **kwargs)
    except Exception as e:
        if logger:
            logger.error(f"{error_message}: {str(e)}", exc_info=True)
        return default_return


def validate_required_fields(data: dict, required_fields: list, 
                           error_class: Type[Exception] = ValidationError) -> None:
    """Validate that required fields are present in data.
    
    Args:
        data: Dictionary to validate
        required_fields: List of required field names
        error_class: Exception class to raise on validation failure
        
    Raises:
        ValidationError: If required fields are missing
    """
    missing_fields = [field for field in required_fields if field not in data]
    
    if missing_fields:
        raise error_class(f"Missing required fields: {', '.join(missing_fields)}")


def validate_file_exists(file_path: str, 
                        error_class: Type[Exception] = ValidationError) -> None:
    """Validate that a file exists.
    
    Args:
        file_path: Path to the file
        error_class: Exception class to raise on validation failure
        
    Raises:
        ValidationError: If file doesn't exist
    """
    import os
    
    if not os.path.exists(file_path):
        raise error_class(f"File not found: {file_path}")


def retry_operation(
    func: Callable,
    max_retries: int = 3,
    delay: float = 1.0,
    backoff_factor: float = 2.0,
    logger: Optional[logging.Logger] = None
) -> Any:
    """Retry an operation with exponential backoff.
    
    Args:
        func: Function to retry
        max_retries: Maximum number of retry attempts
        delay: Initial delay between retries in seconds
        backoff_factor: Factor to multiply delay by after each retry
        logger: Logger instance for retry logging
        
    Returns:
        Any: Function result
        
    Raises:
        Exception: Last exception if all retries fail
    """
    import time
    
    last_exception = None
    current_delay = delay
    
    for attempt in range(max_retries + 1):
        try:
            return func()
        except Exception as e:
            last_exception = e
            
            if attempt == max_retries:
                if logger:
                    logger.error(f"Operation failed after {max_retries} retries: {str(e)}")
                raise
            
            if logger:
                logger.warning(
                    f"Attempt {attempt + 1} failed: {str(e)}. "
                    f"Retrying in {current_delay} seconds..."
                )
            
            time.sleep(current_delay)
            current_delay *= backoff_factor
    
    # This should never be reached, but just in case
    if last_exception:
        raise last_exception


def handle_api_error(func: Callable) -> Callable:
    """Decorator to handle API-related errors."""
    @wraps(func)
    def wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger = logging.getLogger(func.__module__)
            logger.error(f"API error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    return wrapper


def handle_browser_error(func: Callable) -> Callable:
    """Decorator to handle browser automation errors."""
    @wraps(func)
    async def async_wrapper(*args, **kwargs):
        try:
            return await func(*args, **kwargs)
        except Exception as e:
            logger = logging.getLogger(func.__module__)
            logger.error(f"Browser error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    
    @wraps(func)
    def sync_wrapper(*args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            logger = logging.getLogger(func.__module__)
            logger.error(f"Browser error in {func.__name__}: {str(e)}", exc_info=True)
            raise
    
    # Return appropriate wrapper based on whether function is async
    import asyncio
    if asyncio.iscoroutinefunction(func):
        return async_wrapper
    else:
        return sync_wrapper


class ErrorContext:
    """Context manager for error handling with additional context."""
    
    def __init__(self, context: str, logger: Optional[logging.Logger] = None):
        """Initialize error context.
        
        Args:
            context: Description of the operation being performed
            logger: Logger instance for error logging
        """
        self.context = context
        self.logger = logger
    
    def __enter__(self):
        if self.logger:
            self.logger.debug(f"Starting: {self.context}")
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type is not None:
            if self.logger:
                self.logger.error(
                    f"Error in {self.context}: {str(exc_val)}",
                    exc_info=True
                )
        else:
            if self.logger:
                self.logger.debug(f"Completed: {self.context}")
        
        # Don't suppress the exception
        return False