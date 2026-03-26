@echo off
REM ============================================================================
REM Hex File Memory Range Validator - Batch Wrapper
REM ============================================================================
REM This batch file automates the hex file comparison process
REM Usage: run_validation.bat [config_file]
REM ============================================================================

setlocal enabledelayedexpansion

REM Get config file (default: memory.txt)
set CONFIG_FILE=%1
if "%CONFIG_FILE%"=="" set CONFIG_FILE=memory.txt

REM Check if config file exists
if not exist "%CONFIG_FILE%" (
    echo Error: Configuration file not found: %CONFIG_FILE%
    echo Please create a memory.txt file with your address ranges.
    pause
    exit /b 1
)

REM Check if Python is installed
python --version >nul 2>&1
if errorlevel 1 (
    echo Error: Python is not installed or not in PATH
    echo Please install Python 3.6+ from https://www.python.org/
    pause
    exit /b 1
)

REM Run the comparison
echo.
echo ============================================================================
echo Starting Hex File Memory Range Validation
echo ============================================================================
echo Config file: %CONFIG_FILE%
echo.

python hex_comparator.py "%CONFIG_FILE%"

if errorlevel 1 (
    echo.
    echo Error: Validation failed!
    pause
    exit /b 1
) else (
    echo.
    echo ============================================================================
    echo Validation completed successfully!
    echo ============================================================================
    echo.
    echo Results:
    echo   - Extracted hex files: extracted_hex_files\ folder
    echo   - Comparison report: comparison_report.txt
    echo.
    pause
    exit /b 0
)
