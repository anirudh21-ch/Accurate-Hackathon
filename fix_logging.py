#!/usr/bin/env python3
"""Script to replace logger calls with write_to_log calls"""

import re

def fix_logging():
    # Read the file
    with open('test_app.py', 'r', encoding='utf-8') as f:
        content = f.read()
    
    print("Original file size:", len(content))
    
    # Replace all logger calls
    replacements = [
        (r'logger\.info\(([^)]+)\)', r'write_to_log(\1, "INFO")'),
        (r'logger\.error\(([^)]+)\)', r'write_to_log(\1, "ERROR")'),
        (r'logger\.warning\(([^)]+)\)', r'write_to_log(\1, "WARNING")'),
    ]
    
    count = 0
    for pattern, replacement in replacements:
        matches = re.findall(pattern, content)
        content = re.sub(pattern, replacement, content)
        count += len(matches)
        print(f"Replaced {len(matches)} instances of {pattern}")
    
    # Write back to file
    with open('test_app.py', 'w', encoding='utf-8') as f:
        f.write(content)
    
    print(f"Total replacements: {count}")
    print("File updated successfully!")

if __name__ == "__main__":
    fix_logging()