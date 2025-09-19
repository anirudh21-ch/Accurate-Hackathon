import streamlit as st
from streamlit import logger
import logging

# Test the exact logging setup from test_app.py
st_logger = logger.get_logger(__name__)
st_logger.setLevel('DEBUG')

# Log to file as well
file_handler = logging.FileHandler('streamlit_app.log', mode='a', encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
st_logger.addHandler(file_handler)

# Initialize logging
st_logger.info("=== APPLICATION STARTUP ===")
st_logger.info("Streamlit logging system initialized")

# Test different log levels
st_logger.info("This is an info message")
st_logger.error("This is an error message")
st_logger.warning("This is a warning message")

print("Logging initialization test completed! Check streamlit_app.log")