# schemas/validators.py
"""
Pydantic validators for user data fields.
Provides validation and normalization for collected user information.
"""

from pydantic import BaseModel, field_validator, ValidationError
import re


class FullNameValidator(BaseModel):
    """
    Validates full name: must contain at least 2 words (first and last name).
    """
    value: str
    
    @field_validator('value')
    @classmethod
    def validate_full_name(cls, v: str) -> str:
        v = v.strip()
        words = v.split()
        if len(words) < 2:
            raise ValueError("Full name must contain at least 2 words (first name and last name)")
        return v


class AgeValidator(BaseModel):
    """
    Validates age: must be a number between 18 and 100.
    Normalizes to just the number string.
    """
    value: str
    
    @field_validator('value')
    @classmethod
    def validate_age(cls, v: str) -> str:
        digits = re.findall(r'\d+', v)
        if not digits:
            raise ValueError("Age must be a number")
        age_num = int(digits[0])
        if age_num < 18 or age_num > 100:
            raise ValueError("Age must be between 18 and 100")
        return str(age_num)  # Normalize to just the number


class PhoneNumberValidator(BaseModel):
    """
    Validates phone number: must be exactly 10 digits.
    Normalizes to just digits (removes formatting).
    """
    value: str
    
    @field_validator('value')
    @classmethod
    def validate_phone_number(cls, v: str) -> str:
        digits = re.findall(r'\d', v)
        if len(digits) != 10:
            raise ValueError(f"Phone number must be exactly 10 digits. Got {len(digits)} digits")
        return ''.join(digits)  # Normalize to just digits


class PostalCodeValidator(BaseModel):
    """
    Validates postal code: must be exactly 6 digits.
    Normalizes to just digits.
    """
    value: str
    
    @field_validator('value')
    @classmethod
    def validate_postal_code(cls, v: str) -> str:
        digits = re.findall(r'\d', v)
        if len(digits) != 6:
            raise ValueError(f"Postal code must be exactly 6 digits. Got {len(digits)} digits")
        return ''.join(digits)  # Normalize to just digits


# Mapping of field names to their validators
FIELD_VALIDATORS = {
    'full_name': FullNameValidator,
    'age': AgeValidator,
    'phone_number': PhoneNumberValidator,
    'postal_code': PostalCodeValidator,
}


def validate_field(field: str, value: str) -> tuple[bool, str, str]:
    """
    Validate a field value using the appropriate Pydantic validator.
    
    Args:
        field: One of 'full_name', 'age', 'phone_number', 'postal_code'
        value: The value to validate
        
    Returns:
        tuple: (is_valid, normalized_value_or_error_message, error_type)
               - is_valid: True if validation passed
               - normalized_value_or_error_message: The normalized value if valid, error message if not
               - error_type: Empty string if valid, 'validation_error' if validation failed
    """
    if field not in FIELD_VALIDATORS:
        return False, f"Unknown field: {field}", "unknown_field"
    
    validator_class = FIELD_VALIDATORS[field]
    
    try:
        validated = validator_class(value=value)
        return True, validated.value, ""
    except ValidationError as e:
        # Extract the error message from Pydantic validation error
        error_msg = e.errors()[0]['msg']
        return False, error_msg, "validation_error"

