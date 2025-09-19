import os
import pandas as pd
import streamlit as st
from streamlit import logger
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from groq import Groq
import datetime
import re
from typing import Dict, List, Any, Optional
import numpy as np
from pathlib import Path
import traceback

# ================================
# STREAMLIT LOGGING SETUP
# ================================
# Use Streamlit's built-in logger which automatically writes to logs
st_logger = logger.get_logger(__name__)

# Enable debug logging
st_logger.setLevel('DEBUG')

# Log to file as well
import logging
file_handler = logging.FileHandler('streamlit_app.log', mode='a', encoding='utf-8')
file_handler.setFormatter(logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s'))
st_logger.addHandler(file_handler)

# Initialize logging
st_logger.info("=== APPLICATION STARTUP ===")
st_logger.info("Streamlit logging system initialized")

# ================================
# CONFIG
# ================================
st.set_page_config(
    page_title="🔍 Accurate Background Screening Analytics Assistant", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS for better styling
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: linear-gradient(90deg, #f0f2f6 0%, #ffffff 100%);
        padding: 1rem;
        border-radius: 10px;
        border-left: 4px solid #1f77b4;
        margin: 0.5rem 0;
    }
    .knowledge-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 3px solid #28a745;
        margin: 1rem 0;
    }
    .warning-card {
        background: #fff3cd;
        padding: 1rem;
        border-radius: 8px;
        border-left: 3px solid #ffc107;
        margin: 1rem 0;
    }
    .chat-container {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    .insight-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        padding: 1rem;
        border-radius: 10px;
        margin: 1rem 0;
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🔍 Accurate Background Screening Analytics Assistant</h1>', unsafe_allow_html=True)

# Initialize session state for context retention
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'last_query_context' not in st.session_state:
    st.session_state.last_query_context = {}
if 'processed_data' not in st.session_state:
    st.session_state.processed_data = None

# Groq client
client = Groq(api_key=st.secrets["groq_api_key"])

# ================================
# INDUSTRY KNOWLEDGE BASE
# ================================
INDUSTRY_KNOWLEDGE = {
    "TAT": {
        "definition": "Turnaround Time - Time taken from order creation to completion",
        "context": "Key performance metric for background screening efficiency. Measured in days or hours."
    },
    "EMP": {
        "definition": "Employment Verification - Confirms previous work history and experience",
        "context": "Verifies job titles, dates of employment, and sometimes salary information"
    },
    "CRIM": {
        "definition": "Criminal Background Check - Searches for criminal history records",
        "context": "Most common background screening component, checks for convictions, arrests, and court records"
    },
    "EDU": {
        "definition": "Education Verification - Confirms academic credentials and degrees",
        "context": "Verifies degrees, certifications, and educational achievements"
    },
    "MVR": {
        "definition": "Motor Vehicle Records - Driving history and license verification",
        "context": "Required for positions involving driving, delivery, or company vehicle use"
    },
    "SLA": {
        "definition": "Service Level Agreement - Contractual commitment to deliver services within specified timeframes",
        "context": "Defines expected turnaround times and performance standards for background checks"
    },
    "Adjudication": {
        "definition": "Decision-making process to determine hiring eligibility based on background check results",
        "context": "Results in Pass, Fail, or Manual Review outcomes based on company policies"
    },
    "Dispute Rate": {
        "definition": "Percentage of background checks that are disputed by candidates",
        "context": "Lower rates indicate higher accuracy and quality of screening processes"
    },
    "Pass Rate": {
        "definition": "Percentage of candidates who successfully pass background screening",
        "context": "Varies by industry and position requirements. Higher rates may indicate effective pre-screening"
    }
}

# ================================
# DATA LOADING AND PROCESSING
# ================================
@st.cache_data
def load_excel_data():
    """Load and process data from Excel file"""
    try:
        st_logger.info("Starting Excel data loading process")
        excel_file = "DataSet_Hackathon.xlsx"
        
        if not os.path.exists(excel_file):
            error_msg = f"Excel file '{excel_file}' not found. Please ensure the file is in the project directory."
            st_logger.error(error_msg)
            st.error(f"❌ {error_msg}")
            return None
        
        st_logger.info(f"Loading Excel file: {excel_file}")
        # Load all sheets
        excel_data = pd.read_excel(excel_file, sheet_name=None)
        
        st_logger.info(f"Successfully loaded {len(excel_data)} sheets: {list(excel_data.keys())}")
        
        # Display available sheets for debugging
        st.sidebar.write("📊 Available data sheets:")
        for sheet_name in excel_data.keys():
            st.sidebar.write(f"- {sheet_name}")
            st_logger.info(f"Sheet '{sheet_name}': {excel_data[sheet_name].shape[0]} rows, {excel_data[sheet_name].shape[1]} columns")
        
        return excel_data
        
    except FileNotFoundError as e:
        error_msg = f"Excel file not found: {str(e)}"
        st_logger.error(f"Error: {e}")
        st_logger.error(f"Traceback: {traceback.format_exc()}")
        st.error(f"❌ {error_msg}")
        return None
    except pd.errors.EmptyDataError as e:
        error_msg = f"Excel file is empty or corrupted: {str(e)}"
        st_logger.error(f"Error: {e}")
        st_logger.error(f"Traceback: {traceback.format_exc()}")
        st.error(f"❌ {error_msg}")
        return None
    except Exception as e:
        error_msg = f"Unexpected error loading Excel file: {str(e)}"
        st_logger.error(f"Error: {e}")
        st_logger.error(f"Traceback: {traceback.format_exc()}")
        st.error(f"❌ {error_msg}")
        return None

def compute_derived_features(data_sheets: Dict[str, pd.DataFrame]) -> Dict[str, pd.DataFrame]:
    """Compute derived features from the dataset"""
    
    if not data_sheets:
        st_logger.warning("No data sheets provided to compute_derived_features")
        return None
    
    processed_data = {}
    
    try:
        st_logger.info(f"Starting derived feature computation for {len(data_sheets)} sheets")
        
        # Process each sheet
        for sheet_name, df in data_sheets.items():
            st_logger.info(f"Processing sheet: {sheet_name} with shape {df.shape}")
            processed_data[sheet_name] = df.copy()
        
        # Add derived features to relevant tables
        if 'Order_Request' in processed_data:
            st_logger.info("Computing derived features for Order_Request sheet")
            order_df = processed_data['Order_Request'].copy()
            
            # Convert date columns
            date_columns = [col for col in order_df.columns if 'date' in col.lower()]
            st_logger.info(f"Found date columns: {date_columns}")
            
            for col in date_columns:
                if col in order_df.columns:
                    try:
                        original_count = order_df[col].notna().sum()
                        order_df[col] = pd.to_datetime(order_df[col], errors='coerce')
                        converted_count = order_df[col].notna().sum()
                        st_logger.info(f"Converted {col}: {original_count} -> {converted_count} valid dates")
                    except Exception as e:
                        st_logger.error(f"Error converting {col} to datetime: {str(e)}")
            
            # Compute TAT if we have the required columns
            if 'order_date' in order_df.columns and 'Order_Status' in order_df.columns:
                st_logger.info("Adding time-based features to Order_Request")
                try:
                    # Add time-based features
                    order_df['year'] = order_df['order_date'].dt.year
                    order_df['quarter'] = order_df['order_date'].dt.quarter
                    order_df['month'] = order_df['order_date'].dt.month
                    order_df['week'] = order_df['order_date'].dt.isocalendar().week
                    order_df['day_of_week'] = order_df['order_date'].dt.day_name()
                    st_logger.info("Successfully added time-based features")
                except Exception as e:
                    st_logger.error(f"Error adding time-based features: {str(e)}")
            
            processed_data['Order_Request'] = order_df
        
        # Process Search table if available
        if 'Search Table' in processed_data:
            st_logger.info("Processing Search Table sheet")
            search_df = processed_data['Search Table'].copy()
            
            # Convert date columns
            date_columns = [col for col in search_df.columns if 'date' in col.lower()]
            st_logger.info(f"Found date columns in Search Table: {date_columns}")
            
            for col in date_columns:
                if col in search_df.columns:
                    try:
                        original_count = search_df[col].notna().sum()
                        search_df[col] = pd.to_datetime(search_df[col], errors='coerce')
                        converted_count = search_df[col].notna().sum()
                        st_logger.info(f"Converted {col} in Search Table: {original_count} -> {converted_count} valid dates")
                    except Exception as e:
                        st_logger.error(f"Error converting {col} in Search Table: {str(e)}")
            
            # Add status flags
            if 'search_status' in search_df.columns:
                try:
                    search_df['is_discrepancy'] = search_df['search_status'].str.contains(
                        'Discrepancy|Record Found|Issue', case=False, na=False
                    )
                    discrepancy_count = search_df['is_discrepancy'].sum()
                    st_logger.info(f"Added discrepancy flags: {discrepancy_count} discrepancies found")
                except Exception as e:
                    st_logger.error(f"Error adding discrepancy flags: {str(e)}")
            
            processed_data['Search Table'] = search_df
        
        st_logger.info("Successfully completed derived feature computation")
        return processed_data
        
    except Exception as e:
        error_msg = f"Error processing data: {str(e)}"
        st_logger.error(error_msg)
        st_logger.error(f"Full traceback: {traceback.format_exc()}")
        st.error(f"❌ {error_msg}")
        return None

# ================================
# INTELLIGENT QUERY PROCESSING
# ================================
def generate_sql_from_natural_language(question: str, available_data: Dict[str, pd.DataFrame]) -> Dict[str, Any]:
    """Convert natural language question to structured query specification"""
    
    if not available_data:
        st_logger.error("No data available for query generation")
        return {"error": "No data available"}
    
    st_logger.info(f"Generating query for question: {question[:100]}...")
    
    # Get schema information
    schema_info = get_data_schema(available_data)
    st_logger.info(f"Schema info length: {len(schema_info)} characters")
    
    prompt = f"""
    You are an expert data analyst for background screening analytics. 
    Convert the following natural language question into a structured JSON query specification.
    
    Available data schema:
    {schema_info}
    
    IMPORTANT: Return ONLY a valid JSON object with these fields:
    {{
        "action": "chart" or "table" or "metric",
        "data_source": "name of the main data sheet to use",
        "chart_type": "bar", "line", "pie", "heatmap", "scatter", or "table",
        "x_axis": "column name for x-axis",
        "y_axis": "column name for y-axis", 
        "group_by": "column to group data by (optional)",
        "filters": {{"column_name": ["value1", "value2"]}},
        "aggregation": "sum", "avg", "count", "min", "max",
        "time_comparison": true/false,
        "insights_requested": true/false
    }}
    
    Question: {question}
    
    JSON Response:
    """
    
    try:
        st_logger.info("Sending request to Groq LLM for query generation")
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=500
        )
        
        response_text = response.choices[0].message.content.strip()
        st_logger.info(f"Received LLM response: {response_text[:200]}...")
        
        # Clean up response - remove markdown
        response_text = response_text.replace("```json", "").replace("```", "").strip()
        st_logger.info(f"Cleaned response: {response_text[:200]}...")
        
        # Extract only the first JSON object
        import json
        import re
        
        # Find the first complete JSON object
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
        st_logger.info(f"Extracted JSON: {json_text[:200]}...")
        
        # Parse JSON
        query_spec = json.loads(json_text)
        st_logger.info(f"Successfully parsed JSON query spec: {query_spec.get('data_source', 'unknown')}")
        
        return query_spec
        
    except json.JSONDecodeError as e:
        error_msg = f"Error parsing LLM response as JSON: {str(e)}"
        st_logger.error(error_msg)
        st_logger.error(f"Raw response: {response_text if 'response_text' in locals() else 'No response'}")
        st.error(f"❌ {error_msg}")
        return {"error": error_msg}
    except Exception as e:
        error_msg = f"Error generating query: {str(e)}"
        st_logger.error(error_msg)
        st_logger.error(f"Full traceback: {traceback.format_exc()}")
        st.error(f"❌ {error_msg}")
        return {"error": error_msg}

def get_data_schema(data_sheets: Dict[str, pd.DataFrame]) -> str:
    """Get schema information for all data sheets"""
    st_logger.info(f"Generating schema info for {len(data_sheets)} data sheets")
    schema_info = "Available Data Sources:\n\n"
    
    for sheet_name, df in data_sheets.items():
        schema_info += f"{sheet_name}:\n"
        schema_info += f"  Columns: {', '.join(df.columns.tolist())}\n"
        schema_info += f"  Shape: {df.shape[0]} rows, {df.shape[1]} columns\n\n"
    
    return schema_info

# ================================
# DATA ANALYSIS AND VISUALIZATION
# ================================
def execute_query_spec(query_spec: Dict[str, Any], data_sheets: Dict[str, pd.DataFrame]) -> tuple:
    """Execute the query specification and return results"""
    
    if "error" in query_spec:
        st_logger.error(f"Query spec contains error: {query_spec['error']}")
        return None, f"Query error: {query_spec['error']}"
    
    try:
        st_logger.info(f"Executing query spec: {query_spec}")
        
        # Get the data source
        data_source = query_spec.get("data_source", "")
        st_logger.info(f"Requested data source: {data_source}")
        
        if data_source not in data_sheets:
            st_logger.warning(f"Data source '{data_source}' not found directly, searching for matches")
            # Try to find a matching sheet
            possible_matches = [sheet for sheet in data_sheets.keys() if data_source.lower() in sheet.lower()]
            if possible_matches:
                data_source = possible_matches[0]
                st_logger.info(f"Found matching data source: {data_source}")
            else:
                error_msg = f"Data source '{data_source}' not found"
                st_logger.error(error_msg)
                return None, error_msg
        
        df = data_sheets[data_source].copy()
        st_logger.info(f"Working with dataframe shape: {df.shape}")
        
        # Apply filters
        filters = query_spec.get("filters", {})
        st_logger.info(f"Applying filters: {filters}")
        
        for column, values in filters.items():
            if column in df.columns:
                original_count = len(df)
                df = df[df[column].isin(values)]
                filtered_count = len(df)
                st_logger.info(f"Filter {column} in {values}: {original_count} -> {filtered_count} rows")
            else:
                st_logger.warning(f"Filter column '{column}' not found in data")
        
        # Perform aggregation if specified
        group_by = query_spec.get("group_by")
        aggregation = query_spec.get("aggregation", "count")
        x_axis = query_spec.get("x_axis")
        y_axis = query_spec.get("y_axis")
        
        st_logger.info(f"Aggregation parameters - group_by: {group_by}, aggregation: {aggregation}, x_axis: {x_axis}, y_axis: {y_axis}")
        
        if group_by and group_by in df.columns:
            st_logger.info(f"Performing aggregation by {group_by}")
            if aggregation == "count":
                result_df = df.groupby(group_by).size().reset_index(name='count')
                if not y_axis:
                    y_axis = 'count'
                st_logger.info(f"Count aggregation complete, result shape: {result_df.shape}")
            elif aggregation in ["sum", "avg", "min", "max"] and y_axis and y_axis in df.columns:
                agg_func = {"sum": "sum", "avg": "mean", "min": "min", "max": "max"}[aggregation]
                result_df = df.groupby(group_by)[y_axis].agg(agg_func).reset_index()
                st_logger.info(f"{aggregation} aggregation complete, result shape: {result_df.shape}")
            else:
                st_logger.warning(f"Aggregation not possible with current parameters, using full dataset")
                result_df = df
        else:
            st_logger.info("No aggregation specified, using full dataset")
            result_df = df
        
        # Limit results for performance
        if len(result_df) > 1000:
            st_logger.warning(f"Large result set ({len(result_df)} rows), limiting to 1000 for performance")
            result_df = result_df.head(1000)
            st.warning("⚠️ Results limited to 1000 rows for performance")
        
        st_logger.info(f"Query execution successful, returning {len(result_df)} rows")
        return result_df, None
        
    except Exception as e:
        error_msg = f"Execution error: {str(e)}"
        st_logger.error(error_msg)
        st_logger.error(f"Full traceback: {traceback.format_exc()}")
        return None, error_msg

def create_visualization_from_spec(df: pd.DataFrame, query_spec: Dict[str, Any]) -> Optional[go.Figure]:
    """Create visualization based on query specification"""
    
    if df is None or df.empty:
        st_logger.warning("Cannot create visualization: dataframe is None or empty")
        return None
    
    try:
        st_logger.info(f"Creating visualization with spec: {query_spec}")
        
        chart_type = query_spec.get("chart_type", "bar")
        x_axis = query_spec.get("x_axis")
        y_axis = query_spec.get("y_axis")
        
        st_logger.info(f"Chart parameters - type: {chart_type}, x: {x_axis}, y: {y_axis}")
        
        # Auto-detect axes if not specified
        if not x_axis and len(df.columns) > 0:
            x_axis = df.columns[0]
            st_logger.info(f"Auto-detected x_axis: {x_axis}")
        if not y_axis and len(df.columns) > 1:
            y_axis = df.columns[1]
            st_logger.info(f"Auto-detected y_axis: {y_axis}")
        
        # Ensure columns exist
        if x_axis not in df.columns or y_axis not in df.columns:
            error_msg = f"Columns {x_axis}, {y_axis} not found in data. Available: {list(df.columns)}"
            st_logger.error(error_msg)
            st.warning(f"⚠️ {error_msg}")
            return None
        
        # Create visualization
        st_logger.info(f"Creating {chart_type} chart")
        
        if chart_type == "bar":
            fig = px.bar(df, x=x_axis, y=y_axis, title=f"{y_axis} by {x_axis}")
        elif chart_type == "line":
            fig = px.line(df, x=x_axis, y=y_axis, title=f"{y_axis} over {x_axis}")
        elif chart_type == "pie":
            fig = px.pie(df, names=x_axis, values=y_axis, title=f"Distribution of {y_axis}")
        elif chart_type == "scatter":
            fig = px.scatter(df, x=x_axis, y=y_axis, title=f"{y_axis} vs {x_axis}")
        elif chart_type == "heatmap":
            # Create a pivot table for heatmap
            if len(df.columns) >= 3:
                pivot_df = df.pivot_table(index=x_axis, columns=df.columns[2], values=y_axis, aggfunc='mean')
                fig = px.imshow(pivot_df, title="Heatmap Analysis")
                st_logger.info("Created heatmap visualization")
            else:
                fig = px.bar(df, x=x_axis, y=y_axis, title="Bar Chart (Heatmap not possible)")
                st_logger.warning("Insufficient columns for heatmap, using bar chart")
        else:
            fig = px.bar(df, x=x_axis, y=y_axis, title=f"{y_axis} by {x_axis}")
            st_logger.info(f"Unknown chart type '{chart_type}', defaulting to bar chart")
        
        # Styling
        fig.update_layout(
            template="plotly_white",
            font=dict(size=12),
            title_font_size=16,
            height=400,
            showlegend=True
        )
        
        st_logger.info("Visualization created successfully")
        return fig
        
    except Exception as e:
        error_msg = f"Visualization error: {str(e)}"
        st_logger.error(error_msg)
        st_logger.error(f"Full traceback: {traceback.format_exc()}")
        st.warning(f"⚠️ {error_msg}")
        return None

# ================================
# INSIGHTS GENERATION
# ================================
def generate_insights(df: pd.DataFrame, query_spec: Dict[str, Any], question: str) -> str:
    """Generate insights about the data"""
    
    if df is None or df.empty:
        st_logger.warning("Cannot generate insights: dataframe is None or empty")
        return "No data available for insights."
    
    st_logger.info(f"Generating insights for question: {question[:100]}...")
    st_logger.info(f"Working with dataframe shape: {df.shape}")
    
    try:
        # Basic statistics
        insights = []
        
        # Data overview
        insights.append(f"📊 **Data Overview:** {len(df)} records analyzed")
        
        # Numeric columns insights
        numeric_cols = df.select_dtypes(include=[np.number]).columns
        for col in numeric_cols[:3]:  # Limit to first 3 numeric columns
            if col in df.columns:
                mean_val = df[col].mean()
                median_val = df[col].median()
                insights.append(f"📈 **{col}:** Average = {mean_val:.2f}, Median = {median_val:.2f}")
        
        # Categorical insights
        categorical_cols = df.select_dtypes(include=['object']).columns
        for col in categorical_cols[:2]:  # Limit to first 2 categorical columns
            if col in df.columns and not df[col].empty:
                top_value = df[col].mode().iloc[0] if len(df[col].mode()) > 0 else "N/A"
                unique_count = df[col].nunique()
                insights.append(f"🏷️ **{col}:** {unique_count} unique values, most common: {top_value}")
        
        return "\n\n".join(insights)
        
    except Exception as e:
        return f"Error generating insights: {str(e)}"

# ================================
# MAIN APPLICATION INTERFACE
# ================================
def main(processed_data=None):
    """Main application interface"""
    
    # Load data
    if processed_data is not None:
        # Use provided processed data
        st.session_state.processed_data = processed_data
        st_logger.info(f"Using provided processed data with {len(processed_data)} sheets")
    elif st.session_state.processed_data is None:
        st_logger.info("Loading and processing data for UI")
        with st.spinner("📊 Loading and processing data..."):
            excel_data = load_excel_data()
            if excel_data:
                st_logger.info("Computing derived features for UI")
                st.session_state.processed_data = compute_derived_features(excel_data)
            else:
                st_logger.error("Failed to load Excel data in UI")
    
    data_sheets = st.session_state.processed_data
    
    if not data_sheets:
        st_logger.error("No data available for UI")
        st.error("❌ No data loaded. Please ensure DataSet_Hackathon.xlsx is in the project directory.")
        return
    
    st_logger.info(f"UI loaded with {len(data_sheets)} data sheets")
    
    # Sidebar with features and data info
    with st.sidebar:
        st.header("🔧 Analytics Features")
        
        st.markdown("""
        **🗣️ Natural Language Queries**
        Ask questions about your background screening data
        
        **📊 Smart Visualizations** 
        Auto-generated charts based on your questions
        
        **📈 Performance Metrics**
        TAT, dispute rates, pass rates, and more
        
        **🔄 Comparative Analysis**
        Compare periods and track trends
        
        **🚨 Anomaly Detection**
        Identify outliers and unusual patterns
        """)
        
        st.markdown("---")
        
        st.header("📋 Available Data")
        for sheet_name, df in data_sheets.items():
            st.write(f"**{sheet_name}:** {len(df)} records")
        
        st.markdown("---")
        
        st.header("💡 Example Queries")
        example_queries = [
            "Show average turnaround time for EMP and CRIM this quarter",
            "Which packages have the highest dispute rates?",
            "Compare order volume week by week for the last 12 weeks",
            "Show orders with TAT above 10 days by search type",
            "Is our TAT improving compared to last quarter?",
            "What is the pass rate by search type?",
            "Show dispute rate by company",
            "Highlight anomalies in adjudication decisions",
            "What is TAT?"
        ]
        
        for query in example_queries:
            if st.button(query, key=f"example_{hash(query)}", use_container_width=True):
                st.session_state.example_query = query
    
    # Main interface
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Query input
        query_input = st.text_input(
            "💬 Ask a question about your background screening analytics:",
            value=st.session_state.get('example_query', ''),
            placeholder="e.g., 'Show average turnaround time for EMP and CRIM this quarter'"
        )
        
        # Clear the example query after use
        if 'example_query' in st.session_state:
            del st.session_state.example_query
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("🔍 Analyze", type="primary", use_container_width=True):
            if query_input:
                process_query(query_input, data_sheets)
    
    # Process query on enter
    if query_input and query_input != st.session_state.get('last_processed_query', ''):
        process_query(query_input, data_sheets)
        st.session_state.last_processed_query = query_input
    
    # Show conversation history
    if st.session_state.conversation_history:
        with st.expander("📝 Recent Analysis", expanded=False):
            for i, context in enumerate(reversed(st.session_state.conversation_history[-3:])):
                st.markdown(f"**{i+1}.** {context['query']} *({context.get('row_count', 0)} records)*")

def process_query(query: str, data_sheets: Dict[str, pd.DataFrame]):
    """Process a user query end-to-end"""
    
    st_logger.info(f"Processing user query: {query}")
    
    with st.spinner("🤔 Analyzing your question..."):
        
        # Check for knowledge base queries first
        st_logger.info("Checking for knowledge base queries")
        knowledge_response = provide_knowledge_assistance(query)
        if knowledge_response:
            st_logger.info("Providing knowledge base response")
            st.markdown('<div class="knowledge-card">', unsafe_allow_html=True)
            st.markdown("### 📚 Background Screening Knowledge")
            st.markdown(knowledge_response)
            st.markdown('</div>', unsafe_allow_html=True)
            return
        
        # Generate query specification
        st_logger.info("Generating query specification")
        query_spec = generate_sql_from_natural_language(query, data_sheets)
        
        if "error" in query_spec:
            error_msg = f"Could not process query: {query_spec['error']}"
            st_logger.error(error_msg)
            st.error(f"❌ {error_msg}")
            st.info("💡 Try rephrasing your question or use one of the example queries from the sidebar.")
            return
        
        # Show query specification for debugging
        with st.expander("🔍 Query Analysis", expanded=False):
            st.json(query_spec)
        
        # Execute query
        st_logger.info("Executing query specification")
        result_df, error = execute_query_spec(query_spec, data_sheets)
        
        if error:
            error_msg = f"Query execution error: {error}"
            st_logger.error(error_msg)
            st.error(f"❌ {error_msg}")
            return
        
        if result_df is None or result_df.empty:
            st_logger.warning("No data found for query")
            st.warning("⚠️ No data found for your query. Try adjusting your question.")
            return
        
        st_logger.info(f"Query executed successfully, got {len(result_df)} rows")
        
        # Update context
        update_conversation_context(query, result_df, query_spec)
        
        # Display results
        st.subheader(f"📊 Analysis Results: *{query}*")
        
        # Show key metrics
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("📝 Records", len(result_df))
        with col2:
            st.metric("📋 Columns", len(result_df.columns))
        with col3:
            # Show average of first numeric column
            numeric_cols = result_df.select_dtypes(include=[np.number]).columns
            if len(numeric_cols) > 0:
                avg_val = result_df[numeric_cols[0]].mean()
                st.metric(f"📊 Avg {numeric_cols[0]}", f"{avg_val:.2f}")
        with col4:
            # Show count of unique values in first categorical column
            cat_cols = result_df.select_dtypes(include=['object']).columns
            if len(cat_cols) > 0:
                unique_count = result_df[cat_cols[0]].nunique()
                st.metric(f"🏷️ Unique {cat_cols[0]}", unique_count)
        
        # Create visualization
        if query_spec.get("action") == "chart":
            chart = create_visualization_from_spec(result_df, query_spec)
            if chart:
                st.plotly_chart(chart, use_container_width=True)
                st.caption(f"📈 Chart Type: {query_spec.get('chart_type', 'auto-selected').title()}")
        
        # Generate insights
        if query_spec.get("insights_requested", True):
            insights = generate_insights(result_df, query_spec, query)
            if insights:
                st.markdown('<div class="insight-card">', unsafe_allow_html=True)
                st.markdown("### 🧠 Key Insights")
                st.markdown(insights)
                st.markdown('</div>', unsafe_allow_html=True)
        
        # Data table
        st.subheader("📋 Detailed Data")
        
        # Show sample of data
        display_df = result_df.head(100) if len(result_df) > 100 else result_df
        
        if len(result_df) > 100:
            st.info(f"📊 Showing first 100 rows of {len(result_df)} total results")
        
        st.dataframe(display_df, use_container_width=True)
        
        # Download option
        csv = result_df.to_csv(index=False)
        st.download_button(
            label="📥 Download Results as CSV",
            data=csv,
            file_name=f"background_screening_analysis_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
            mime="text/csv"
        )

def provide_knowledge_assistance(question: str) -> Optional[str]:
    """Check if question is asking for industry term explanation"""
    question_lower = question.lower()
    
    for term, info in INDUSTRY_KNOWLEDGE.items():
        if term.lower() in question_lower:
            return f"**{term}**: {info['definition']}\n\n*Context*: {info['context']}"
    
    # Check for general knowledge questions
    knowledge_indicators = ["what is", "define", "explain", "meaning of", "stands for"]
    if any(indicator in question_lower for indicator in knowledge_indicators):
        for term in INDUSTRY_KNOWLEDGE.keys():
            if term.lower() in question_lower:
                info = INDUSTRY_KNOWLEDGE[term]
                return f"**{term}**: {info['definition']}\n\n*Context*: {info['context']}"
    
    return None

def update_conversation_context(query: str, df: pd.DataFrame, query_spec: Dict[str, Any]):
    """Update conversation context for follow-up queries"""
    context = {
        'query': query,
        'timestamp': datetime.datetime.now(),
        'row_count': len(df),
        'columns': df.columns.tolist() if not df.empty else [],
        'query_spec': query_spec
    }
    
    st.session_state.conversation_history.append(context)
    st.session_state.last_query_context = context
    
    # Keep only last 5 conversations for memory management
    if len(st.session_state.conversation_history) > 5:
        st.session_state.conversation_history = st.session_state.conversation_history[-5:]

# ================================
# RUN APPLICATION
# ================================
if __name__ == "__main__":
    st_logger.info("=" * 50)
    st_logger.info("Starting Accurate Background Screening Analytics Assistant")
    st_logger.info("=" * 50)
    
    try:
        # Load and process data
        st_logger.info("Loading Excel data...")
        data_sheets = load_excel_data()
        
        if data_sheets:
            st_logger.info("Processing derived features...")
            processed_data = compute_derived_features(data_sheets)
            
            if processed_data:
                st_logger.info("Starting main application interface")
                main(processed_data)
            else:
                st_logger.error("Failed to process derived features")
                st.error("❌ Failed to process data features. Check logs for details.")
        else:
            st_logger.error("Failed to load Excel data")
            st.error("❌ Failed to load data. Please check that DataSet_Hackathon.xlsx is in the project directory.")
            
    except Exception as e:
        st_logger.error(f"Application startup error: {str(e)}")
        st_logger.error(f"Full traceback: {traceback.format_exc()}")
        st.error(f"❌ Application startup error: {str(e)}")
        st.info("Check the test_app.log file for detailed error information.")