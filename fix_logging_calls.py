import re

# Read the file
with open('test_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace write_to_log calls with st_logger calls
content = re.sub(r'write_to_log\(([^,]+), "INFO"\)', r'st_logger.info(\1)', content)
content = re.sub(r'write_to_log\(([^,]+), "ERROR"\)', r'st_logger.error(\1)', content)
content = re.sub(r'write_to_log\(([^,]+), "WARNING"\)', r'st_logger.warning(\1)', content)
content = re.sub(r'write_to_log\(([^,]+), "DEBUG"\)', r'st_logger.debug(\1)', content)

# Replace log_error calls with st_logger.error
content = re.sub(r'log_error\([^,]+, ([^,]+), [^)]+\)', r'st_logger.error(f"Error: {\1}")\n        st_logger.error(f"Traceback: {traceback.format_exc()}")', content)

# Write back
with open('test_app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Replaced all logging calls with Streamlit logger!")