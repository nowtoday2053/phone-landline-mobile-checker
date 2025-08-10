# Phone Number Checker Web Application

A modern web application that uses the Numverify API to classify phone numbers from Excel files as mobile, landline, toll-free, or invalid.

## Features

🚀 **Easy File Upload** - Drag & drop or browse to upload Excel files  
📱 **Real-time Processing** - Live progress tracking with current number being processed  
📊 **Visual Results** - Beautiful dashboard showing classification counts  
⬇️ **Download Results** - Get your processed file with new "LineType" column  
🎯 **Auto-detection** - Automatically finds phone number columns  
⚡ **Rate Limited** - Built-in 1-second delays to respect API limits  

## Quick Start

### 1. Install Dependencies
```bash
pip install -r requirements.txt
```

### 2. Set Up Your API Key
Create a `.env` file in the project directory:
```bash
NUMVERIFY_API_KEY=your_actual_api_key_here
```
**⚠️ NEVER commit the .env file to git! It's already in .gitignore**

### 3. Start the Web Application
```bash
python app.py
```

### 3. Open Your Browser
Navigate to: `http://localhost:5000`

### 4. Upload Your Excel File
- Click "Choose File" or drag & drop your Excel file
- The file should contain American phone numbers
- Optionally specify the column name (auto-detection works great!)
- Click "Start Processing"

### 5. Monitor Progress
- Watch the real-time progress bar
- See which number is currently being processed
- Get live updates on classification counts

### 6. Download Results
- When complete, click "Download Results"
- Your file will include the new "LineType" column with classifications:
  - `mobile` - Mobile/cell phone numbers
  - `landline` - Fixed-line phone numbers  
  - `toll_free` - Toll-free numbers
  - `invalid` - Invalid or non-existent numbers
  - `empty` - Empty cells in your data
  - `error` - API errors (network issues, etc.)

## File Requirements

- **Format**: Excel files (.xlsx or .xls)
- **Size**: Maximum 16MB
- **Content**: American phone numbers in any column
- **Phone Format**: Any format (the app cleans formatting automatically)

## API Information

This application uses the Numverify API to validate and classify phone numbers. The API key is already configured in the application.

**Rate Limiting**: The app includes a 1-second delay between API calls to respect rate limits and ensure reliable processing.

## Command Line Version

If you prefer the command line version, you can still use `phone_number_checker.py`:

```bash
python phone_number_checker.py
```

Make sure your Excel file is named `phone_numbers.xlsx` or update the script.

## Troubleshooting

### Common Issues

1. **"No file selected" error**: Make sure you've selected an Excel file (.xlsx or .xls)

2. **Processing fails**: Check that your Excel file contains phone numbers and isn't corrupted

3. **API errors**: If you see many "error" classifications, there might be network issues or API rate limiting

4. **Port already in use**: If port 5000 is busy, the app will show an error. Stop any other applications using that port.

### Getting Help

- Check the browser console (F12) for JavaScript errors
- Look at the terminal running the Flask app for Python errors
- Ensure all dependencies are installed correctly

## Technical Details

- **Backend**: Flask (Python web framework)
- **Frontend**: Modern HTML5 with vanilla JavaScript
- **Data Processing**: Pandas for Excel file handling
- **API Integration**: Requests library for Numverify API calls
- **File Handling**: Werkzeug for secure file uploads

The application processes files asynchronously, so you can upload a file and monitor progress in real-time without blocking the web interface.
