@echo off
echo ================================================
echo   Fake Profile Detector - Demo Setup
echo ================================================
echo.

echo [1/7] Checking dependencies...
python --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Python not found. Please install Python 3.9+
    exit /b 1
)
node --version >nul 2>&1
if errorlevel 1 (
    echo ERROR: Node.js not found. Please install Node.js
    exit /b 1
)
echo SUCCESS: Dependencies check passed
echo.

echo [2/7] Installing Node.js dependencies...
call npm install
if errorlevel 1 (
    echo ERROR: npm install failed
    exit /b 1
)
echo SUCCESS: Node.js dependencies installed
echo.

echo [3/7] Installing Python dependencies...
pip install -r backend\requirements.txt --quiet
echo SUCCESS: Python dependencies installed
echo.

echo [4/7] Starting local blockchain (Hardhat)...
start "Hardhat Node" cmd /k "npx hardhat node"
timeout /t 5 /nobreak >nul
echo SUCCESS: Blockchain started
echo.

echo [5/7] Deploying smart contract...
call npx hardhat run scripts\deploy.js --network localhost
if errorlevel 1 (
    echo ERROR: Contract deployment failed
    exit /b 1
)
echo SUCCESS: Smart contract deployed
echo.

echo [6/7] Training ML model...
python backend\train_model.py
if errorlevel 1 (
    echo ERROR: Model training failed
    taskkill /FI "WINDOWTITLE eq Hardhat Node*"
    exit /b 1
)
echo SUCCESS: ML model trained
echo.

echo [7/7] Starting Flask backend...
cd backend
start "Flask Backend" cmd /k "python app.py"
cd ..
timeout /t 3 /nobreak >nul
echo SUCCESS: Flask backend started
echo.

echo =====================================================
echo   Demo is ready!
echo =====================================================
echo.
echo Open your browser to: http://localhost:3001
echo.
echo Services running:
echo   - Blockchain: http://127.0.0.1:8545
echo   - Backend API: http://localhost:5000
echo   - Frontend: http://localhost:3001
echo.
echo Demo Steps:
echo   1. Fill out the profile form
echo   2. Click 'Issue ^& Record on Blockchain'
echo   3. View AI prediction and features
echo   4. Use the Profile ID to verify
echo   5. Try 'Tamper Demo' button
echo.
echo Close all terminal windows to stop services
echo =====================================================
echo.
pause
