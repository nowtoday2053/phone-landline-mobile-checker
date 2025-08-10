from flask import Flask, render_template, request, jsonify, send_file
import pandas as pd
import requests
import time
import os
import uuid
from werkzeug.utils import secure_filename
from typing import Dict, Any
import threading
import json
from dotenv import load_dotenv

# Load environment variables
load_dotenv()

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['RESULTS_FOLDER'] = 'results'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create directories if they don't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)
os.makedirs(app.config['RESULTS_FOLDER'], exist_ok=True)

# Store processing status
processing_status = {}

# Get API key from environment variable
API_KEY = os.getenv('NUMVERIFY_API_KEY')
if not API_KEY:
    raise ValueError("NUMVERIFY_API_KEY environment variable is required. Create a .env file with your API key.")

def allowed_file(filename):
    """Check if file has allowed extension."""
    return '.' in filename and filename.rsplit('.', 1)[1].lower() in {'xlsx', 'xls'}

def check_phone_number(phone_number: str, api_key: str) -> Dict[str, Any]:
    """Check a phone number using the Numverify API."""
    # Clean the phone number (remove spaces, dashes, parentheses)
    cleaned_number = ''.join(filter(str.isdigit, str(phone_number)))
    
    # Numverify API endpoint
    url = "http://apilayer.net/api/validate"
    
    params = {
        "access_key": api_key,
        "number": cleaned_number,
        "country_code": "US",
        "format": 1
    }
    
    try:
        response = requests.get(url, params=params, timeout=10)
        response.raise_for_status()
        return response.json()
    except requests.exceptions.RequestException as e:
        return {"valid": False, "line_type": "error", "error": str(e)}

def determine_line_type(api_response: Dict[str, Any]) -> str:
    """Determine the line type based on the Numverify API response."""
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
        return line_type if line_type else "unknown"

def process_phone_numbers_async(job_id: str, input_file: str, phone_column: str):
    """Process phone numbers asynchronously."""
    try:
        processing_status[job_id] = {
            'status': 'processing',
            'progress': 0,
            'total': 0,
            'current_number': '',
            'results': {},
            'error': None
        }
        
        # Read the Excel file
        df = pd.read_excel(input_file)
        total_numbers = len(df)
        
        processing_status[job_id]['total'] = total_numbers
        
        # Auto-detect phone number column if not specified
        if not phone_column:
            phone_columns = [col for col in df.columns if 
                           any(keyword in col.lower() for keyword in ['phone', 'number', 'tel', 'mobile', 'cell'])]
            
            if phone_columns:
                phone_column = phone_columns[0]
            else:
                phone_column = df.columns[0]
        
        # Initialize the LineType column
        df['LineType'] = ''
        results_summary = {'mobile': 0, 'landline': 0, 'toll_free': 0, 'invalid': 0, 'error': 0, 'empty': 0, 'unknown': 0}
        
        # Process each phone number
        for index, row in df.iterrows():
            phone_number = row[phone_column]
            
            processing_status[job_id]['progress'] = index + 1
            processing_status[job_id]['current_number'] = str(phone_number)
            
            # Skip empty or NaN values
            if pd.isna(phone_number) or str(phone_number).strip() == '':
                df.at[index, 'LineType'] = 'empty'
                results_summary['empty'] += 1
                continue
            
            # Call the Numverify API
            api_response = check_phone_number(phone_number, API_KEY)
            
            # Determine line type
            line_type = determine_line_type(api_response)
            df.at[index, 'LineType'] = line_type
            
            if line_type in results_summary:
                results_summary[line_type] += 1
            else:
                results_summary['unknown'] += 1
            
            # Add delay to avoid rate limits (except for the last iteration)
            if index < total_numbers - 1:
                time.sleep(1)
        
        # Save the results to a new Excel file
        output_file = os.path.join(app.config['RESULTS_FOLDER'], f'phone_numbers_checked_{job_id}.xlsx')
        df.to_excel(output_file, index=False)
        
        processing_status[job_id] = {
            'status': 'completed',
            'progress': total_numbers,
            'total': total_numbers,
            'current_number': '',
            'results': results_summary,
            'output_file': output_file,
            'error': None
        }
        
    except Exception as e:
        processing_status[job_id] = {
            'status': 'error',
            'progress': 0,
            'total': 0,
            'current_number': '',
            'results': {},
            'error': str(e)
        }

@app.route('/')
def index():
    """Render the main page."""
    return render_template('index.html')

@app.route('/upload', methods=['POST'])
def upload_file():
    """Handle file upload and start processing."""
    if 'file' not in request.files:
        return jsonify({'error': 'No file selected'}), 400
    
    file = request.files['file']
    phone_column = request.form.get('phone_column', '')
    
    if file.filename == '':
        return jsonify({'error': 'No file selected'}), 400
    
    if not allowed_file(file.filename):
        return jsonify({'error': 'Invalid file type. Please upload an Excel file (.xlsx or .xls)'}), 400
    
    try:
        # Save uploaded file
        filename = secure_filename(file.filename)
        job_id = str(uuid.uuid4())
        filepath = os.path.join(app.config['UPLOAD_FOLDER'], f'{job_id}_{filename}')
        file.save(filepath)
        
        # Start processing in background thread
        thread = threading.Thread(
            target=process_phone_numbers_async, 
            args=(job_id, filepath, phone_column)
        )
        thread.daemon = True
        thread.start()
        
        return jsonify({'job_id': job_id, 'message': 'File uploaded successfully. Processing started.'})
        
    except Exception as e:
        return jsonify({'error': f'Error processing file: {str(e)}'}), 500

@app.route('/status/<job_id>')
def get_status(job_id):
    """Get processing status for a job."""
    if job_id not in processing_status:
        return jsonify({'error': 'Job not found'}), 404
    
    return jsonify(processing_status[job_id])

@app.route('/download/<job_id>')
def download_file(job_id):
    """Download the processed file."""
    if job_id not in processing_status:
        return jsonify({'error': 'Job not found'}), 404
    
    status = processing_status[job_id]
    if status['status'] != 'completed':
        return jsonify({'error': 'Processing not completed'}), 400
    
    output_file = status['output_file']
    if not os.path.exists(output_file):
        return jsonify({'error': 'Output file not found'}), 404
    
    return send_file(output_file, as_attachment=True, download_name='phone_numbers_checked.xlsx')

@app.route('/preview/<job_id>')
def preview_columns(job_id):
    """Preview columns from uploaded file."""
    try:
        # This is a simplified preview - in a real app you'd want to store this info during upload
        return jsonify({'columns': ['Phone', 'Number', 'Contact']})  # Placeholder
    except Exception as e:
        return jsonify({'error': str(e)}), 500

if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)
