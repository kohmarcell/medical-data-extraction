"""
Enhanced Patient Details Parser

This module provides enhanced patient details parsing capabilities with improved
pattern matching, validation, and error handling.
"""

import logging
import re
from typing import List, Dict, Any
from datetime import datetime

from parser_generic import MedicalDocParser, FieldPattern, ParseResult, ParserStatus
from exceptions import ParsingError, ValidationError

logger = logging.getLogger(__name__)


class PatientDetailsParser(MedicalDocParser):
    """
    Enhanced parser for patient medical record documents
    
    Extracts patient demographics, contact information, medical history,
    and insurance details from patient medical records with improved accuracy.
    """
    
    def __init__(self, text: str, strict_mode: bool = False):
        """
        Initialize patient details parser
        
        Args:
            text: Extracted text from patient document
            strict_mode: If True, raises exceptions for missing required fields
        """
        super().__init__(text, strict_mode)
        logger.debug(f"Initialized PatientDetailsParser with strict_mode={strict_mode}")
    
    def get_field_patterns(self) -> List[FieldPattern]:
        """
        Get field patterns for patient details parsing
        
        Returns:
            List of field patterns for patient data extraction
        """
        return [
            FieldPattern(
                name="patient_name",
                pattern=r"([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
                flags=0,
                required=True,
                validator="name",
                formatter="title",
                fallback_patterns=[
                    r"Patient\s*Name:\s*([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
                    r"Name:\s*([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)",
                    r"Patient:\s*([A-Z][a-z]+\s+[A-Z][a-z]+(?:\s+[A-Z][a-z]+)?)"
                ]
            ),
            FieldPattern(
                name="phone_no",
                pattern=r"\((\d{3})\)\s*(\d{3})[\s\-\.](\d{4})",
                flags=0,
                required=True,
                validator="phone",
                formatter="phone",
                fallback_patterns=[
                    r"(\d{3})[\s\-\.](\d{3})[\s\-\.](\d{4})",
                    r"Phone:\s*\((\d{3})\)\s*(\d{3})[\s\-\.](\d{4})",
                    r"Tel:\s*\((\d{3})\)\s*(\d{3})[\s\-\.](\d{4})"
                ]
            ),
            FieldPattern(
                name="date_of_birth",
                pattern=r"(?:Birth\s*Date|DOB|Born):\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
                flags=re.IGNORECASE,
                required=False,
                validator="date",
                formatter="date",
                fallback_patterns=[
                    r"Date\s*of\s*Birth:\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
                    r"Born:\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
                    r"(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})"
                ]
            ),
            FieldPattern(
                name="address",
                pattern=r"(\d+\s+[A-Za-z\s]+\s+(?:Street|St|Avenue|Ave|Road|Rd|Drive|Dr|Lane|Ln|Boulevard|Blvd)[\s\w,]*)",
                flags=re.IGNORECASE,
                required=False,
                validator="address",
                fallback_patterns=[
                    r"Address:\s*(.+?)(?:\n\n|\n[A-Z])",
                    r"Location:\s*(.+?)(?:\n\n|\n[A-Z])",
                    r"(\d+\s+[A-Za-z\s]+)"
                ]
            ),
            FieldPattern(
                name="vaccination_status",
                pattern=r"(?:Hepatitis\s*B\s*vaccination|Vaccination|HBV\s*status):\s*(Yes|No)",
                flags=re.IGNORECASE,
                required=True,
                fallback_patterns=[
                    r"Vaccinated:\s*(Yes|No)",
                    r"HBV:\s*(Yes|No)",
                    r"(Yes|No)\s+vaccination"
                ]
            ),
            FieldPattern(
                name="medical_problems",
                pattern=r"Medical\s*Problems?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)",
                flags=re.IGNORECASE | re.DOTALL,
                required=False,
                fallback_patterns=[
                    r"Conditions?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)",
                    r"Diagnosis:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)",
                    r"Problems?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)"
                ]
            ),
            FieldPattern(
                name="has_insurance",
                pattern=r"(?:Insurance|Coverage):\s*(Yes|No)",
                flags=re.IGNORECASE,
                required=True,
                fallback_patterns=[
                    r"Insured:\s*(Yes|No)",
                    r"Has\s*insurance:\s*(Yes|No)",
                    r"(Yes|No)\s*insurance"
                ]
            ),
            FieldPattern(
                name="emergency_contact",
                pattern=r"Emergency\s*Contact:\s*([A-Za-z\s]+?)(?:\n|\d)",
                flags=re.IGNORECASE,
                required=False,
                validator="name",
                formatter="title",
                fallback_patterns=[
                    r"In\s*Case\s*of\s*Emergency:\s*([A-Za-z\s]+?)(?:\n|\d)",
                    r"Emergency:\s*([A-Za-z\s]+?)(?:\n|\d)"
                ]
            ),
            FieldPattern(
                name="emergency_phone",
                pattern=r"Emergency\s*(?:Phone|Contact):\s*\(?(\d{3})\)?[\s\-\.]*(\d{3})[\s\-\.]*(\d{4})",
                flags=re.IGNORECASE,
                required=False,
                validator="phone",
                formatter="phone",
                fallback_patterns=[
                    r"Emergency\s*(?:Phone|Contact):\s*(\d{3}[\s\-\.]\d{3}[\s\-\.]\d{4})",
                    r"\(?(\d{3})\)?[\s\-\.]*(\d{3})[\s\-\.]*(\d{4})"
                ]
            ),
            FieldPattern(
                name="weight",
                pattern=r"Weight:\s*(\d+(?:\.\d+)?)\s*(?:lbs|kg|pounds)",
                flags=re.IGNORECASE,
                required=False,
                fallback_patterns=[
                    r"Weight:\s*(\d+(?:\.\d+)?)",
                    r"Wt:\s*(\d+(?:\.\d+)?)"
                ]
            ),
            FieldPattern(
                name="height",
                pattern=r"Height:\s*(\d+(?:\.\d+)?)\s*(?:cm|ft|in|feet|inches)",
                flags=re.IGNORECASE,
                required=False,
                fallback_patterns=[
                    r"Height:\s*(\d+(?:\.\d+)?)",
                    r"Ht:\s*(\d+(?:\.\d+)?)"
                ]
            )
        ]
    
    def parse(self) -> Dict[str, Any]:
        """
        Parse patient details document and extract all fields
        
        Returns:
            Dictionary containing extracted patient data
        """
        try:
            logger.info("Starting patient details parsing")
            
            # Get field patterns
            patterns = self.get_field_patterns()
            
            # Extract each field
            for pattern in patterns:
                value = self.extract_field(pattern)
                if value is not None:
                    # Special processing for specific fields
                    if pattern.name == "medical_problems":
                        self.fields[pattern.name] = self._process_medical_problems(value)
                    elif pattern.name == "phone_no":
                        self.fields[pattern.name] = self._process_phone_number(value)
                    elif pattern.name == "emergency_phone":
                        self.fields[pattern.name] = self._process_phone_number(value)
                    elif pattern.name == "date_of_birth":
                        self.fields[pattern.name] = self._process_date_of_birth(value)
                    else:
                        self.fields[pattern.name] = value
            
            # Extract additional information
            self._extract_additional_demographics()
            self._extract_medical_history()
            
            # Calculate age if date of birth is available
            self._calculate_age()
            
            # Log parsing results
            result = self.get_parse_result()
            logger.info(f"Patient details parsing completed with status: {result.status.value}")
            
            if self.errors:
                logger.warning(f"Parsing errors: {self.errors}")
            if self.warnings:
                logger.info(f"Parsing warnings: {self.warnings}")
            
            return self.fields
            
        except Exception as e:
            logger.error(f"Patient details parsing failed: {str(e)}")
            raise ParsingError(f"Failed to parse patient details: {str(e)}",
                            document_type="patient_details")
    
    def _process_medical_problems(self, problems_text: str) -> List[str]:
        """
        Process medical problems text and extract individual problems
        
        Args:
            problems_text: Raw medical problems text
            
        Returns:
            List of medical problems
        """
        try:
            problems = []
            
            # Clean up the text
            cleaned = re.sub(r'[^\w\s\-\,\.\;]', '', problems_text.strip())
            
            # Split by common separators
            problem_list = re.split(r'[,;]', cleaned)
            
            for problem in problem_list:
                problem = problem.strip()
                if problem and problem.lower() not in ['n/a', 'none', 'no', 'na']:
                    problems.append(problem)
            
            return problems
            
        except Exception as e:
            logger.error(f"Medical problems processing failed: {str(e)}")
            return [problems_text]
    
    def _process_phone_number(self, phone_text: str) -> str:
        """
        Process and standardize phone number
        
        Args:
            phone_text: Raw phone number text
            
        Returns:
            Standardized phone number
        """
        try:
            # Extract digits only
            digits = re.sub(r'\D', '', phone_text)
            
            # Format based on length
            if len(digits) == 10:
                return f"({digits[:3]}) {digits[3:6]}-{digits[6:]}"
            elif len(digits) == 11 and digits[0] == '1':
                return f"+1 ({digits[1:4]}) {digits[4:7]}-{digits[7:]}"
            else:
                return phone_text
                
        except Exception as e:
            logger.error(f"Phone number processing failed: {str(e)}")
            return phone_text
    
    def _process_date_of_birth(self, date_text: str) -> str:
        """
        Process and standardize date of birth
        
        Args:
            date_text: Raw date text
            
        Returns:
            Standardized date
        """
        try:
            # Standardize date format
            date_match = re.search(r'(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{2,4})', date_text)
            if date_match:
                month, day, year = date_match.groups()
                
                # Handle 2-digit years
                if len(year) == 2:
                    year = '20' + year if int(year) < 50 else '19' + year
                
                return f"{month}/{day}/{year}"
            
            return date_text
            
        except Exception as e:
            logger.error(f"Date of birth processing failed: {str(e)}")
            return date_text
    
    def _extract_additional_demographics(self) -> None:
        """
        Extract additional demographic information
        """
        try:
            # Look for gender
            gender_patterns = [
                r"Gender:\s*(Male|Female|M|F)",
                r"Sex:\s*(Male|Female|M|F)",
                r"\b(Male|Female)\b"
            ]
            
            for pattern in gender_patterns:
                match = re.search(pattern, self.processed_text, re.IGNORECASE)
                if match:
                    gender = match.group(1).strip()
                    # Normalize gender
                    if gender.upper() in ['M', 'MALE']:
                        self.fields["gender"] = "Male"
                    elif gender.upper() in ['F', 'FEMALE']:
                        self.fields["gender"] = "Female"
                    else:
                        self.fields["gender"] = gender.title()
                    break
            
            # Look for blood type
            blood_type_patterns = [
                r"Blood\s*Type:\s*([ABO][+-])",
                r"Blood\s*Group:\s*([ABO][+-])",
                r"\b([ABO][+-])\s*blood"
            ]
            
            for pattern in blood_type_patterns:
                match = re.search(pattern, self.processed_text, re.IGNORECASE)
                if match:
                    self.fields["blood_type"] = match.group(1).upper()
                    break
            
        except Exception as e:
            logger.error(f"Additional demographics extraction failed: {str(e)}")
    
    def _extract_medical_history(self) -> None:
        """
        Extract medical history information
        """
        try:
            # Look for allergies
            allergy_patterns = [
                r"Allergies?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)",
                r"Allergic\s*to:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)"
            ]
            
            for pattern in allergy_patterns:
                match = re.search(pattern, self.processed_text, re.IGNORECASE | re.DOTALL)
                if match:
                    allergies_text = match.group(1).strip()
                    if allergies_text.lower() not in ['none', 'no', 'nka', 'nkda']:
                        self.fields["allergies"] = allergies_text
                    break
            
            # Look for medications
            medication_patterns = [
                r"Medications?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)",
                r"Current\s*Meds?:\s*(.+?)(?:\n\n|\n[A-Z]|\Z)"
            ]
            
            for pattern in medication_patterns:
                match = re.search(pattern, self.processed_text, re.IGNORECASE | re.DOTALL)
                if match:
                    meds_text = match.group(1).strip()
                    if meds_text.lower() not in ['none', 'no']:
                        self.fields["current_medications"] = meds_text
                    break
            
        except Exception as e:
            logger.error(f"Medical history extraction failed: {str(e)}")
    
    def _calculate_age(self) -> None:
        """
        Calculate patient age from date of birth
        """
        try:
            if "date_of_birth" in self.fields:
                dob_str = self.fields["date_of_birth"]
                
                # Parse date
                date_match = re.search(r'(\d{1,2})[\/\-\.](\d{1,2})[\/\-\.](\d{4})', dob_str)
                if date_match:
                    month, day, year = map(int, date_match.groups())
                    
                    # Calculate age
                    today = datetime.now()
                    age = today.year - year - ((today.month, today.day) < (month, day))
                    
                    self.fields["age"] = age
            
        except Exception as e:
            logger.error(f"Age calculation failed: {str(e)}")
    
    def validate_patient_data(self) -> bool:
        """
        Validate patient data completeness
        
        Returns:
            True if patient data is valid
        """
        try:
            # Check required fields
            required_fields = ["patient_name", "phone_no"]
            
            for field in required_fields:
                if field not in self.fields or not self.fields[field]:
                    self.errors.append(f"Required field {field} is missing or empty")
                    return False
            
            # Validate phone number format
            if "phone_no" in self.fields:
                phone = self.fields["phone_no"]
                if not re.match(r'^\+?1?\s*\(\d{3}\)\s*\d{3}[-\.\s]?\d{4}$', phone):
                    self.warnings.append("Phone number format may be invalid")
            
            # Validate date of birth if present
            if "date_of_birth" in self.fields:
                dob = self.fields["date_of_birth"]
                if not re.match(r'^\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{4}$', dob):
                    self.warnings.append("Date of birth format may be invalid")
            
            return True
            
        except Exception as e:
            logger.error(f"Patient data validation failed: {str(e)}")
            return False
    
    def get_patient_summary(self) -> Dict[str, Any]:
        """
        Get patient summary information
        
        Returns:
            Dictionary with patient summary
        """
        try:
            summary = {
                "name": self.fields.get("patient_name", "Unknown"),
                "age": self.fields.get("age", "Unknown"),
                "gender": self.fields.get("gender", "Unknown"),
                "phone": self.fields.get("phone_no", "Unknown"),
                "vaccinated": self.fields.get("vaccination_status", "Unknown"),
                "has_insurance": self.fields.get("has_insurance", "Unknown"),
                "medical_problems_count": len(self.fields.get("medical_problems", [])),
                "has_allergies": "allergies" in self.fields,
                "on_medications": "current_medications" in self.fields
            }
            
            return summary
            
        except Exception as e:
            logger.error(f"Patient summary generation failed: {str(e)}")
            return {}


if __name__ == "__main__":
    # Test the enhanced patient details parser
    text_1 = """
17/12/2020

Patient Medical Record

Patient Information Birth Date
Jerry Lucas May 2 1998
(279) 920-8204 Weight:
4218 Wheeler Ridge Dr
anaes 14201 Height:

In Case of Emergency
meee

Joe Lucas 4218 Wheeler Ridge Dr
Buffalo, New York, 14201
Home phone United States
Work phone

General Medical History

Chicken Pox (Varicelia): Measles:

IMMUNE NOT IMMUNE
Have you had the Hepatitis B vaccination?
Yes ,

List any Medical Problems (asthma, seizures, headaches):
N/A

abc"""

    text_2 = """
17/12/2020

Patient Medical Record

Patient Information Birth Date

Kathy Crawford May 6 1972

(737) 988-0851 Weight'

9264 Ash Dr 95

New York City, 10005 '

United States Height
190

In Case of Emergency
ee
Simeone Crawford 9266 Ash Dr
H New York City, New York, 10005
ome phone United States
(990) 375-4621
Work phone
Genera! Medical History
_

eS I ee

ne

a enna

Chicken Pox (Varicella): Measies:

IMMUNE IMMUNE

Have you had the Hepatitis B vaccination?

No

List any Medical Problems (asthma, seizures, headaches):

Migraine

abc"""

    try:
        # Test first patient
        parser1 = PatientDetailsParser(text_1, strict_mode=False)
        result1 = parser1.parse()
        
        print("Patient 1 Data:")
        print(f"Status: {parser1.get_parse_result().status.value}")
        print(f"Confidence: {parser1.get_parse_result().confidence:.2f}")
        print(f"Summary: {parser1.get_patient_summary()}")
        
        print("\nExtracted Data:")
        for key, value in result1.items():
            print(f"{key}: {value}")
        
        print(f"\nErrors: {parser1.get_parse_result().errors}")
        print(f"Warnings: {parser1.get_parse_result().warnings}")
        
        print("\n" + "="*50 + "\n")
        
        # Test second patient
        parser2 = PatientDetailsParser(text_2, strict_mode=False)
        result2 = parser2.parse()
        
        print("Patient 2 Data:")
        print(f"Status: {parser2.get_parse_result().status.value}")
        print(f"Confidence: {parser2.get_parse_result().confidence:.2f}")
        print(f"Summary: {parser2.get_patient_summary()}")
        
        print("\nExtracted Data:")
        for key, value in result2.items():
            print(f"{key}: {value}")
        
        print(f"\nErrors: {parser2.get_parse_result().errors}")
        print(f"Warnings: {parser2.get_parse_result().warnings}")
        
    except Exception as e:
        print(f"Error: {str(e)}")
