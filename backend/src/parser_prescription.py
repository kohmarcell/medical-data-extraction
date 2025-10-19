"""
Enhanced Prescription Parser

This module provides enhanced prescription parsing capabilities with improved
pattern matching, validation, and error handling.
"""

import logging
import re
from typing import List, Dict, Any

from parser_generic import MedicalDocParser, FieldPattern, ParseResult, ParserStatus
from exceptions import ParsingError, ValidationError

logger = logging.getLogger(__name__)


class PrescriptionParser(MedicalDocParser):
    """
    Enhanced parser for medical prescription documents
    
    Extracts patient information, medications, directions, and refill information
    from prescription documents with improved accuracy and validation.
    """
    
    def __init__(self, text: str, strict_mode: bool = False):
        """
        Initialize prescription parser
        
        Args:
            text: Extracted text from prescription document
            strict_mode: If True, raises exceptions for missing required fields
        """
        super().__init__(text, strict_mode)
        logger.debug(f"Initialized PrescriptionParser with strict_mode={strict_mode}")
    
    def get_field_patterns(self) -> List[FieldPattern]:
        """
        Get field patterns for prescription parsing
        
        Returns:
            List of field patterns for prescription extraction
        """
        return [
            FieldPattern(
                name="patient_name",
                pattern=r"Name:\s*(.+?)\s*(?:Date|Dob|DOB)",
                flags=re.IGNORECASE,
                required=True,
                validator="name",
                formatter="title",
                fallback_patterns=[
                    r"Patient:\s*(.+?)\s*(?:Date|Dob|DOB)",
                    r"Name:\s*(.+?)\s*\n",
                    r"Patient\s*Name:\s*(.+?)\s*\n"
                ]
            ),
            FieldPattern(
                name="patient_address",
                pattern=r"Address:\s*(.+?)\s*(?:City|State|Zip|Phone|\n\n)",
                flags=re.IGNORECASE | re.DOTALL,
                required=False,
                validator="address",
                fallback_patterns=[
                    r"Location:\s*(.+?)\s*(?:City|State|Zip|Phone|\n\n)",
                    r"Addr:\s*(.+?)\s*(?:City|State|Zip|Phone|\n\n)"
                ]
            ),
            FieldPattern(
                name="medicines",
                pattern=r"(?:Medications|Medicine|Drugs|Rx):\s*(.+?)\s*(?:Directions|Instructions|Take)",
                flags=re.IGNORECASE | re.DOTALL,
                required=True,
                fallback_patterns=[
                    r"(.+?)\s*(?:Directions|Instructions|Take)",
                    r"Medications?:\s*(.+?)\s*(?:Directions|Instructions)",
                    r"Rx:\s*(.+?)\s*(?:Directions|Instructions)"
                ]
            ),
            FieldPattern(
                name="directions",
                pattern=r"Directions?:\s*(.+?)\s*(?:Refill|Refills|Next|Follow)",
                flags=re.IGNORECASE | re.DOTALL,
                required=True,
                fallback_patterns=[
                    r"Instructions?:\s*(.+?)\s*(?:Refill|Refills|Next)",
                    r"Take:\s*(.+?)\s*(?:Refill|Refills)",
                    r"Dosage:\s*(.+?)\s*(?:Refill|Refills)"
                ]
            ),
            FieldPattern(
                name="refill",
                pattern=r"Refill:\s*(\d+)",
                flags=re.IGNORECASE,
                required=False,
                validator="number",
                fallback_patterns=[
                    r"Refills?:\s*(\d+)",
                    r"Refill\s*times?:\s*(\d+)",
                    r"(\d+)\s*refills?"
                ]
            ),
            FieldPattern(
                name="doctor_name",
                pattern=r"Dr\.?\s*([A-Za-z\s]+?)(?:\n|,)",
                flags=re.IGNORECASE,
                required=False,
                validator="name",
                formatter="title"
            ),
            FieldPattern(
                name="date",
                pattern=r"Date:\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
                flags=re.IGNORECASE,
                required=False,
                validator="date",
                formatter="date",
                fallback_patterns=[
                    r"Date:\s*(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})",
                    r"(\d{1,2}[\/\-\.]\d{1,2}[\/\-\.]\d{2,4})"
                ]
            )
        ]
    
    def parse(self) -> Dict[str, Any]:
        """
        Parse prescription document and extract all fields
        
        Returns:
            Dictionary containing extracted prescription data
        """
        try:
            logger.info("Starting prescription parsing")
            
            # Get field patterns
            patterns = self.get_field_patterns()
            
            # Extract each field
            for pattern in patterns:
                value = self.extract_field(pattern)
                if value is not None:
                    # Special processing for medicines
                    if pattern.name == "medicines":
                        self.fields[pattern.name] = self._process_medicines(value)
                    # Special processing for directions
                    elif pattern.name == "directions":
                        self.fields[pattern.name] = self._process_directions(value)
                    # Special processing for refill
                    elif pattern.name == "refill":
                        self.fields[pattern.name] = self._process_refill(value)
                    else:
                        self.fields[pattern.name] = value
            
            # Add additional parsing for medication details
            self._extract_medication_details()
            
            # Log parsing results
            result = self.get_parse_result()
            logger.info(f"Prescription parsing completed with status: {result.status.value}")
            
            if self.errors:
                logger.warning(f"Parsing errors: {self.errors}")
            if self.warnings:
                logger.info(f"Parsing warnings: {self.warnings}")
            
            return self.fields
            
        except Exception as e:
            logger.error(f"Prescription parsing failed: {str(e)}")
            raise ParsingError(f"Failed to parse prescription: {str(e)}",
                            document_type="prescription")
    
    def _process_medicines(self, medicines_text: str) -> List[Dict[str, str]]:
        """
        Process medicines text and extract individual medications
        
        Args:
            medicines_text: Raw medicines text
            
        Returns:
            List of medication dictionaries
        """
        try:
            medications = []
            
            # Split by common separators
            med_lines = re.split(r'[\n,;]+', medicines_text)
            
            for med_line in med_lines:
                med_line = med_line.strip()
                if not med_line:
                    continue
                
                # Extract medication name and dosage
                med_info = self._extract_medication_info(med_line)
                if med_info:
                    medications.append(med_info)
            
            return medications
            
        except Exception as e:
            logger.error(f"Medicine processing failed: {str(e)}")
            return [{"name": medicines_text, "dosage": "", "frequency": ""}]
    
    def _extract_medication_info(self, med_line: str) -> Dict[str, str]:
        """
        Extract individual medication information
        
        Args:
            med_line: Single medication line
            
        Returns:
            Dictionary with medication info
        """
        try:
            # Pattern for medication with dosage
            med_pattern = r"([A-Za-z\s]+?)(\d+(?:\.\d+)?\s*(?:mg|g|ml|mcg|units?)?)"
            match = re.search(med_pattern, med_line, re.IGNORECASE)
            
            if match:
                name = match.group(1).strip()
                dosage = match.group(2).strip()
                
                # Extract frequency if present
                frequency = ""
                remaining_text = med_line[match.end():].strip()
                if remaining_text:
                    frequency = remaining_text
                
                return {
                    "name": name,
                    "dosage": dosage,
                    "frequency": frequency
                }
            else:
                # If no dosage found, treat entire line as medication name
                return {
                    "name": med_line,
                    "dosage": "",
                    "frequency": ""
                }
                
        except Exception as e:
            logger.error(f"Medication info extraction failed: {str(e)}")
            return {"name": med_line, "dosage": "", "frequency": ""}
    
    def _process_directions(self, directions_text: str) -> str:
        """
        Process and clean directions text
        
        Args:
            directions_text: Raw directions text
            
        Returns:
            Cleaned directions text
        """
        try:
            # Remove extra whitespace and normalize
            cleaned = re.sub(r'\s+', ' ', directions_text.strip())
            
            # Remove common OCR artifacts
            cleaned = re.sub(r'[^\w\s\-\.\,\:\;\/\&\@\#]', '', cleaned)
            
            return cleaned
            
        except Exception as e:
            logger.error(f"Directions processing failed: {str(e)}")
            return directions_text
    
    def _process_refill(self, refill_text: str) -> int:
        """
        Process refill information
        
        Args:
            refill_text: Raw refill text
            
        Returns:
            Number of refills as integer
        """
        try:
            # Extract numeric value
            match = re.search(r'(\d+)', refill_text)
            if match:
                return int(match.group(1))
            return 0
            
        except Exception as e:
            logger.error(f"Refill processing failed: {str(e)}")
            return 0
    
    def _extract_medication_details(self) -> None:
        """
        Extract additional medication details from the text
        """
        try:
            # Look for common medication patterns that might have been missed
            medication_patterns = [
                r"([A-Za-z]+)\s+(\d+(?:\.\d+)?)\s*(mg|g|ml|mcg)",
                r"Take\s+(\d+(?:\.\d+)?)\s*(?:tablet|capsule|pill)s?\s+(?:daily|every|once|twice)",
                r"(\d+(?:\.\d+)?)\s*(?:tablet|capsule|pill)s?\s+(?:daily|every|once|twice)"
            ]
            
            additional_meds = []
            for pattern in medication_patterns:
                matches = re.findall(pattern, self.processed_text, re.IGNORECASE)
                for match in matches:
                    if isinstance(match, tuple) and len(match) >= 2:
                        med_info = {
                            "name": match[0] if match[0] else "Unknown",
                            "dosage": f"{match[1]} {match[2] if len(match) > 2 else ''}",
                            "frequency": ""
                        }
                        additional_meds.append(med_info)
            
            # Add to medicines if not already present
            if additional_meds and "medicines" not in self.fields:
                self.fields["medicines"] = additional_meds
            elif additional_meds and isinstance(self.fields["medicines"], list):
                # Merge with existing medications, avoiding duplicates
                existing_names = {med["name"] for med in self.fields["medicines"]}
                for med in additional_meds:
                    if med["name"] not in existing_names:
                        self.fields["medicines"].append(med)
            
        except Exception as e:
            logger.error(f"Additional medication details extraction failed: {str(e)}")
    
    def validate_prescription(self) -> bool:
        """
        Validate prescription data completeness
        
        Returns:
            True if prescription data is valid
        """
        try:
            # Check required fields
            required_fields = ["patient_name", "medicines", "directions"]
            
            for field in required_fields:
                if field not in self.fields or not self.fields[field]:
                    self.errors.append(f"Required field {field} is missing or empty")
                    return False
            
            # Validate medications
            if isinstance(self.fields["medicines"], list):
                if not self.fields["medicines"]:
                    self.errors.append("No medications found")
                    return False
            
            return True
            
        except Exception as e:
            logger.error(f"Prescription validation failed: {str(e)}")
            return False
    
    def get_medication_count(self) -> int:
        """
        Get number of medications in prescription
        
        Returns:
            Number of medications
        """
        if "medicines" in self.fields and isinstance(self.fields["medicines"], list):
            return len(self.fields["medicines"])
        return 0
    
    def has_controlled_substances(self) -> bool:
        """
        Check if prescription contains controlled substances
        
        Returns:
            True if controlled substances are present
        """
        try:
            if "medicines" not in self.fields:
                return False
            
            # List of common controlled substances (simplified)
            controlled_substances = [
                "oxycodone", "hydrocodone", "morphine", "codeine", "fentanyl",
                "xanax", "valium", "ativan", "klonopin", "adderall", "ritalin"
            ]
            
            if isinstance(self.fields["medicines"], list):
                for med in self.fields["medicines"]:
                    med_name = med.get("name", "").lower()
                    for controlled in controlled_substances:
                        if controlled in med_name:
                            return True
            
            return False
            
        except Exception as e:
            logger.error(f"Controlled substance check failed: {str(e)}")
            return False


if __name__ == "__main__":
    # Test the enhanced prescription parser
    document_text = """
Dr John Smith, M.D
2 Non-Important Street,
New York, Phone (000)-111-2222

Name: Marta Sharapova Date: 5/11/2022

Address: 9 tennis court, new Russia, DC

Prednisone 20 mg
Lialda 2.4 gram

Directions:

Prednisone, Taper 5 mg every 3 days,
Finish in 2.5 weeks
Lialda - take 2 pill everyday for 1 month

Refill: 2 times
"""

    try:
        parser = PrescriptionParser(document_text, strict_mode=False)
        result = parser.parse()
        
        print("Parsed Prescription Data:")
        print(f"Status: {parser.get_parse_result().status.value}")
        print(f"Confidence: {parser.get_parse_result().confidence:.2f}")
        print(f"Medication Count: {parser.get_medication_count()}")
        print(f"Has Controlled Substances: {parser.has_controlled_substances()}")
        
        print("\nExtracted Data:")
        for key, value in result.items():
            print(f"{key}: {value}")
        
        print(f"\nErrors: {parser.get_parse_result().errors}")
        print(f"Warnings: {parser.get_parse_result().warnings}")
        
    except Exception as e:
        print(f"Error: {str(e)}")