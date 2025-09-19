# Groq Models Reference

## Currently Supported Models (as of Sept 2025)

### Recommended for SQL Generation:
- `llama-3.1-70b-versatile` - **Currently Used** - Best for complex reasoning and SQL
- `llama-3.1-8b-instant` - Faster, good for simple queries
- `mixtral-8x7b-32768` - Good alternative with large context

### Other Available Models:
- `llama-3.2-11b-text-preview`
- `llama-3.2-3b-preview` 
- `llama-3.2-1b-preview`
- `gemma2-9b-it`

## Deprecated Models:
- ❌ `llama3-70b-8192` - Decommissioned
- ❌ `llama3-8b-8192` - Decommissioned

## Model Performance for Background Screening Queries:
1. **Best**: `llama-3.1-70b-versatile` - Most accurate SQL generation
2. **Fast**: `llama-3.1-8b-instant` - Quick responses, good for simple queries
3. **Alternative**: `mixtral-8x7b-32768` - Good balance of speed and accuracy

## Usage in app.py:
```python
response = client.chat.completions.create(
    model="llama-3.1-70b-versatile",  # Change this line to switch models
    messages=[{"role": "user", "content": prompt}],
    temperature=0.1,
    max_tokens=500
)
```

## Rate Limits:
- Free tier: 30 requests/minute
- Plus tier: Higher limits available

For latest model availability, check: https://console.groq.com/docs/models