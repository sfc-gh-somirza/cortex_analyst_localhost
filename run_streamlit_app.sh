#!/bin/bash

# Streamlit Cortex Analyst App Runner
# This script helps you set up and run the Streamlit app

set -e

echo "========================================"
echo "Snowflake Cortex Analyst - Streamlit App"
echo "========================================"
echo ""

# Check if Python is installed
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed. Please install Python 3.8 or higher."
    exit 1
fi

echo "✓ Python 3 found: $(python3 --version)"

# Check if config file exists
CONFIG_FILE="$HOME/.snowflake/config.toml"
if [ ! -f "$CONFIG_FILE" ]; then
    echo ""
    echo "⚠️  Configuration file not found!"
    echo ""
    echo "Please create $CONFIG_FILE"
    echo "You can use config.toml.example as a template:"
    echo ""
    echo "    mkdir -p ~/.snowflake"
    echo "    cp config.toml.example ~/.snowflake/config.toml"
    echo "    # Edit the file with your Snowflake credentials"
    echo ""
    read -p "Do you want to copy the example config now? (y/n) " -n 1 -r
    echo ""
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        mkdir -p ~/.snowflake
        cp config.toml.example ~/.snowflake/config.toml
        echo "✓ Config file copied to ~/.snowflake/config.toml"
        echo ""
        echo "Please edit this file with your Snowflake credentials before running the app."
        echo "You can edit it using: nano ~/.snowflake/config.toml"
        exit 0
    else
        echo "Exiting. Please create the config file manually."
        exit 1
    fi
fi

echo "✓ Configuration file found"

# Check if virtual environment exists
if [ ! -d "venv" ]; then
    echo ""
    echo "📦 Creating virtual environment..."
    python3 -m venv venv
    echo "✓ Virtual environment created"
fi

# Activate virtual environment
echo "📦 Activating virtual environment..."
source venv/bin/activate

# Check if dependencies are installed
if [ ! -f "venv/lib/python*/site-packages/streamlit/__init__.py" ]; then
    echo ""
    echo "📦 Installing dependencies..."
    pip install --upgrade pip
    pip install -r requirements_streamlit.txt
    echo "✓ Dependencies installed"
else
    echo "✓ Dependencies already installed"
fi

echo ""
echo "=========================================="
echo "🚀 Starting Streamlit App..."
echo "=========================================="
echo ""
echo "The app will open in your browser at http://localhost:8501"
echo "Press Ctrl+C to stop the server"
echo ""

# Run Streamlit
streamlit run streamlit_cortex_app.py

