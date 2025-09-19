import re

# Read the file
with open('test_app.py', 'r', encoding='utf-8') as f:
    content = f.read()

# Replace remaining logger calls with st_logger calls
# But keep the logger.get_logger(__name__) line
content = re.sub(r'(?<!st_)logger\.info\(', r'st_logger.info(', content)
content = re.sub(r'(?<!st_)logger\.error\(', r'st_logger.error(', content)
content = re.sub(r'(?<!st_)logger\.warning\(', r'st_logger.warning(', content)
content = re.sub(r'(?<!st_)logger\.debug\(', r'st_logger.debug(', content)

# Write back
with open('test_app.py', 'w', encoding='utf-8') as f:
    f.write(content)

print("Fixed all remaining logger calls!")