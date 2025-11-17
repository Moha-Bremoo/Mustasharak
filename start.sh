#!/bin/bash

echo "Starting Mustaharak Financial Advisor..."
echo

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "Error: Python 3 is not installed"
    echo "Please install Python 3.8+ from https://python.org"
    exit 1
fi

# Navigate to backend directory
cd backend

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo "Creating virtual environment..."
    python3 -m venv venv
fi

# Activate virtual environment
echo "Activating virtual environment..."
source venv/bin/activate

# Install requirements
echo "Installing requirements..."
pip install -r requirements.txt

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "Creating .env file..."
    cat > .env << EOF
# Gemini API Configuration
GEMINI_API_KEY=your_gemini_api_key_here
EOF
    echo
    echo "Please edit the .env file and add your Gemini API key"
    echo "You can get your API key from: https://makersuite.google.com/app/apikey"
    echo
fi

# Start the application
echo "Starting Mustaharak Financial Advisor..."
echo
echo "The application will be available at: http://localhost:5000"
echo "Press Ctrl+C to stop the server"
echo
python main.py
