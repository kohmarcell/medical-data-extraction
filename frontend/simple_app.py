"""
Simple Flask Web Interface for Medical Data Extraction
Alternative to Streamlit that avoids WebSocket issues
"""

from flask import Flask, render_template_string, request, jsonify, redirect, url_for
import requests
import json
import os
from werkzeug.utils import secure_filename

app = Flask(__name__)
app.config['UPLOAD_FOLDER'] = 'uploads'
app.config['MAX_CONTENT_LENGTH'] = 16 * 1024 * 1024  # 16MB max file size

# Create upload directory if it doesn't exist
os.makedirs(app.config['UPLOAD_FOLDER'], exist_ok=True)

# API URL
API_URL = "http://127.0.0.1:8000"

# HTML Template
HTML_TEMPLATE = """
<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <meta name="viewport" content="width=device-width, initial-scale=1.0">
    <title>Medical Data Extractor 👩‍⚕️</title>
    <style>
        body {
            font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif;
            max-width: 1200px;
            margin: 0 auto;
            padding: 20px;
            background-color: #f5f5f5;
        }
        .container {
            background: white;
            padding: 30px;
            border-radius: 10px;
            box-shadow: 0 2px 10px rgba(0,0,0,0.1);
        }
        h1 {
            color: #2c3e50;
            text-align: center;
            margin-bottom: 30px;
        }
        .upload-section {
            border: 2px dashed #3498db;
            padding: 40px;
            text-align: center;
            margin-bottom: 30px;
            border-radius: 8px;
            background-color: #ecf0f1;
        }
        .file-input {
            margin: 20px 0;
        }
        .file-input input[type="file"] {
            padding: 10px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            width: 100%;
            max-width: 400px;
        }
        .radio-group {
            margin: 20px 0;
        }
        .radio-group label {
            margin: 0 15px;
            font-weight: bold;
        }
        .btn {
            background-color: #3498db;
            color: white;
            padding: 12px 30px;
            border: none;
            border-radius: 5px;
            cursor: pointer;
            font-size: 16px;
            margin: 10px;
        }
        .btn:hover {
            background-color: #2980b9;
        }
        .btn:disabled {
            background-color: #95a5a6;
            cursor: not-allowed;
        }
        .results-section {
            display: none;
            margin-top: 30px;
        }
        .two-column {
            display: grid;
            grid-template-columns: 1fr 1fr;
            gap: 20px;
        }
        .preview-section, .data-section {
            padding: 20px;
            border: 1px solid #ddd;
            border-radius: 8px;
        }
        .form-group {
            margin-bottom: 15px;
        }
        .form-group label {
            display: block;
            margin-bottom: 5px;
            font-weight: bold;
            color: #2c3e50;
        }
        .form-group input, .form-group textarea {
            width: 100%;
            padding: 8px;
            border: 1px solid #bdc3c7;
            border-radius: 4px;
            font-size: 14px;
        }
        .form-group textarea {
            height: 80px;
            resize: vertical;
        }
        .success {
            background-color: #d4edda;
            color: #155724;
            padding: 15px;
            border-radius: 5px;
            margin: 20px 0;
        }
        .error {
            background-color: #f8d7da;
            color: #721c24;
            padding: 15px;
            border-radius: 5px;
            margin: 20px 0;
        }
        .loading {
            text-align: center;
            padding: 20px;
        }
        .spinner {
            border: 4px solid #f3f3f3;
            border-top: 4px solid #3498db;
            border-radius: 50%;
            width: 40px;
            height: 40px;
            animation: spin 1s linear infinite;
            margin: 0 auto;
        }
        @keyframes spin {
            0% { transform: rotate(0deg); }
            100% { transform: rotate(360deg); }
        }
    </style>
</head>
<body>
    <div class="container">
        <h1>Medical Data Extractor 👩‍⚕️</h1>

        <div class="upload-section">
            <h2>Upload Medical Document</h2>
            <form id="uploadForm" enctype="multipart/form-data">
                <div class="file-input">
                    <input type="file" name="file" accept=".pdf" required>
                </div>

                <div class="radio-group">
                    <label><input type="radio" name="file_format" value="prescription" required> Prescription</label>
                    <label><input type="radio" name="file_format" value="patient_details" required> Patient Details</label>
                </div>

                <button type="submit" class="btn">Upload & Process PDF</button>
            </form>
        </div>

        <div id="loadingSection" class="loading" style="display: none;">
            <div class="spinner"></div>
            <p>Processing document... Please wait.</p>
        </div>

        <div id="resultsSection" class="results-section">
            <div class="two-column">
                <div class="preview-section">
                    <h3>Document Preview</h3>
                    <div id="previewContent">
                        <p>Document preview will appear here...</p>
                    </div>
                </div>

                <div class="data-section">
                    <h3>Extracted Data</h3>
                    <form id="dataForm">
                        <div id="formFields">
                            <!-- Form fields will be dynamically inserted here -->
                        </div>
                        <button type="submit" class="btn">Submit to Database</button>
                    </form>
                </div>
            </div>
        </div>

        <div id="messageArea"></div>
    </div>

    <script>
        document.getElementById('uploadForm').addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const loadingSection = document.getElementById('loadingSection');
            const resultsSection = document.getElementById('resultsSection');
            const messageArea = document.getElementById('messageArea');

            // Show loading
            loadingSection.style.display = 'block';
            resultsSection.style.display = 'none';
            messageArea.innerHTML = '';

            try {
                const response = await fetch('/upload', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    displayResults(data);
                } else {
                    messageArea.innerHTML = `<div class="error">Error: ${data.error || 'Unknown error occurred'}</div>`;
                }
            } catch (error) {
                messageArea.innerHTML = `<div class="error">Network error: ${error.message}</div>`;
            } finally {
                loadingSection.style.display = 'none';
            }
        });

        document.getElementById('dataForm').addEventListener('submit', async function(e) {
            e.preventDefault();

            const formData = new FormData(this);
            const messageArea = document.getElementById('messageArea');

            try {
                const response = await fetch('/submit', {
                    method: 'POST',
                    body: formData
                });

                const data = await response.json();

                if (response.ok) {
                    messageArea.innerHTML = `<div class="success">${data.message}</div>`;
                    this.reset();
                    document.getElementById('resultsSection').style.display = 'none';
                } else {
                    messageArea.innerHTML = `<div class="error">Error: ${data.error || 'Unknown error occurred'}</div>`;
                }
            } catch (error) {
                messageArea.innerHTML = `<div class="error">Network error: ${error.message}</div>`;
            }
        });

        function displayResults(data) {
            const resultsSection = document.getElementById('resultsSection');
            const formFields = document.getElementById('formFields');
            const fileFormat = data.file_format;

            // Clear previous form fields
            formFields.innerHTML = '';

            // Create form fields based on document type
            if (fileFormat === 'prescription') {
                formFields.innerHTML = `
                    <div class="form-group">
                        <label>Patient Name:</label>
                        <input type="text" name="name" value="${data.patient_name || ''}" required>
                    </div>
                    <div class="form-group">
                        <label>Address:</label>
                        <input type="text" name="address" value="${data.patient_address || ''}">
                    </div>
                    <div class="form-group">
                        <label>Medicines:</label>
                        <textarea name="medicines" required>${data.medicines || ''}</textarea>
                    </div>
                    <div class="form-group">
                        <label>Directions:</label>
                        <textarea name="directions" required>${data.directions || ''}</textarea>
                    </div>
                    <div class="form-group">
                        <label>Refill:</label>
                        <input type="text" name="refill" value="${data.refill || ''}">
                    </div>
                    <input type="hidden" name="document_type" value="prescription">
                `;
            } else if (fileFormat === 'patient_details') {
                formFields.innerHTML = `
                    <div class="form-group">
                        <label>Patient Name:</label>
                        <input type="text" name="name" value="${data.patient_name || ''}" required>
                    </div>
                    <div class="form-group">
                        <label>Phone Number:</label>
                        <input type="text" name="phone" value="${data.phone_no || ''}" required>
                    </div>
                    <div class="form-group">
                        <label>Vaccination Status:</label>
                        <input type="text" name="vacc_status" value="${data.vaccination_status || ''}" required>
                    </div>
                    <div class="form-group">
                        <label>Medical Problems:</label>
                        <textarea name="med_problems" required>${data.medical_problems || ''}</textarea>
                    </div>
                    <div class="form-group">
                        <label>Insurance Status:</label>
                        <input type="text" name="has_insurance" value="${data.has_insurance || ''}" required>
                    </div>
                    <input type="hidden" name="document_type" value="patient_details">
                `;
            }

            // Show preview (simplified - just show file was processed)
            document.getElementById('previewContent').innerHTML = `
                <p><strong>File:</strong> ${data.filename || 'PDF Document'}</p>
                <p><strong>Type:</strong> ${fileFormat === 'prescription' ? 'Medical Prescription' : 'Patient Details'}</p>
                <p><strong>Status:</strong> ✅ Successfully processed</p>
            `;

            resultsSection.style.display = 'block';
        }
    </script>
</body>
</html>
"""

@app.route('/')
def index():
    return render_template_string(HTML_TEMPLATE)

@app.route('/upload', methods=['POST'])
def upload_file():
    try:
        if 'file' not in request.files:
            return jsonify({'error': 'No file selected'}), 400

        file = request.files['file']
        file_format = request.form.get('file_format')

        if file.filename == '':
            return jsonify({'error': 'No file selected'}), 400

        if file and file.filename.endswith('.pdf'):
            # Call the backend API
            files = {'file': (file.filename, file.stream, 'application/pdf')}
            data = {'file_format': file_format}

            response = requests.post(f"{API_URL}/extract_from_doc", files=files, data=data)

            if response.status_code == 200:
                result = response.json()
                # Add file info and format to result
                result['file_format'] = file_format
                result['filename'] = file.filename
                return jsonify(result)
            else:
                return jsonify({'error': 'Failed to process document'}), 500

        return jsonify({'error': 'Invalid file type. Please upload a PDF.'}), 400

    except Exception as e:
        return jsonify({'error': f'Upload failed: {str(e)}'}), 500

@app.route('/submit', methods=['POST'])
def submit_data():
    try:
        document_type = request.form.get('document_type')

        if document_type == 'prescription':
            # Submit prescription data
            data = {
                'name': request.form.get('name'),
                'address': request.form.get('address'),
                'medicines': request.form.get('medicines'),
                'directions': request.form.get('directions'),
                'refill': request.form.get('refill')
            }
            response = requests.post(f"{API_URL}/prescription", data=data)

        elif document_type == 'patient_details':
            # Submit patient data
            data = {
                'name': request.form.get('name'),
                'phone': request.form.get('phone'),
                'vacc_status': request.form.get('vacc_status'),
                'med_problems': request.form.get('med_problems'),
                'has_insurance': request.form.get('has_insurance')
            }
            response = requests.post(f"{API_URL}/patient_details", data=data)

        else:
            return jsonify({'error': 'Invalid document type'}), 400

        if response.status_code == 200:
            return jsonify({'message': 'Data successfully saved to database!'})
        else:
            return jsonify({'error': 'Failed to save data to database'}), 500

    except Exception as e:
        return jsonify({'error': f'Submission failed: {str(e)}'}), 500

@app.route('/api-status')
def api_status():
    """Check if backend API is running"""
    try:
        response = requests.get(f"{API_URL}/", timeout=5)
        if response.status_code == 200:
            return jsonify({'status': 'API is running', 'url': API_URL})
        else:
            return jsonify({'status': 'API responded with error', 'code': response.status_code})
    except requests.exceptions.RequestException:
        return jsonify({'status': 'API is not reachable', 'url': API_URL})

if __name__ == '__main__':
    print("Medical Data Extractor - Web Interface")
    print("=" * 50)
    print("Starting Flask web server...")
    print(f"Frontend URL: http://localhost:5000")
    print(f"Backend API: {API_URL}")
    print("=" * 50)

    app.run(host='0.0.0.0', port=5000, debug=False)