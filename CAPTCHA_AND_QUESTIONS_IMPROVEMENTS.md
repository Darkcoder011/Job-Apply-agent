# CAPTCHA Detection and Yes/No Questions Improvements

## Overview

This document describes the improvements made to handle legitimate job application questions (like "Would you need visa sponsorship to work in the US?") that were previously being incorrectly flagged as CAPTCHAs.

## Problem

The original system was using overly broad CAPTCHA detection keywords like 'verify', 'human', 'robot' which were also present in legitimate job application questions, causing false positives.

## Solution

### 1. Improved CAPTCHA Detection

**File:** `src/browser/automation_engine.py`

The CAPTCHA detection logic has been completely rewritten to:

- **Look for actual CAPTCHA elements** using specific CSS selectors:
  - `[class*="recaptcha"]`, `[id*="recaptcha"]`
  - `iframe[src*="recaptcha"]`, `iframe[src*="captcha"]`
  - `[data-sitekey]` (reCAPTCHA site key)
  - `.g-recaptcha`, `.hcaptcha`

- **Use more specific text patterns** that won't match job application questions:
  - `recaptcha`, `i'm not a robot`
  - `prove you are human`, `verify you are not a robot`
  - `complete the captcha`, `solve the captcha`
  - `captcha verification`, `security check`

### 2. Enhanced Yes/No Question Handling

**File:** `src/ai/form_analyzer.py`

Added a new field type classification for common job application questions:

```python
# Yes/No questions (common in job applications)
if any(term in field_label_lower for term in [
    'visa sponsorship', 'work authorization', 'legally authorized', 
    'require sponsorship', 'eligible to work', 'citizen', 'permanent resident',
    'background check', 'drug test', 'willing to relocate', 'travel required'
]):
    return 'yes_no_question'
```

### 3. Configurable Default Responses

**File:** `src/utils/config_manager.py`

Added a new configuration section for default responses to common questions:

```python
@dataclass
class QuestionResponses:
    """Default responses to common job application questions."""
    visa_sponsorship_required: str = "Yes"
    legally_authorized_to_work: str = "Yes"
    willing_to_relocate: str = "Yes"
    willing_to_travel: str = "Yes"
    background_check_consent: str = "Yes"
    drug_test_consent: str = "Yes"
    over_18_years_old: str = "Yes"
    us_citizen_or_permanent_resident: str = "No"
```

### 4. Smart Radio Button Handling

**File:** `src/browser/automation_engine.py`

Added specialized handling for Yes/No radio buttons:

```python
async def _handle_yes_no_radio(self, field: FormField, value: str) -> bool:
    """Handle Yes/No radio button questions specifically."""
    # Looks for radio buttons with various patterns:
    # - input[name='field_name'][value*='yes']
    # - label:has-text('Yes') input[type='radio']
    # - Context-aware selection based on question type
```

## Configuration

Add the following section to your `config.json`:

```json
{
  "automation": {
    "question_responses": {
      "visa_sponsorship_required": "Yes",
      "legally_authorized_to_work": "Yes",
      "willing_to_relocate": "Yes",
      "willing_to_travel": "Yes",
      "background_check_consent": "Yes",
      "drug_test_consent": "Yes",
      "over_18_years_old": "Yes",
      "us_citizen_or_permanent_resident": "No"
    }
  }
}
```

## Testing

Two test scripts have been created to verify the improvements:

### 1. CAPTCHA Detection Test
```bash
python test_captcha_detection.py
```

This test verifies that:
- ✅ Legitimate Yes/No questions are NOT flagged as CAPTCHA
- ✅ Actual CAPTCHA elements ARE correctly detected

### 2. Yes/No Questions Test
```bash
python test_yes_no_questions.py
```

This test verifies that:
- ✅ Common job application questions receive appropriate responses
- ✅ Responses match the configured defaults
- ✅ Different field types (radio, checkbox) are handled correctly

## Benefits

1. **Eliminates False Positives**: No more legitimate questions flagged as CAPTCHA
2. **Configurable Responses**: Users can customize their default answers
3. **Better Accuracy**: More precise CAPTCHA detection using actual DOM elements
4. **Improved Success Rate**: Higher application completion rates

## Example Questions Handled

The system now correctly handles questions like:

- "Would you need visa sponsorship to work in the US?" → **Yes/No**
- "Are you legally authorized to work in the United States?" → **Yes/No**
- "Are you willing to relocate for this position?" → **Yes/No**
- "Do you consent to a background check?" → **Yes/No**
- "Are you over 18 years old?" → **Yes/No**

## Migration

Existing users should:

1. Update their `config.json` to include the new `question_responses` section
2. Review and customize the default responses based on their situation
3. Test with the provided test scripts to ensure everything works correctly

The system maintains backward compatibility - if no question responses are configured, it will use sensible defaults.