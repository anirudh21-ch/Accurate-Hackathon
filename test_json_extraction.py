import json

# Simulate the LLM response that's causing issues
response_text = """{
  "action": "chart",
  "data_source": "Order_Request Table",
  "chart_type": "bar",
  "x_axis": "order_id",
  "y_axis": "order_packageId",
  "group_by": "order_id",
  "filters": {
    "Order_status": ["Completed"],
    "Order_packcageCode": ["package_code"]
  },
  "aggregation": "count",
  "time_comparison": true,
  "insights_requested": false
}


However, since the question asks to compare order volume week by week for the last 12 weeks, we need to consider the time dimension. Unfortunately, there is no explicit time column in the provided data schema."""

print("Original response length:", len(response_text))

# Test our JSON extraction logic
brace_count = 0
start_idx = response_text.find('{')

if start_idx == -1:
    raise ValueError("No JSON object found in response")

end_idx = start_idx
for i, char in enumerate(response_text[start_idx:], start_idx):
    if char == '{':
        brace_count += 1
    elif char == '}':
        brace_count -= 1
        if brace_count == 0:
            end_idx = i + 1
            break

# Extract just the JSON part
json_text = response_text[start_idx:end_idx]
print("Extracted JSON length:", len(json_text))
print("Extracted JSON:")
print(json_text)

# Test parsing
try:
    query_spec = json.loads(json_text)
    print("✅ JSON parsing successful!")
    print("Data source:", query_spec.get('data_source', 'unknown'))
except Exception as e:
    print("❌ JSON parsing failed:", str(e))