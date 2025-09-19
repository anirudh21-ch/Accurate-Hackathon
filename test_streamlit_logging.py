import streamlit as st
from streamlit import logger
import logging

# Test Streamlit logging
st_logger = logger.get_logger(__name__)
st_logger.setLevel('DEBUG')

# Add file handler
file_handler = logging.FileHandler('streamlit_test.log', mode='a', encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
st_logger.addHandler(file_handler)

# Test logging
st_logger.info("Testing Streamlit logger - this should appear in streamlit_test.log")
st_logger.error("This is a test error message")
st_logger.warning("This is a test warning message")

print("Logging test completed! Check streamlit_test.log file.")