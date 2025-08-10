import pandas as pd
import requests
import time
import sys
from typing import Dict, Any

def check_phone_number(phone_number: str, api_key: str) -> Dict[str, Any]:
    """
    Check a phone number using the Numverify API.
    
    Args:
        phone_number (str): The phone number to check
        api_key (str): Your Numverify API key
        
    Returns:
        Dict containing the API response
    """
    # Clean the phone number (remove spaces, dashes, parentheses)
    cleaned_number = ''.join(filter(str.isdigit, str(phone_number)))
    
    # Numverify API endpoint
    url = "http://apilayer.net/api/validate"
    
    params = {
        "access_key": api_key,
        "number": cleaned_number,
        "country_code": "US",  # Since all numbers are American
        "format": 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        print(f"Error checking number {phone_number}: {e}")
        return {"valid": False, "line_type": "error", "error": str(e)}

def determine_line_type(api_response: Dict[str, Any]) -> str:
    """
    Determine the line type based on the Numverify API response.
    
    Args:
        api_response (Dict): The API response
        
    Returns:
        str: The line type (mobile, landline, toll_free, invalid, or error)
    """
    if "error" in api_response:
        return "error"
    
    if not api_response.get("valid", False):
        return "invalid"
    
    line_type = api_response.get("line_type", "").lower()
    
    # Map Numverify line types to our categories
    if line_type in ["mobile", "cell"]:
        return "mobile"
    elif line_type in ["landline", "fixed_line"]:
        return "landline"
    elif line_type in ["toll_free", "tollfree"]:
        return "toll_free"
    else:
        # If we get a valid response but unknown line type, return it as is
        return line_type if line_type else "unknown"

def process_phone_numbers(input_file: str, output_file: str, api_key: str, phone_column: str = None):
    """
    Process phone numbers from an Excel file using the Numverify API.
    
    Args:
        input_file (str): Path to the input Excel file
        output_file (str): Path to the output Excel file
        api_key (str): Your Numverify API key
        phone_column (str): Name of the column containing phone numbers (auto-detected if None)
    """
    try:
        # Read the Excel file
        print(f"Reading Excel file: {input_file}")
        df = pd.read_excel(input_file)
        
        print(f"Found {len(df)} rows in the Excel file")
        print(f"Columns: {list(df.columns)}")
        
        # Auto-detect phone number column if not specified
        if phone_column is None:
            # Look for common phone number column names
            phone_columns = [col for col in df.columns if 
                           any(keyword in col.lower() for keyword in ['phone', 'number', 'tel', 'mobile', 'cell'])]
            
            if phone_columns:
                phone_column = phone_columns[0]
                print(f"Auto-detected phone number column: '{phone_column}'")
            else:
                # If no obvious column found, use the first column
                phone_column = df.columns[0]
                print(f"Using first column as phone number column: '{phone_column}'")
        
        # Validate that the phone column exists
        if phone_column not in df.columns:
            raise ValueError(f"Column '{phone_column}' not found in the Excel file")
        
        # Initialize the LineType column
        df['LineType'] = ''
        
        # Process each phone number
        total_numbers = len(df)
        for index, row in df.iterrows():
            phone_number = row[phone_column]
            
            # Skip empty or NaN values
            if pd.isna(phone_number) or str(phone_number).strip() == '':
                df.at[index, 'LineType'] = 'empty'
                continue
            
            print(f"Processing {index + 1}/{total_numbers}: {phone_number}")
            
            # Call the Numverify API
            api_response = check_phone_number(phone_number, api_key)
            
            # Determine line type
            line_type = determine_line_type(api_response)
            df.at[index, 'LineType'] = line_type
            
            print(f"  Result: {line_type}")
            
            # Add delay to avoid rate limits (except for the last iteration)
            if index < total_numbers - 1:
                time.sleep(1)
        
        # Save the results to a new Excel file
        print(f"\nSaving results to: {output_file}")
        df.to_excel(output_file, index=False)
        print("Processing complete!")
        
        # Print summary
        line_type_counts = df['LineType'].value_counts()
        print("\nSummary:")
        for line_type, count in line_type_counts.items():
            print(f"  {line_type}: {count}")
            
    except FileNotFoundError:
        print(f"Error: Input file '{input_file}' not found.")
        sys.exit(1)
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)

def main():
    """Main function to run the phone number checker."""
    
    # Configuration
    API_KEY = "YOUR_API_KEY_HERE"  # Replace with your actual API key
    INPUT_FILE = "phone_numbers.xlsx"  # Change this to your input file name
    OUTPUT_FILE = "phone_numbers_checked.xlsx"
    
    print("Phone Number Checker using Numverify API")
    print("=" * 50)
    
    # Check if input file exists
    import os
    if not os.path.exists(INPUT_FILE):
        print(f"Input file '{INPUT_FILE}' not found.")
        print("Please make sure your Excel file is in the same directory as this script.")
        print("If your file has a different name, update the INPUT_FILE variable in the script.")
        return
    
    # Process the phone numbers
    process_phone_numbers(INPUT_FILE, OUTPUT_FILE, API_KEY)

if __name__ == "__main__":
    main()
