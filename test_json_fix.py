import os
import sys
sys.path.append('.')

# Import the function we fixed
from test_app import generate_sql_from_natural_language, load_excel_data, compute_derived_features

# Test the JSON parsing fix
print("Testing JSON parsing fix...")

# Load test data
print("Loading test data...")
excel_data = load_excel_data()
if excel_data:
    processed_data = compute_derived_features(excel_data)
    
    # Test the query generation with the same query that failed
    test_question = "Compare order volume week by week for the last 12 weeks"
    print(f"Testing query: {test_question}")
    
    result = generate_sql_from_natural_language(test_question, processed_data)
    
    if "error" in result:
        print(f"❌ Still getting error: {result['error']}")
    else:
        print("✅ JSON parsing successful!")
        print(f"Data source: {result.get('data_source', 'unknown')}")
        print(f"Chart type: {result.get('chart_type', 'unknown')}")
else:
    print("❌ Failed to load test data")