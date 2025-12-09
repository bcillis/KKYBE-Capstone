#!/bin/bash
# Quick start script for web interface

echo "╔══════════════════════════════════════════════════════════╗"
echo "║  Starting Kafka Remote Storage Testing - Web Interface  ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo ""

# Check if we're in the right directory
if [ ! -f "setup.py" ]; then
    echo "❌ Error: Please run from project root directory"
    exit 1
fi

# Check if dependencies are installed
if ! python3 -c "import kafka" 2>/dev/null; then
    echo "📦 Installing dependencies..."
    pip install -q -r requirements.txt
    pip install -q -e .
    echo "✓ Dependencies installed"
fi

# Change to web interface directory
cd web_interface

# Start the server
echo "🚀 Starting web server on http://localhost:8080"
echo ""
echo "Press Ctrl+C to stop the server"
echo ""

python3 app.py
