#!/bin/bash

echo "🚀 Starting Fake Profile Detector Demo..."
echo ""

# Colors
GREEN='\033[0;32m'
BLUE='\033[0;34m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Function to print colored output
print_step() {
    echo -e "${BLUE}▶ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✓ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠ $1${NC}"
}

print_error() {
    echo -e "${RED}✗ $1${NC}"
}

# Check if Python is installed
print_step "Checking dependencies..."
if ! command -v python &> /dev/null && ! command -v python3 &> /dev/null; then
    print_error "Python not found. Please install Python 3.9+"
    exit 1
fi

PYTHON_CMD=$(command -v python3 || command -v python)

# Check if Node.js is installed
if ! command -v node &> /dev/null; then
    print_error "Node.js not found. Please install Node.js"
    exit 1
fi

print_success "Dependencies check passed"
echo ""

# Step 1: Install Node.js dependencies
print_step "Installing Node.js dependencies..."
npm install
print_success "Node.js dependencies installed"
echo ""

# Step 2: Install Python dependencies
print_step "Installing Python dependencies..."
$PYTHON_CMD -m pip install -r backend/requirements.txt --quiet
print_success "Python dependencies installed"
echo ""

# Step 3: Start Hardhat node in background
print_step "Starting local blockchain (Hardhat)..."
npx hardhat node > /dev/null 2>&1 &
HARDHAT_PID=$!
sleep 5
print_success "Blockchain started (PID: $HARDHAT_PID)"
echo ""

# Step 4: Deploy smart contract
print_step "Deploying Audit smart contract..."
npx hardhat run scripts/deploy.js --network localhost
if [ $? -eq 0 ]; then
    print_success "Smart contract deployed"
else
    print_error "Contract deployment failed"
    kill $HARDHAT_PID
    exit 1
fi
echo ""

# Step 5: Train ML model
print_step "Training ML model..."
$PYTHON_CMD backend/train_model.py
if [ $? -eq 0 ]; then
    print_success "ML model trained and saved to backend/model.pkl"
else
    print_error "Model training failed"
    kill $HARDHAT_PID
    exit 1
fi
echo ""

# Step 6: Start Flask backend
print_step "Starting Flask backend on port 5000..."
$PYTHON_CMD backend/app.py &
FLASK_PID=$!
cd ..
sleep 3
print_success "Flask backend started (PID: $FLASK_PID)"
echo ""

# Step 7: Serve frontend
print_step "Starting frontend server on port 3001..."
npx serve frontend -p 3001 &
FRONTEND_PID=$!
sleep 2
print_success "Frontend server started (PID: $FRONTEND_PID)"
echo ""

# Display success message
echo "=================================================="
echo -e "${GREEN}✅ Demo is ready!${NC}"
echo "=================================================="
echo ""
echo "📱 Open your browser to:"
echo -e "${BLUE}http://localhost:3001${NC}"
echo ""
echo "🔧 Running services:"
echo "   - Blockchain: http://127.0.0.1:8545"
echo "   - Backend API: http://localhost:5000"
echo "   - Frontend: http://localhost:3001"
echo ""
echo "📝 Demo Script:"
echo "   1. Fill out the profile form with sample data"
echo "   2. Click 'Issue & Record on Blockchain'"
echo "   3. View AI prediction, confidence score, and top features"
echo "   4. Copy the Profile ID from the response"
echo "   5. Click 'Verify on Blockchain' to verify"
echo "   6. Try 'Tamper Demo' to see hash mismatch detection"
echo ""
echo "⏹  To stop all services, press Ctrl+C or run:"
echo "   kill $HARDHAT_PID $FLASK_PID $FRONTEND_PID"
echo ""
echo "=================================================="
echo ""

# Keep script running to maintain background processes
wait
