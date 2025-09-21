import os
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from groq import Groq
import datetime
from typing import Dict, List, Any, Optional
import numpy as np

# ================================
# CONFIG
# ================================
st.set_page_config(
    page_title="🔍 SQL Intelligence Platform", 
    layout="wide",
    initial_sidebar_state="expanded"
)

# Dark theme CSS
st.markdown("""
<style>
    .stApp {
        background-color: #0e1117;
        color: #fafafa;
    }
    
    .main-header {
        font-size: 3rem;
        color: #00d4aa;
        text-align: center;
        margin-bottom: 2rem;
        text-shadow: 2px 2px 4px rgba(0,0,0,0.5);
    }
    
    .section-header {
        font-size: 1.8rem;
        color: #ff6b6b;
        margin: 2rem 0 1rem 0;
        padding: 1rem;
        background: linear-gradient(90deg, #1e3a8a 0%, #3b82f6 100%);
        border-radius: 10px;
        text-align: center;
        box-shadow: 0 4px 6px rgba(0,0,0,0.3);
    }
    
    .metric-card {
        background: linear-gradient(135deg, #1e293b 0%, #334155 100%);
        padding: 1.5rem;
        border-radius: 15px;
        border-left: 5px solid #00d4aa;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.2);
    }
    
    .info-card {
        background: linear-gradient(135deg, #1e3a8a 0%, #3b82f6 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.2);
        color: white;
    }
    
    .success-card {
        background: linear-gradient(135deg, #065f46 0%, #10b981 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.2);
        color: white;
    }
    
    .warning-card {
        background: linear-gradient(135deg, #92400e 0%, #f59e0b 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.2);
        color: white;
    }
    
    .error-card {
        background: linear-gradient(135deg, #991b1b 0%, #dc2626 100%);
        padding: 1.5rem;
        border-radius: 15px;
        margin: 1rem 0;
        box-shadow: 0 8px 16px rgba(0,0,0,0.2);
        color: white;
    }
    
    .stSelectbox label, .stTextInput label, .stFileUploader label {
        color: #00d4aa !important;
        font-weight: bold;
    }
    
    .stDataFrame {
        background-color: #1e293b;
        border-radius: 10px;
        padding: 1rem;
    }
    
    div.stButton > button {
        background: linear-gradient(90deg, #ff6b6b 0%, #4ecdc4 100%);
        color: white;
        border: none;
        padding: 0.75rem 2rem;
        border-radius: 25px;
        font-weight: bold;
        font-size: 1.1rem;
        box-shadow: 0 4px 8px rgba(0,0,0,0.3);
        transition: all 0.3s ease;
    }
    
    div.stButton > button:hover {
        transform: translateY(-2px);
        box-shadow: 0 6px 12px rgba(0,0,0,0.4);
    }
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🔍 SQL Intelligence Platform</h1>', unsafe_allow_html=True)

# Initialize session state
if 'schema_info' not in st.session_state:
    st.session_state.schema_info = ""
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'retry_stats' not in st.session_state:
    st.session_state.retry_stats = {'total_queries': 0, 'successful_first_try': 0, 'retries_needed': 0}

# Groq client
try:
    client = Groq(api_key=st.secrets["groq_api_key"])
except:
    st.error("⚠️ Groq API key not found. Please check your secrets.toml file.")
    st.stop()

DB_FILE = "data.db"

# ================================
# DATABASE FUNCTIONS
# ================================
def load_schema_info() -> str:
    """Load schema information from file or database"""
    # Try to load from schema_info.txt first
    if os.path.exists("schema_info.txt"):
        with open("schema_info.txt", "r") as f:
            return f.read()
    
    # If no schema file, generate from database
    if os.path.exists(DB_FILE):
        return generate_schema_from_db()
    
    return ""

def generate_schema_from_db() -> str:
    """Generate schema description from existing database"""
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get all tables
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        schema_description = "Database Schema:\n\n"
        
        for (table_name,) in tables:
            # Get table info
            cursor.execute(f"PRAGMA table_info({table_name})")
            columns_info = cursor.fetchall()
            
            # Get row count
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            
            schema_description += f"Table: {table_name}\n"
            schema_description += f"  - Rows: {row_count}\n"
            schema_description += f"  - Columns: {len(columns_info)}\n"
            
            # Add column details
            column_names = []
            primary_key = None
            for col_info in columns_info:
                col_name, col_type, not_null, default_val, is_pk = col_info
                column_names.append(col_name)
                if is_pk:
                    primary_key = col_name
            
            schema_description += f"  - Primary Key: {primary_key}\n"
            schema_description += f"  - Columns: {', '.join(column_names)}\n\n"
        
        conn.close()
        return schema_description
        
    except Exception as e:
        return f"Error reading database schema: {str(e)}"

def check_database_status() -> Dict[str, Any]:
    """Check if database exists and get basic info"""
    if not os.path.exists(DB_FILE):
        return {
            'exists': False,
            'message': 'Database not found. Please run convert_excel.py first.'
        }
    
    try:
        conn = sqlite3.connect(DB_FILE)
        cursor = conn.cursor()
        
        # Get table count
        cursor.execute("SELECT COUNT(*) FROM sqlite_master WHERE type='table';")
        table_count = cursor.fetchone()[0]
        
        # Get table names and row counts
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table';")
        tables = cursor.fetchall()
        
        table_info = []
        total_rows = 0
        for (table_name,) in tables:
            cursor.execute(f"SELECT COUNT(*) FROM {table_name}")
            row_count = cursor.fetchone()[0]
            table_info.append({'name': table_name, 'rows': row_count})
            total_rows += row_count
        
        conn.close()
        
        return {
            'exists': True,
            'table_count': table_count,
            'total_rows': total_rows,
            'tables': table_info,
            'message': f'Database loaded: {table_count} tables, {total_rows} total rows'
        }
        
    except Exception as e:
        return {
            'exists': False,
            'message': f'Database error: {str(e)}'
        }

# ================================
# SQL GENERATION WITH GROQ AND AUTO-RETRY
# ================================

def validate_sql_syntax(sql: str) -> Dict[str, Any]:
    """Pre-validate SQL query for common issues"""
    sql_lower = sql.lower().strip()
    
    # Check for dangerous operations
    dangerous_keywords = ['drop', 'delete', 'insert', 'update', 'alter', 'create', 'truncate']
    for keyword in dangerous_keywords:
        if keyword in sql_lower and 'create table' not in sql_lower:
            return {
                'valid': False,
                'error': f"Dangerous SQL operation detected: {keyword}",
                'error_type': 'security'
            }
    
    # Check for empty or invalid SQL
    if not sql or sql.startswith('--') or len(sql.strip()) < 10:
        return {
            'valid': False,
            'error': "Empty or invalid SQL query",
            'error_type': 'empty'
        }
    
    # Check for basic SQL structure
    if not sql_lower.startswith('select') and not sql_lower.startswith('pragma'):
        return {
            'valid': False,
            'error': "Query must start with SELECT or PRAGMA",
            'error_type': 'syntax'
        }
    
    # Check for known table names (case issues)
    correct_tables = ['search_status', 'search_table', 'search_type_table', 'subject_table', 'company_table', 'package_table', 'order_request_table']
    wrong_tables = ['SEARCH_STATUS', 'SEARCH_TABLE', 'SEARCH_TYPE_TABLE', 'SUBJECT_TABLE', 'COMPANY_TABLE', 'PACKAGE_TABLE', 'ORDER_REQUEST_TABLE']
    
    for wrong_table in wrong_tables:
        if wrong_table in sql:
            return {
                'valid': False,
                'error': f"Incorrect table name case: {wrong_table}. Use lowercase.",
                'error_type': 'table_case'
            }
    
    # Check for common column issues
    if 'company_table.package_price' in sql_lower:
        return {
            'valid': False,
            'error': "Column 'package_price' doesn't exist in company_table. Use package_table.package_price instead.",
            'error_type': 'column_error'
        }
    
    return {'valid': True, 'error': None, 'error_type': None}

def fix_common_sql_errors(sql: str, error_type: str) -> str:
    """Attempt to fix common SQL errors automatically"""
    
    if error_type == 'table_case':
        # Fix table name casing
        corrections = {
            'SEARCH_STATUS': 'search_status',
            'SEARCH_TABLE': 'search_table', 
            'SEARCH_TYPE_TABLE': 'search_type_table',
            'SUBJECT_TABLE': 'subject_table',
            'COMPANY_TABLE': 'company_table',
            'PACKAGE_TABLE': 'package_table',
            'ORDER_REQUEST_TABLE': 'order_request_table'
        }
        
        for wrong, correct in corrections.items():
            sql = sql.replace(wrong, correct)
    
    elif error_type == 'column_error':
        # Fix common column errors
        sql = sql.replace('company_table.package_price', 'package_table.package_price')
    
    return sql

def generate_sql_with_groq_retry(question: str, schema_description: str, max_retries: int = 3) -> Dict[str, Any]:
    """Generate SQL using Groq API with automatic retry mechanism"""
    
    base_prompt = f"""
    You are an expert SQL query generator. Convert the following natural language question into a valid SQLite SQL query.

    CRITICAL RULES - FOLLOW EXACTLY:
    1. Return ONLY the SQL query, no explanations or markdown formatting
    2. Use EXACT table names as shown below (case-sensitive, lowercase)
    3. Use EXACT column names as shown below (case-sensitive)
    4. Use proper JOINs when data from multiple tables is needed
    5. Use appropriate WHERE clauses for filtering
    6. Use ORDER BY for sorting when logical
    7. Use LIMIT for large result sets (default 100 unless specified)
    8. Use aggregate functions (COUNT, SUM, AVG, etc.) when appropriate

    === EXACT DATABASE SCHEMA (USE THESE EXACT NAMES) ===
    
    1. search_status (10 rows)
       Columns: Status_code, Status
       Purpose: Status values like "Completed", "Pending", "In Progress", etc.
    
    2. search_table (892 rows) - Main search records
       Columns: SearchId, package_req_id, subject_id, search_type_code, search_status, county_name, state_code, pkg_code, sub_status
       Purpose: Individual search records for each type of check performed
    
    3. search_type_table (51 rows) - Types of background checks
       Columns: search_type_code, search_type, search_type_category
       Purpose: Master list of different types of searches (criminal, employment, etc.)
    
    4. subject_table (114 rows) - People being background checked
       Columns: subject_id, subject_name, subject_alias, subject_contact, subject_address1, subject_address2, sbj_city
       Purpose: Individuals who are subjects of background checks
    
    5. company_table (66 rows) - Companies providing services
       Columns: comp_id, comp_name, comp_code
       Purpose: Master list of background check service companies
       IMPORTANT: NO price information in this table
    
    6. package_table (81 rows) - Service packages
       Columns: package_code, package_name, package_price, comp_code
       Purpose: Different background check packages with pricing
       IMPORTANT: This table contains package_price, NOT company_table
    
    7. order_request_table (114 rows) - Orders/requests
       Columns: order_id, order_packageId, order_SubjectID, order_CompanyCode, Order_status, Order_packcageCode
       Purpose: Orders placed for background checks
    
    === KEY RELATIONSHIPS FOR JOINS ===
    - search_table.subject_id = subject_table.subject_id
    - search_table.search_type_code = search_type_table.search_type_code
    - search_table.search_status = search_status.Status_code
    - search_table.pkg_code = package_table.package_code
    - order_request_table.order_SubjectID = subject_table.subject_id
    - order_request_table.order_packageId = package_table.package_code
    - order_request_table.order_CompanyCode = company_table.comp_code
    - package_table.comp_code = company_table.comp_code
    
    === COMMON PATTERNS ===
    - For tables: SELECT name FROM sqlite_master WHERE type='table'
    - For columns: PRAGMA table_info(table_name)
    - For pricing: Use package_table.package_price (NEVER company_table.package_price)
    - For search counts: COUNT(*) FROM search_table
    - For states: search_table.state_code
    - For search types: JOIN search_table with search_type_table
    - For status: JOIN search_table with search_status
    
    === FORBIDDEN ===
    - NEVER use uppercase table names (e.g., COMPANY_TABLE, SEARCH_TABLE)
    - NEVER use company_table.package_price (column doesn't exist)
    - NEVER use non-existent columns
    - NEVER use DROP, DELETE, INSERT, UPDATE, ALTER operations

    Original Schema Info: {schema_description}
    
    Question: {question}
    """
    
    retry_count = 0
    last_error = None
    retry_history = []
    
    while retry_count < max_retries:
        try:
            # Build enhanced prompt for retries
            if retry_count > 0:
                retry_info = f"""
                
    === RETRY ATTEMPT {retry_count + 1} ===
    Previous attempts failed with these errors:
    {chr(10).join([f"- Attempt {i+1}: {err}" for i, err in enumerate(retry_history)])}
    
    CRITICAL: Learn from these errors and generate a completely different, correct query.
    Double-check table names, column names, and syntax.
                """
                prompt = base_prompt + retry_info + f"\n\nQuestion: {question}\n\nGenerate ONLY a valid SQLite query."
            else:
                prompt = base_prompt + f"\n\nQuestion: {question}\n\nGenerate ONLY a valid SQLite query using the EXACT table and column names above."
            
            # Call Groq API
            response = client.chat.completions.create(
                model="llama-3.1-8b-instant",
                messages=[
                    {"role": "system", "content": "You are an expert SQL generator. Study the complete schema and relationships carefully. Return only valid SQLite queries that use correct table and column names. Pay special attention to foreign key relationships."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1 + (retry_count * 0.1),  # Increase creativity on retries
                max_tokens=1000
            )
            
            if response and response.choices and len(response.choices) > 0:
                sql = response.choices[0].message.content.strip()
                
                # Clean up the response
                sql = sql.replace('```sql', '').replace('```', '').strip()
                
                # Pre-validate the SQL
                validation = validate_sql_syntax(sql)
                
                if validation['valid']:
                    # Test execute the query to see if it actually works
                    test_result = execute_sql_query(sql)
                    
                    if test_result['success']:
                        return {
                            'success': True,
                            'sql': sql,
                            'attempts': retry_count + 1,
                            'message': f"Query generated successfully on attempt {retry_count + 1}"
                        }
                    else:
                        # SQL syntax was okay but execution failed
                        error_msg = f"Execution error: {test_result['error']}"
                        retry_history.append(error_msg)
                        last_error = error_msg
                else:
                    # Try to fix common errors automatically
                    if validation['error_type'] in ['table_case', 'column_error']:
                        fixed_sql = fix_common_sql_errors(sql, validation['error_type'])
                        test_result = execute_sql_query(fixed_sql)
                        
                        if test_result['success']:
                            return {
                                'success': True,
                                'sql': fixed_sql,
                                'attempts': retry_count + 1,
                                'message': f"Query generated and auto-fixed on attempt {retry_count + 1}"
                            }
                    
                    # Validation failed
                    error_msg = f"Validation error: {validation['error']}"
                    retry_history.append(error_msg)
                    last_error = error_msg
            else:
                error_msg = "No response from Groq API"
                retry_history.append(error_msg)
                last_error = error_msg
                
        except Exception as e:
            error_msg = f"API Error: {str(e)}"
            retry_history.append(error_msg)
            last_error = error_msg
        
        retry_count += 1
    
    # All retries failed, return fallback
    return {
        'success': False,
        'sql': "SELECT name FROM sqlite_master WHERE type='table'",
        'attempts': max_retries,
        'message': f"Failed after {max_retries} attempts. Last error: {last_error}",
        'retry_history': retry_history
    }

def generate_sql_with_groq(question: str, schema_description: str) -> str:
    """Generate SQL using Groq API with enhanced context"""
    
    prompt = f"""
    You are an expert SQL query generator. Convert the following natural language question into a valid SQLite SQL query.

    CRITICAL RULES - FOLLOW EXACTLY:
    1. Return ONLY the SQL query, no explanations or markdown formatting
    2. Use EXACT table names as shown below (case-sensitive, lowercase)
    3. Use EXACT column names as shown below (case-sensitive)
    4. Use proper JOINs when data from multiple tables is needed
    5. Use appropriate WHERE clauses for filtering
    6. Use ORDER BY for sorting when logical
    7. Use LIMIT for large result sets (default 100 unless specified)
    8. Use aggregate functions (COUNT, SUM, AVG, etc.) when appropriate

    === EXACT DATABASE SCHEMA (USE THESE EXACT NAMES) ===
    
    1. search_status (10 rows)
       Columns: Status_code, Status
       Purpose: Status values like "Completed", "Pending", "In Progress", etc.
    
    2. search_table (892 rows) - Main search records
       Columns: SearchId, package_req_id, subject_id, search_type_code, search_status, county_name, state_code, pkg_code, sub_status
       Purpose: Individual search records for each type of check performed
    
    3. search_type_table (51 rows) - Types of background checks
       Columns: search_type_code, search_type, search_type_category
       Purpose: Master list of different types of searches (criminal, employment, etc.)
    
    4. subject_table (114 rows) - People being background checked
       Columns: subject_id, subject_name, subject_alias, subject_contact, subject_address1, subject_address2, sbj_city
       Purpose: Individuals who are subjects of background checks
    
    5. company_table (66 rows) - Companies providing services
       Columns: comp_id, comp_name, comp_code
       Purpose: Master list of background check service companies
       IMPORTANT: NO price information in this table
    
    6. package_table (81 rows) - Service packages
       Columns: package_code, package_name, package_price, comp_code
       Purpose: Different background check packages with pricing
       IMPORTANT: This table contains package_price, NOT company_table
    
    7. order_request_table (114 rows) - Orders/requests
       Columns: order_id, order_packageId, order_SubjectID, order_CompanyCode, Order_status, Order_packcageCode
       Purpose: Orders placed for background checks
    
    === KEY RELATIONSHIPS FOR JOINS ===
    - search_table.subject_id = subject_table.subject_id
    - search_table.search_type_code = search_type_table.search_type_code
    - search_table.search_status = search_status.Status_code
    - search_table.pkg_code = package_table.package_code
    - order_request_table.order_SubjectID = subject_table.subject_id
    - order_request_table.order_packageId = package_table.package_code
    - order_request_table.order_CompanyCode = company_table.comp_code
    - package_table.comp_code = company_table.comp_code
    
    === COMMON PATTERNS ===
    - For tables: SELECT name FROM sqlite_master WHERE type='table'
    - For columns: PRAGMA table_info(table_name)
    - For pricing: Use package_table.package_price (NEVER company_table.package_price)
    - For search counts: COUNT(*) FROM search_table
    - For states: search_table.state_code
    - For search types: JOIN search_table with search_type_table
    - For status: JOIN search_table with search_status
    
    === FORBIDDEN ===
    - NEVER use uppercase table names (e.g., COMPANY_TABLE, SEARCH_TABLE)
    - NEVER use company_table.package_price (column doesn't exist)
    - NEVER use non-existent columns
    - NEVER use DROP, DELETE, INSERT, UPDATE, ALTER operations

    Original Schema Info: {schema_description}
    
    Question: {question}
    
    Generate ONLY a valid SQLite query using the EXACT table and column names above.
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": "You are an expert SQL generator. Study the complete schema and relationships carefully. Return only valid SQLite queries that use correct table and column names. Pay special attention to foreign key relationships."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.1,
            max_tokens=1000
        )
        
        if response and response.choices and len(response.choices) > 0:
            sql = response.choices[0].message.content.strip()
            
            # Clean up the response
            sql = sql.replace('```sql', '').replace('```', '').strip()
            
            # If no valid SQL returned, provide a fallback
            if not sql or sql.startswith('--'):
                return "SELECT name FROM sqlite_master WHERE type='table'"
            
            return sql
        else:
            return "SELECT name FROM sqlite_master WHERE type='table'"
        
    except Exception as e:
        st.error(f"⚠️ Groq API Error: {str(e)}")
        return "SELECT name FROM sqlite_master WHERE type='table'"

# ================================
# QUERY EXECUTION
# ================================
def execute_sql_query(sql: str) -> Dict[str, Any]:
    """Execute SQL query safely and return results"""
    
    # Basic safety checks
    dangerous_keywords = ['drop', 'delete', 'insert', 'update', 'alter', 'create', 'truncate']
    sql_lower = sql.lower()
    
    for keyword in dangerous_keywords:
        if keyword in sql_lower and 'create table' not in sql_lower:
            return {
                'success': False,
                'error': f"Potentially dangerous SQL operation detected: {keyword}",
                'data': pd.DataFrame()
            }
    
    try:
        conn = sqlite3.connect(DB_FILE)
        df = pd.read_sql_query(sql, conn)
        conn.close()
        
        return {
            'success': True,
            'data': df,
            'row_count': len(df),
            'message': f"Query executed successfully. Retrieved {len(df)} rows."
        }
        
    except Exception as e:
        return {
            'success': False,
            'error': str(e),
            'data': pd.DataFrame(),
            'message': f"SQL execution error: {str(e)}"
        }

# ================================
# INTELLIGENT VISUALIZATION
# ================================
def determine_visualization_type(df: pd.DataFrame, query: str) -> Dict[str, Any]:
    """Intelligently determine the best visualization type"""
    
    if df.empty:
        return {'type': 'none', 'reason': 'No data to visualize'}
    
    # Analyze data characteristics
    numeric_cols = df.select_dtypes(include=[np.number]).columns.tolist()
    categorical_cols = df.select_dtypes(include=['object', 'category']).columns.tolist()
    date_cols = []
    
    # Check for date columns
    for col in df.columns:
        if df[col].dtype == 'object':
            try:
                pd.to_datetime(df[col].head(10))
                date_cols.append(col)
            except:
                pass
    
    query_lower = query.lower()
    n_rows = len(df)
    n_cols = len(df.columns)
    
    # Decision logic for visualization type
    
    # Time series
    if date_cols and numeric_cols:
        return {
            'type': 'line',
            'x': date_cols[0],
            'y': numeric_cols[0],
            'reason': 'Time series data detected'
        }
    
    # Geographic data
    if any(geo_word in query_lower for geo_word in ['state', 'country', 'region', 'location']):
        if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
            return {
                'type': 'choropleth',
                'x': categorical_cols[0],
                'y': numeric_cols[0],
                'reason': 'Geographic data detected'
            }
    
    # Distribution analysis
    if len(numeric_cols) == 1 and n_rows > 10:
        return {
            'type': 'histogram',
            'x': numeric_cols[0],
            'reason': 'Single numeric variable - distribution analysis'
        }
    
    # Correlation analysis
    if len(numeric_cols) >= 2:
        return {
            'type': 'scatter',
            'x': numeric_cols[0],
            'y': numeric_cols[1],
            'reason': 'Multiple numeric variables - correlation analysis'
        }
    
    # Categorical comparison
    if len(categorical_cols) >= 1 and len(numeric_cols) >= 1:
        if n_rows <= 20:
            return {
                'type': 'bar',
                'x': categorical_cols[0],
                'y': numeric_cols[0],
                'reason': 'Categorical comparison with manageable data size'
            }
        else:
            return {
                'type': 'bar_top',
                'x': categorical_cols[0],
                'y': numeric_cols[0],
                'reason': 'Top categories analysis for large dataset'
            }
    
    # Pie chart for proportions
    if any(word in query_lower for word in ['proportion', 'percentage', 'share', 'distribution']) and len(categorical_cols) >= 1:
        return {
            'type': 'pie',
            'x': categorical_cols[0],
            'reason': 'Proportion analysis requested'
        }
    
    # Default to table for complex data
    return {
        'type': 'table',
        'reason': f'Complex data structure ({n_rows} rows, {n_cols} cols) - table view recommended'
    }

def create_visualization(df: pd.DataFrame, viz_config: Dict[str, Any], query: str) -> Optional[go.Figure]:
    """Create the appropriate visualization"""
    
    if viz_config['type'] == 'none' or viz_config['type'] == 'table':
        return None
    
    try:
        fig = None
        
        if viz_config['type'] == 'line':
            fig = px.line(df, x=viz_config['x'], y=viz_config['y'], 
                         title=f"Time Series: {viz_config['y']} over {viz_config['x']}")
        
        elif viz_config['type'] == 'bar':
            fig = px.bar(df, x=viz_config['x'], y=viz_config['y'],
                        title=f"{viz_config['y']} by {viz_config['x']}")
        
        elif viz_config['type'] == 'bar_top':
            # Show top 15 categories
            df_top = df.nlargest(15, viz_config['y'])
            fig = px.bar(df_top, x=viz_config['x'], y=viz_config['y'],
                        title=f"Top 15: {viz_config['y']} by {viz_config['x']}")
        
        elif viz_config['type'] == 'scatter':
            fig = px.scatter(df, x=viz_config['x'], y=viz_config['y'],
                           title=f"{viz_config['y']} vs {viz_config['x']}")
        
        elif viz_config['type'] == 'histogram':
            fig = px.histogram(df, x=viz_config['x'], nbins=30,
                             title=f"Distribution of {viz_config['x']}")
        
        elif viz_config['type'] == 'pie':
            # Aggregate data for pie chart
            if viz_config['x'] in df.columns:
                pie_data = df[viz_config['x']].value_counts().head(10)
                fig = px.pie(values=pie_data.values, names=pie_data.index,
                           title=f"Distribution of {viz_config['x']}")
        
        elif viz_config['type'] == 'choropleth' and 'state' in viz_config['x'].lower():
            fig = px.choropleth(df, locations=viz_config['x'], 
                              color=viz_config['y'],
                              locationmode='USA-states',
                              title=f"{viz_config['y']} by State")
        
        # Apply dark theme
        if fig:
            fig.update_layout(
                template='plotly_dark',
                title_font_size=20,
                title_x=0.5,
                height=500
            )
        
        return fig
        
    except Exception as e:
        st.error(f"Visualization error: {str(e)}")
        return None

# ================================
# MAIN APPLICATION INTERFACE
# ================================

def main():
    # Check database status
    db_status = check_database_status()
    
    # Sidebar for database info
    with st.sidebar:
        st.markdown('<div class="section-header">📊 Database Status</div>', unsafe_allow_html=True)
        
        if db_status['exists']:
            st.markdown(f'<div class="success-card">✅ {db_status["message"]}</div>', unsafe_allow_html=True)
            
            # Display table information
            st.markdown("**📋 Tables:**")
            for table in db_status['tables']:
                st.markdown(f"- **{table['name']}**: {table['rows']} rows")
            
            # Load schema info
            if not st.session_state.schema_info:
                st.session_state.schema_info = load_schema_info()
            
            # Display schema info
            with st.expander("🔍 View Schema Details"):
                st.text(st.session_state.schema_info)
            
            # Display retry statistics
            st.markdown("**🔄 Query Generation Stats:**")
            stats = st.session_state.retry_stats
            if stats['total_queries'] > 0:
                success_rate = (stats['successful_first_try'] / stats['total_queries']) * 100
                st.markdown(f"- **Total Queries**: {stats['total_queries']}")
                st.markdown(f"- **First Try Success**: {stats['successful_first_try']} ({success_rate:.1f}%)")
                st.markdown(f"- **Retries Needed**: {stats['retries_needed']}")
            else:
                st.markdown("- No queries executed yet")
                
        else:
            st.markdown(f'<div class="error-card">❌ {db_status["message"]}</div>', unsafe_allow_html=True)
            st.markdown("""
            **To get started:**
            1. Run `python convert_excel.py` first
            2. This will create the database from your Excel file
            3. Then return here to query the data
            """)
            return
    
    # Main content area
    # Section 1: Natural Language Input
    st.markdown('<div class="section-header">💬 Natural Language Query</div>', unsafe_allow_html=True)
    
    col1, col2 = st.columns([4, 1])
    
    with col1:
        user_query = st.text_input(
            "Ask a question about your data:",
            placeholder="e.g., Show me the top 10 subjects by search count",
            help="Ask any question about your data in plain English"
        )
    
    with col2:
        execute_query = st.button("🔍 Execute", type="primary")
    
    # Quick query suggestions
    st.markdown("**💡 Quick suggestions:**")
    suggestions = [
        "Show me all tables in the database",
        "What are the different search types?", 
        "Display all companies from company_table",
        "Count total records in search_table",
        "Show first 10 subjects from subject_table",
        "List all search status from search_status table",
        "Show packages with their prices from package_table",
        "Display order requests with their status"
    ]
    
    # Create more columns for suggestions
    suggestion_cols = st.columns(4)
    for i, suggestion in enumerate(suggestions):
        with suggestion_cols[i % 4]:
            if st.button(f"💭 {suggestion[:25]}...", key=f"main_sugg_{i}"):
                user_query = suggestion
                execute_query = True
    
    # Process query when executed
    if execute_query and user_query:
        # Section 2: Retrieved Table
        st.markdown('<div class="section-header">📋 Query Results</div>', unsafe_allow_html=True)
        
        # Generate SQL with retry mechanism
        with st.spinner("🤖 Generating SQL query with auto-retry..."):
            sql_result = generate_sql_with_groq_retry(user_query, st.session_state.schema_info)
        
        # Update statistics
        if 'retry_stats' not in st.session_state:
            st.session_state.retry_stats = {'total_queries': 0, 'successful_first_try': 0, 'retries_needed': 0}
        
        st.session_state.retry_stats['total_queries'] += 1
        if sql_result['attempts'] == 1 and sql_result['success']:
            st.session_state.retry_stats['successful_first_try'] += 1
        elif sql_result['attempts'] > 1:
            st.session_state.retry_stats['retries_needed'] += 1
        
        # Display retry information
        if sql_result['attempts'] > 1:
            if sql_result['success']:
                st.markdown(f'<div class="warning-card">🔄 Query generated successfully after {sql_result["attempts"]} attempts</div>', unsafe_allow_html=True)
            else:
                st.markdown(f'<div class="error-card">❌ Failed after {sql_result["attempts"]} attempts: {sql_result["message"]}</div>', unsafe_allow_html=True)
                
                # Show retry history
                with st.expander("🔍 View Retry History"):
                    for i, error in enumerate(sql_result.get('retry_history', []), 1):
                        st.error(f"Attempt {i}: {error}")
        
        # Check if SQL generation succeeded
        if not sql_result['success']:
            st.error("❌ Failed to generate valid SQL query after multiple attempts. Using fallback query.")
        
        sql_query = sql_result['sql']
        
        # Display generated SQL
        with st.expander("🔍 Generated SQL Query"):
            st.code(sql_query, language='sql')
            if sql_result['attempts'] > 1:
                st.info(f"✅ Final working query (attempt #{sql_result['attempts']})")
        
        # Execute SQL (it should work since we tested it in the retry mechanism)
        with st.spinner("⚡ Executing validated query..."):
            result = execute_sql_query(sql_query)
        
        if result['success']:
            df = result['data']
            
            st.markdown(f'<div class="success-card">✅ {result["message"]}</div>', unsafe_allow_html=True)
            
            # Display data table
            if not df.empty:
                st.dataframe(
                    df, 
                    use_container_width=True,
                    height=400
                )
                
                # Download option
                csv = df.to_csv(index=False)
                st.download_button(
                    label="📥 Download Results as CSV",
                    data=csv,
                    file_name=f"query_results_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
                
                # Section 3: Best-fit Visualization
                st.markdown('<div class="section-header">📊 Intelligent Visualization</div>', unsafe_allow_html=True)
                
                try:
                    # Determine visualization
                    viz_config = determine_visualization_type(df, user_query)
                    
                    st.markdown(f'<div class="info-card">🎯 <strong>Visualization Strategy:</strong> {viz_config["reason"]}</div>', unsafe_allow_html=True)
                    
                    # Create and display visualization
                    if viz_config['type'] != 'table' and viz_config['type'] != 'none':
                        fig = create_visualization(df, viz_config, user_query)
                        if fig:
                            st.plotly_chart(fig, use_container_width=True)
                        else:
                            st.info("📊 Table view is the best representation for this data.")
                    else:
                        st.info("📊 Table view is the best representation for this data.")
                        
                except Exception as viz_error:
                    st.warning(f"⚠️ Visualization error: {str(viz_error)}")
                    st.info("📊 Data displayed in table format above.")
                
            else:
                st.warning("⚠️ Query returned no results.")
        else:
            st.markdown(f'<div class="warning-card">❌ {result["message"]}</div>', unsafe_allow_html=True)
    
    # Footer
    st.markdown("---")
    st.markdown(
        "🔬 **SQL Intelligence Platform** | Built with Streamlit, Groq AI, and Plotly | "
        "✨ Natural language to SQL with intelligent visualizations"
    )

# ================================
# RUN APPLICATION
# ================================
if __name__ == "__main__":
    main()