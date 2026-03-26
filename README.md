# Hex File Memory Range Validator

A utility to extract specific memory ranges from hex files and compare them with reference files.

## Features

- ✓ Parses Intel HEX format files
- ✓ Extracts memory ranges based on configurable address boundaries
- ✓ Compares extracted data with reference files
- ✓ Generates detailed comparison reports
- ✓ Saves extracted hex files for inspection
- ✓ Easy configuration via `memory.txt`

## Files

- **hex_comparator.py** - Main Python script (handles hex parsing and comparison)
- **run_validation.bat** - Batch wrapper for easy execution
- **memory.txt** - Configuration file with address ranges and file paths

## How to Use

### Step 1: Update Configuration

Edit `memory.txt` and set:
1. **[REGIONS]** - Define your memory regions with address ranges:
   ```
   hsm            : 0xA0180000-0xA01E7FFF
   bootLoader1    : 0xA0100000-0xA010FFFF
   bootLoader2    : 0xA0110000-0xA012FFFF
   ```

2. **[FILES]** - Specify file paths:
   ```
   main_file      : path/to/main.hex
   hsm_file       : path/to/hsm_reference.hex
   bootLoader1_file : path/to/bootloader1_reference.hex
   bootLoader2_file : path/to/bootloader2_reference.hex
   ```

3. **[OUTPUT]** - Set output locations:
   ```
   report_file    : comparison_report.txt
   extract_dir    : extracted_hex_files
   ```

### Step 2: Run Validation

**Option A - Using Batch File (Simple):**
```
run_validation.bat
```

**Option B - Using Python Directly:**
```
python hex_comparator.py memory.txt
```

### Step 3: Review Results

After execution, check:
- **comparison_report.txt** - Detailed comparison results
- **extracted_hex_files/** folder - Extracted regions for manual inspection

## Output Format

The report shows for each region:
```
================================================================================
REGION: HSM
Address Range: 0xA0180000 - 0xA01E7FFF
Size: 102400 bytes
================================================================================
Extracted data saved to: extracted_hex_files\hsm_extracted.hex
Reference file: ASY-GW063856-S1-DEVBA00_Z0310502-JTAGImage.hex
RESULT: ✓ MATCH - Extracted data matches reference file!
```

Or if there are differences:
```
RESULT: ✗ MISMATCH - 5 differences found

Differences:
  Address 0xA0180000: Extracted=0xFF, Reference=0x00
  Address 0xA0180001: Extracted=0xAA, Reference=0xBB
  ... and 3 more differences
```

## Requirements

- Python 3.6 or later
- Windows (for batch file)

## Address Range Format

Addresses must be in hexadecimal format with `0x` prefix:
```
0xA0180000-0xA01E7FFF
```

## Troubleshooting

**Python not found error:**
- Install Python from https://www.python.org/
- Make sure to check "Add Python to PATH" during installation

**File not found error:**
- Use absolute paths in memory.txt or place files in the same directory as the scripts
- Check that file paths don't have typos

**Address range errors:**
- Ensure addresses are in hexadecimal format with `0x` prefix
- Start address must be less than or equal to end address

## Example Workflow

1. Place your hex files in the same directory
2. Edit `memory.txt` with your address ranges and file names
3. Double-click `run_validation.bat`
4. Open `comparison_report.txt` to view results
5. Check `extracted_hex_files/` folder for extracted regions
