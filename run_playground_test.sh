#!/bin/bash

# Quick start script for testing with LiveKit Playground
# Usage: ./run_playground_test.sh

echo "🚀 LiveKit Playground Test - Quick Start"
echo "========================================"
echo ""

# Check if .env file exists
if [ ! -f ".env" ]; then
    echo "❌ Error: .env file not found!"
    echo ""
    echo "Please create a .env file with your API keys."
    echo "You can copy .env.example and fill in your keys:"
    echo ""
    echo "  cp .env.example .env"
    echo "  # Then edit .env with your actual API keys"
    echo ""
    exit 1
fi

echo "✅ Found .env file"

# Check if venv exists
if [ ! -d "venv" ]; then
    echo "❌ Error: Virtual environment not found!"
    echo ""
    echo "Please create a virtual environment first:"
    echo "  python -m venv venv"
    echo ""
    exit 1
fi

echo "✅ Found virtual environment"

# Activate virtual environment
echo "🔧 Activating virtual environment..."
source venv/Scripts/activate

# Verify Python version
PYTHON_VERSION=$(python --version 2>&1)
echo "✅ Using $PYTHON_VERSION"

# Check if required packages are installed
echo "🔍 Checking dependencies..."
python -c "import livekit; import livekit.agents; import livekit_interrupt_handler" 2>/dev/null
if [ $? -ne 0 ]; then
    echo "❌ Error: Required packages not installed!"
    echo ""
    echo "Please install dependencies first:"
    echo "  pip install -r requirements.txt"
    echo ""
    exit 1
fi

echo "✅ All dependencies installed"
echo ""
echo "🎯 Starting LiveKit agent..."
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""
echo "📝 Instructions:"
echo "  1. Wait for 'Agent is ready!' message"
echo "  2. Open LiveKit Playground: https://cloud.livekit.io/"
echo "  3. Join the room shown in the logs"
echo "  4. Test interruptions with fillers (umm, hmm) vs real commands (stop, wait)"
echo ""
echo "Press Ctrl+C to stop the agent"
echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Run the agent in production mode (avoids Windows IPC issues)
python test_agent_playground_prod.py start

