# API Pentesting Tool

A modern PyQt6 desktop application for concurrent API testing and pentesting. This tool enables you to create multiple users, perform bulk login operations, and test API endpoints concurrently with configurable result export options.

## Quick Start

**Windows (PowerShell):**
```powershell
.\setup.bat
.venv\Scripts\activate
python main.py
```

**Windows (Command Prompt):**
```cmd
setup.bat
.venv\Scripts\activate
python main.py
```

**Linux/Mac:**
```bash
chmod +x setup.sh && ./setup.sh
source .venv/bin/activate
python main.py
```

## Features

### 1. User Creation
- Create multiple users concurrently with configurable parameters
- Support for phone number patterns, password patterns, name patterns
- Device information configuration (device_id, device_name, device_os)
- Real-time progress tracking
- Export created users to JSON

### 2. Bulk Login
- Load users from JSON files
- Select multiple users for login
- Concurrent login execution
- Token management per user
- Export login results to JSON

### 3. API Testing
- Test any API endpoint with logged-in users
- Support for all HTTP methods (GET, POST, PUT, DELETE, PATCH)
- Support for all request types:
  - JSON body
  - Form data
  - Multipart/form-data (with file uploads)
  - Raw text
  - URL encoded
- Configurable headers, query parameters, path parameters
- Concurrent execution with progress tracking

### 4. Results Management
- **Preview Mode** (default): View results in GUI only
- **Separate Mode**: Save per-user results to `results/{user_id}/response.json`
- **Merged Mode**: Single JSON file with all results
- Each result includes:
  - User ID
  - Endpoint and method
  - Full request details (URL, headers, body, query params)
  - Full response details (status code, headers, body)
  - Response time
  - Success/failure status
  - Timestamp

### 5. System Resource Monitoring
- Real-time CPU and memory monitoring
- Thread pool size validation with warnings
- Resource usage warnings before execution
- Auto-suggest optimal thread pool size

## Installation

1. Install Python 3.8 or higher

2. Create and activate a virtual environment:

**Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\activate
```

**Windows (Command Prompt):**
```cmd
python -m venv .venv
.venv\Scripts\activate
```

**Linux/Mac:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```

3. Install dependencies:
```bash
pip install -r requirements.txt
```

## Usage

### Starting the Application

**Make sure the virtual environment is activated first:**

**Windows:**
```bash
.venv\Scripts\activate
python main.py
```

**Linux/Mac:**
```bash
source .venv/bin/activate
python main.py
```

Or use the setup scripts:
- **Windows**: Run `setup.bat` (double-click or run from command prompt)
- **Linux/Mac**: Run `chmod +x setup.sh && ./setup.sh`

### Creating Users

1. Navigate to the "User Creation" tab
2. Configure user parameters:
   - Number of users to create
   - Base phone number (will auto-increment)
   - Password pattern
   - Name patterns
   - Gender
   - Device information
3. Click "Create Users"
4. Monitor progress in the status log
5. Export created users to JSON if needed

### Logging In Users

1. Navigate to the "Login" tab
2. Load users from JSON file (or use users created in previous step)
3. Select users to login (use "Select All" checkbox)
4. Click "Login Selected Users"
5. Monitor progress and export results

### Testing API Endpoints

1. Navigate to the "API Testing" tab
2. Configure endpoint:
   - HTTP method (GET, POST, PUT, DELETE, PATCH)
   - API path
   - Request type (JSON, form-data, multipart, raw, urlencoded)
   - Headers (JSON format)
   - Body (JSON format)
3. Select logged-in users for testing
4. Click "Run Tests"
5. View results in the "Results" tab

### Viewing and Exporting Results

1. Navigate to the "Results" tab
2. View all test results in the table
3. Filter results using the search box
4. Double-click a result to view detailed information
5. Select export format (preview, separate, merged)
6. Click "Export Results"

## Configuration

### Global Settings (Config Panel)

- **Base URL**: Base API URL (e.g., `http://localhost:3001/api/v1`)
- **Thread Pool Size**: Number of concurrent requests (configurable, with warnings)
- **Export Format**: Default export format (preview, separate, merged)
- **System Resources**: Real-time CPU and memory monitoring

### Resource Warnings

The application monitors system resources and warns you if:
- Thread pool size may overwhelm the system
- High CPU usage detected
- High memory usage detected
- Insufficient memory for selected thread pool size

You can choose to continue anyway or cancel the operation.

## Project Structure

```
z_sandbox/api-tester/
├── main.py                 # Application entry point
├── gui/
│   ├── main_window.py     # Main PyQt6 window
│   ├── widgets/           # Tab widgets
│   └── dialogs/           # Dialog widgets
├── core/
│   ├── api_client.py       # HTTP client
│   ├── user_manager.py     # User management
│   ├── test_runner.py      # Test execution
│   └── result_handler.py   # Result export
├── models/
│   ├── user.py            # User model
│   ├── endpoint.py        # Endpoint model
│   └── result.py          # Result model
├── utils/
│   └── resource_monitor.py # Resource monitoring
├── config/
│   └── settings.py        # Application settings
├── requirements.txt
└── README.md
```

## Example Workflow

1. **Create 100 users**:
   - Go to User Creation tab
   - Set number of users to 100
   - Configure phone pattern (e.g., 14123321, will increment)
   - Click "Create Users"
   - Export to `users.json`

2. **Login all users**:
   - Go to Login tab
   - Load `users.json`
   - Select all users
   - Click "Login Selected Users"
   - Export to `login_results.json`

3. **Test API endpoint**:
   - Go to API Testing tab
   - Configure endpoint (e.g., POST `/social` with JSON body)
   - Select logged-in users
   - Click "Run Tests"

4. **View and export results**:
   - Go to Results tab
   - View all test results
   - Export in desired format

## Result Format

Each result includes complete request and response information:

```json
{
  "user_id": "12345",
  "endpoint": "/api/v1/social",
  "method": "POST",
  "request": {
    "url": "https://api.example.com/api/v1/social",
    "method": "POST",
    "headers": {...},
    "body": {...},
    "query_params": {...}
  },
  "response": {
    "status_code": 200,
    "headers": {...},
    "body": {...}
  },
  "timestamp": "2025-01-XX...",
  "success": true,
  "response_time_ms": 123.45
}
```

## Notes

- The application is generic and can work with any backend API
- Thread pool size should be adjusted based on system resources
- Resource warnings help prevent system overload
- All operations support concurrent execution for performance
- Results can be exported in multiple formats for analysis

## Troubleshooting

### High CPU/Memory Usage
- Reduce thread pool size
- Wait for system resources to free up
- Check resource warnings before execution

### Network Errors
- Verify base URL is correct
- Check network connectivity
- Verify API endpoints are accessible

### Import Errors
- Ensure all dependencies are installed: `pip install -r requirements.txt`
- Verify Python version is 3.8 or higher

## License

This tool is for pentesting and testing purposes only. Use responsibly and only on systems you own or have permission to test.