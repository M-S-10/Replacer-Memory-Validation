#!/usr/bin/env python3
"""
Hex File Memory Range Validator
Extracts specific memory ranges from hex files and compares them with reference files.
"""

import re
import sys
from pathlib import Path
from typing import Dict, List, Tuple


class IntelHexParser:
    """Parse and manipulate Intel HEX format files."""
    
    def __init__(self):
        self.memory = {}  # Address -> Data mapping
        self.extended_linear_address = 0
    
    def read_hex_file(self, filepath: str) -> bool:
        """Read Intel HEX file and populate memory dictionary."""
        try:
            with open(filepath, 'r', encoding='utf-8') as f:
                for line_num, line in enumerate(f, 1):
                    line = line.strip()
                    if not line or not line.startswith(':'):
                        continue
                    
                    if not self._parse_hex_line(line):
                        print(f"Warning: Invalid hex line {line_num}: {line}")
                        return False
            return True
        except FileNotFoundError:
            print(f"Error: File not found: {filepath}")
            return False
    
    def _parse_hex_line(self, line: str) -> bool:
        """Parse a single Intel HEX line."""
        try:
            byte_count = int(line[1:3], 16)
            address = int(line[3:7], 16)
            record_type = int(line[7:9], 16)
            data = line[9:9+byte_count*2]
            checksum = int(line[9+byte_count*2:11+byte_count*2], 16)
            
            # Record type 0x00: Data
            if record_type == 0x00:
                full_address = self.extended_linear_address + address
                for i in range(0, len(data), 2):
                    byte_val = int(data[i:i+2], 16)
                    self.memory[full_address + i//2] = byte_val
            
            # Record type 0x04: Extended Linear Address
            elif record_type == 0x04:
                self.extended_linear_address = int(data, 16) << 16
            
            # Record type 0x01: End of File
            elif record_type == 0x01:
                pass
            
            return True
        except (ValueError, IndexError):
            return False
    
    def extract_range(self, start_addr: int, end_addr: int) -> Dict[int, int]:
        """Extract memory range from start_addr to end_addr (inclusive)."""
        extracted = {}
        for addr in range(start_addr, end_addr + 1):
            if addr in self.memory:
                extracted[addr] = self.memory[addr]
        return extracted
    
    def get_memory_range(self, start_addr: int, end_addr: int) -> bytes:
        """Get bytes for a memory range, filling gaps with 0xFF."""
        data = bytearray()
        for addr in range(start_addr, end_addr + 1):
            data.append(self.memory.get(addr, 0xFF))
        return bytes(data)


class ConfigParser:
    """Parse memory.txt configuration file."""
    
    def __init__(self, config_file: str):
        self.regions = {}
        self.files = {}
        self.output = {}
        self.address_map = {}  # Maps region to remap start address
        self._parse(config_file)
    
    def _parse(self, config_file: str):
        """Parse configuration file."""
        try:
            with open(config_file, 'r') as f:
                current_section = None
                for line in f:
                    line = line.strip()
                    
                    # Skip comments and empty lines
                    if not line or line.startswith('#'):
                        continue
                    
                    # Section headers
                    if line.startswith('[') and line.endswith(']'):
                        current_section = line[1:-1]
                        continue
                    
                    # Parse key-value pairs
                    if ':' in line:
                        key, value = line.split(':', 1)
                        key = key.strip()
                        value = value.strip()
                        
                        if current_section == 'REGIONS':
                            # Check if value has address mapping (pipe separator)
                            if '|' in value:
                                extract_addr, remap_addr = value.split('|')
                                self.regions[key] = extract_addr.strip()
                                # Parse remap address (could be single address or range)
                                remap_str = remap_addr.strip()
                                if '-' in remap_str:
                                    # It's a range, take the start address
                                    self.address_map[key] = int(remap_str.split('-')[0].strip(), 16)
                                else:
                                    # It's a single address
                                    self.address_map[key] = int(remap_str, 16)
                            else:
                                self.regions[key] = value
                                self.address_map[key] = None  # No remapping
                        elif current_section == 'FILES':
                            self.files[key] = value
                        elif current_section == 'OUTPUT':
                            self.output[key] = value
        except FileNotFoundError:
            print(f"Error: Config file not found: {config_file}")
            sys.exit(1)
    
    def parse_address_range(self, range_str: str) -> Tuple[int, int]:
        """Parse address range string like '0xA0180000-0xA01E7FFF'."""
        try:
            start, end = range_str.split('-')
            start = int(start.strip(), 16)
            end = int(end.strip(), 16)
            return start, end
        except (ValueError, AttributeError):
            print(f"Error: Invalid address range format: {range_str}")
            sys.exit(1)


class HexComparator:
    """Compare extracted hex ranges with reference files."""
    
    def __init__(self, config_file: str):
        self.config = ConfigParser(config_file)
        self.report = []
    
    def run(self):
        """Execute the comparison process."""
        print("Starting Hex File Memory Range Validation...")
        self.report.append("=" * 80)
        self.report.append("HEX FILE MEMORY RANGE VALIDATION REPORT")
        self.report.append("=" * 80)
        self.report.append("")
        
        # Load main file
        main_file = self.config.files.get('main_file')
        if not main_file:
            print("Error: main_file not specified in config")
            return False
        
        if not Path(main_file).exists():
            print(f"Error: Main file not found: {main_file}")
            return False
        
        main_parser = IntelHexParser()
        print(f"Loading main file: {main_file}")
        if not main_parser.read_hex_file(main_file):
            return False
        
        # Create output directory
        extract_dir = Path(self.config.output.get('extract_dir', 'extracted_hex_files'))
        extract_dir.mkdir(exist_ok=True)
        
        # Process each region
        for region_name, address_range in self.config.regions.items():
            start_addr, end_addr = self.config.parse_address_range(address_range)
            
            # Get the remap address (where to save the extracted data)
            remap_start_addr = self.config.address_map.get(region_name)
            size = end_addr - start_addr + 1
            
            print(f"\nProcessing region: {region_name}")
            print(f"  Extract from REPLACER: 0x{start_addr:08X} - 0x{end_addr:08X}")
            if remap_start_addr is not None:
                print(f"  Remap to address: 0x{remap_start_addr:08X}")
            print(f"  Size: {size} bytes")
            
            self.report.append(f"\n{'='*80}")
            self.report.append(f"REGION: {region_name.upper()}")
            self.report.append(f"Extract from REPLACER: 0x{start_addr:08X} - 0x{end_addr:08X}")
            if remap_start_addr is not None:
                self.report.append(f"Remap to address: 0x{remap_start_addr:08X}")
            self.report.append(f"Size: {size} bytes")
            self.report.append(f"{'='*80}")
            
            # Extract range from main file (starting at config address, for 'size' bytes)
            extracted_data = main_parser.get_memory_range(start_addr, start_addr + size - 1)
            
            # Save extracted data (with remapping if specified)
            extract_file = extract_dir / f"{region_name}_extracted.hex"
            save_addr = remap_start_addr if remap_start_addr is not None else start_addr
            self._save_as_hex(extracted_data, save_addr, extract_file)
            self.report.append(f"Extracted data saved to: {extract_file}")
            
            # Compare with reference file
            ref_file_key = f"{region_name}_file"
            ref_file = self.config.files.get(ref_file_key)
            
            if not ref_file:
                self.report.append(f"Warning: No reference file specified for {region_name}")
                self.report.append("RESULT: SKIPPED (no reference file)")
                continue
            
            if not Path(ref_file).exists():
                self.report.append(f"Error: Reference file not found: {ref_file}")
                self.report.append("RESULT: FAILED (reference file not found)")
                continue
            
            # Load reference file
            ref_parser = IntelHexParser()
            if not ref_parser.read_hex_file(ref_file):
                self.report.append(f"Error: Could not parse reference file: {ref_file}")
                self.report.append("RESULT: FAILED (parse error)")
                continue
            
            # Get the reference file's address range
            if ref_parser.memory:
                ref_addrs = sorted(ref_parser.memory.keys())
                ref_start = ref_addrs[0]
                ref_end = ref_addrs[-1]
            else:
                self.report.append(f"Error: Reference file has no data")
                self.report.append("RESULT: FAILED (no data in reference file)")
                continue
            
            # Get data from reference file at its actual address range
            ref_data = ref_parser.get_memory_range(ref_start, ref_end)
            
            # Debug: Count actual data
            actual_bytes_main = sum(1 for addr in range(start_addr, start_addr + size) if addr in main_parser.memory)
            actual_bytes_ref = len(ref_data) - ref_data.count(b'\xFF')
            
            # Compare
            if extracted_data == ref_data:
                self.report.append(f"Reference file: {ref_file}")
                self.report.append(f"Main file actual data bytes: {actual_bytes_main}/{size}")
                self.report.append(f"Ref file actual data bytes: {actual_bytes_ref}/{size}")
                self.report.append("RESULT: [PASS] - Extracted data matches reference file!")
                print(f"  [PASS] MATCH with {ref_file}")
            else:
                # Find differences
                differences = self._find_differences(extracted_data, ref_data, save_addr)
                self.report.append(f"Reference file: {ref_file}")
                self.report.append(f"Main file actual data bytes: {actual_bytes_main}/{size}")
                self.report.append(f"Ref file actual data bytes: {actual_bytes_ref}/{size}")
                self.report.append(f"RESULT: [FAIL] - {len(differences)} differences found")
                print(f"  [FAIL] MISMATCH with {ref_file} ({len(differences)} bytes differ)")
                
                if len(differences) <= 10:  # Show details if not too many
                    self.report.append("\nDifferences:")
                    for addr, extracted_val, ref_val in differences[:10]:
                        self.report.append(f"  Address 0x{addr:08X}: Extracted=0x{extracted_val:02X}, Reference=0x{ref_val:02X}")
                    if len(differences) > 10:
                        self.report.append(f"  ... and {len(differences) - 10} more differences")
                else:
                    self.report.append(f"\nShowing first 10 of {len(differences)} differences:")
                    for addr, extracted_val, ref_val in differences[:10]:
                        self.report.append(f"  Address 0x{addr:08X}: Extracted=0x{extracted_val:02X}, Reference=0x{ref_val:02X}")
            
            self.report.append("")
        
        # Save report
        report_file = self.config.output.get('report_file', 'comparison_report.txt')
        self._save_report(report_file)
        
        print(f"\n{'='*80}")
        print(f"Report saved to: {report_file}")
        return True
    
    def _find_differences(self, data1: bytes, data2: bytes, start_addr: int) -> List[Tuple[int, int, int]]:
        """Find differences between two byte arrays."""
        differences = []
        for i, (b1, b2) in enumerate(zip(data1, data2)):
            if b1 != b2:
                differences.append((start_addr + i, b1, b2))
        return differences
    
    def _save_as_hex(self, data: bytes, start_addr: int, filepath: Path):
        """Save data as Intel HEX format."""
        lines = []
        
        # Extended Linear Address record
        extended_addr = (start_addr >> 16) & 0xFFFF
        lines.append(f":02000004{extended_addr:04X}{(0x100 - (2+0+4+extended_addr//256+extended_addr%256)) & 0xFF:02X}")
        
        # Data records (16 bytes per line)
        addr = start_addr & 0xFFFF
        for i in range(0, len(data), 16):
            chunk = data[i:i+16]
            byte_count = len(chunk)
            
            # Check if we need a new extended address
            new_extended_addr = (start_addr + i) >> 16
            if new_extended_addr != extended_addr:
                extended_addr = new_extended_addr & 0xFFFF
                lines.append(f":02000004{extended_addr:04X}{(0x100 - (2+0+4+extended_addr//256+extended_addr%256)) & 0xFF:02X}")
                addr = 0
            
            addr_val = (start_addr + i) & 0xFFFF
            hex_data = ''.join(f"{b:02X}" for b in chunk)
            
            # Calculate checksum
            checksum_data = [byte_count, (addr_val >> 8) & 0xFF, addr_val & 0xFF, 0x00] + list(chunk)
            checksum = (0x100 - (sum(checksum_data) & 0xFF)) & 0xFF
            
            lines.append(f":{byte_count:02X}{addr_val:04X}00{hex_data}{checksum:02X}")
        
        # End of File record
        lines.append(":00000001FF")
        
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(lines))
    
    def _save_report(self, filepath: str):
        """Save report to file."""
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write('\n'.join(self.report))


if __name__ == '__main__':
    if len(sys.argv) > 1:
        config_file = sys.argv[1]
    else:
        config_file = 'memory.txt'
    
    comparator = HexComparator(config_file)
    success = comparator.run()
    
    sys.exit(0 if success else 1)
