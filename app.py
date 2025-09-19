import os
import sqlite3
import pandas as pd
import streamlit as st
import plotly.express as px
import plotly.graph_objects as go
from plotly.subplots import make_subplots
from faker import Faker
from groq import Groq
import datetime
import re
from typing import Dict, List, Any, Optional
import hashlib

# ================================
# CONFIG
# ================================
st.set_page_config(
    page_title="🔍 Background Screening Assistant", 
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
</style>
""", unsafe_allow_html=True)

st.markdown('<h1 class="main-header">🔍 Background Screening Conversational Assistant</h1>', unsafe_allow_html=True)

# Initialize session state for context retention
if 'conversation_history' not in st.session_state:
    st.session_state.conversation_history = []
if 'last_query_context' not in st.session_state:
    st.session_state.last_query_context = {}

# Groq client
client = Groq(api_key=st.secrets["groq_api_key"])

DB_FILE = "background_screening.db"


# ================================
# INDUSTRY KNOWLEDGE BASE
# ================================
INDUSTRY_KNOWLEDGE = {
    "DHS": {
        "definition": "Department of Homeland Security - Federal agency searches for immigration and security clearance verification",
        "context": "Used for employment eligibility verification and security clearances"
    },
    "CRIM": {
        "definition": "Criminal background check - Searches for criminal history records",
        "context": "Most common background screening component, checks for convictions, arrests, and court records"
    },
    "MVR": {
        "definition": "Motor Vehicle Records - Driving history and license verification",
        "context": "Required for positions involving driving, delivery, or company vehicle use"
    },
    "EMP": {
        "definition": "Employment verification - Confirms previous work history and experience",
        "context": "Verifies job titles, dates of employment, and sometimes salary information"
    },
    "EDU": {
        "definition": "Education verification - Confirms academic credentials and degrees",
        "context": "Verifies degrees, certifications, and educational achievements"
    },
    "SSN": {
        "definition": "Social Security Number trace - Identity verification through SSN history",
        "context": "Helps verify identity and uncover additional addresses and aliases"
    },
    "ADDR": {
        "definition": "Address history verification - Confirms residential history",
        "context": "Used to ensure complete geographic coverage for criminal searches"
    },
    "REF": {
        "definition": "Reference check - Professional and personal references",
        "context": "Qualitative assessment of character, work performance, and reliability"
    },
    "DRUG": {
        "definition": "Drug screening - Tests for illegal substances and alcohol",
        "context": "Required for safety-sensitive positions and DOT regulations"
    },
    "CREDIT": {
        "definition": "Credit report - Financial history and creditworthiness",
        "context": "Used for positions involving financial responsibility or access to sensitive data"
    }
}

# ================================
# COMPLIANCE AND PRIVACY CONTROLS
# ================================
SENSITIVE_PATTERNS = [
    r'\b\d{3}-\d{2}-\d{4}\b',  # SSN pattern
    r'\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b',  # Email
    r'\b\d{4}\s?\d{4}\s?\d{4}\s?\d{4}\b',  # Credit card
    r'\b\d{3}\s?\d{3}\s?\d{4}\b',  # Phone number
]

def sanitize_output(text: str) -> str:
    """Remove or mask sensitive information from outputs"""
    for pattern in SENSITIVE_PATTERNS:
        text = re.sub(pattern, '[REDACTED]', text)
    return text

# ================================
# ENHANCED DATABASE SETUP
# ================================
def init_enhanced_db():
    """Create comprehensive background screening database schema"""
    
    # Use a timeout and WAL mode for better concurrency
    conn = sqlite3.connect(DB_FILE, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    conn.execute("PRAGMA synchronous=NORMAL;")
    conn.execute("PRAGMA cache_size=1000;")
    conn.execute("PRAGMA temp_store=memory;")
    
    cur = conn.cursor()

    # Core tables
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Subjects (
        subject_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        dob DATE,
        ssn_hash TEXT,  -- Hashed for privacy
        email_hash TEXT,  -- Hashed for privacy
        phone_hash TEXT,  -- Hashed for privacy
        current_address TEXT,
        created_date DATE DEFAULT CURRENT_DATE
    )
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Recruiters (
        recruiter_id INTEGER PRIMARY KEY,
        name TEXT NOT NULL,
        company TEXT,
        department TEXT,
        region TEXT,
        active BOOLEAN DEFAULT 1
    )
    """)
    
    cur.execute("""
    CREATE TABLE IF NOT EXISTS Geographies (
        geography_id INTEGER PRIMARY KEY,
        state_code TEXT,
        state_name TEXT,
        county TEXT,
        jurisdiction TEXT,
        court_type TEXT
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Background_Orders (
        order_id INTEGER PRIMARY KEY,
        subject_id INTEGER,
        recruiter_id INTEGER,
        order_type TEXT,  -- 'Standard', 'Enhanced', 'Executive'
        status TEXT,  -- 'Draft', 'Pending', 'In Progress', 'Completed', 'On Hold'
        priority TEXT,  -- 'Low', 'Normal', 'High', 'Rush'
        order_date DATE,
        requested_completion DATE,
        actual_completion DATE,
        total_cost DECIMAL(10,2),
        FOREIGN KEY (subject_id) REFERENCES Subjects(subject_id),
        FOREIGN KEY (recruiter_id) REFERENCES Recruiters(recruiter_id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Background_Searches (
        search_id INTEGER PRIMARY KEY,
        order_id INTEGER,
        search_type TEXT,  -- 'CRIM', 'EMP', 'EDU', 'MVR', 'DHS', 'DRUG', etc.
        geography_id INTEGER,
        status TEXT,
        start_date DATE,
        completion_date DATE,
        result_status TEXT,  -- 'Clear', 'Review Required', 'Red Flag', 'Unable to Complete'
        cost DECIMAL(8,2),
        notes TEXT,
        FOREIGN KEY (order_id) REFERENCES Background_Orders(order_id),
        FOREIGN KEY (geography_id) REFERENCES Geographies(geography_id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Disputes (
        dispute_id INTEGER PRIMARY KEY,
        search_id INTEGER,
        dispute_type TEXT,  -- 'Inaccuracy', 'Incomplete', 'Not Mine', 'Outdated'
        status TEXT,  -- 'Open', 'Under Review', 'Resolved', 'Rejected'
        filed_date DATE,
        resolution_date DATE,
        description TEXT,
        resolution_notes TEXT,
        FOREIGN KEY (search_id) REFERENCES Background_Searches(search_id)
    )
    """)

    cur.execute("""
    CREATE TABLE IF NOT EXISTS Compliance_Records (
        compliance_id INTEGER PRIMARY KEY,
        order_id INTEGER,
        regulation_type TEXT,  -- 'FCRA', 'EEOC', 'State Law', 'Company Policy'
        compliance_status TEXT,  -- 'Compliant', 'Non-Compliant', 'Under Review'
        audit_date DATE,
        notes TEXT,
        FOREIGN KEY (order_id) REFERENCES Background_Orders(order_id)
    )
    """)

    # Check if data already exists
    try:
        cur.execute("SELECT COUNT(*) FROM Subjects")
        if cur.fetchone()[0] == 0:
            populate_sample_data(cur)
    except sqlite3.OperationalError as e:
        st.warning(f"Database initialization warning: {e}")
        # Continue anyway - tables are created

    conn.commit()
    conn.close()

def populate_sample_data(cur):
    """Generate realistic background screening sample data"""
    fake = Faker()
    
    # Sample data constants
    order_statuses = ["Draft", "Pending", "In Progress", "Completed", "On Hold"]
    priorities = ["Low", "Normal", "High", "Rush"]
    order_types = ["Standard", "Enhanced", "Executive"]
    search_types = ["CRIM", "EMP", "EDU", "MVR", "DHS", "DRUG", "CREDIT", "SSN", "ADDR", "REF"]
    result_statuses = ["Clear", "Review Required", "Red Flag", "Unable to Complete"]
    dispute_types = ["Inaccuracy", "Incomplete", "Not Mine", "Outdated"]
    dispute_statuses = ["Open", "Under Review", "Resolved", "Rejected"]
    
    # Generate Recruiters
    companies = ["TechCorp Inc", "Global Solutions", "Healthcare Partners", "Financial Services LLC", "Manufacturing Co"]
    departments = ["HR", "Talent Acquisition", "Operations", "Security", "Compliance"]
    regions = ["Northeast", "Southeast", "Midwest", "Southwest", "West Coast"]
    
    recruiter_ids = []
    for _ in range(25):
        name = fake.name()
        company = fake.random_element(companies)
        department = fake.random_element(departments)
        region = fake.random_element(regions)
        cur.execute("""INSERT INTO Recruiters (name, company, department, region) 
                       VALUES (?, ?, ?, ?)""", (name, company, department, region))
        recruiter_ids.append(cur.lastrowid)
    
    # Generate Geographies
    states = [
        ("CA", "California"), ("TX", "Texas"), ("FL", "Florida"), ("NY", "New York"),
        ("PA", "Pennsylvania"), ("IL", "Illinois"), ("OH", "Ohio"), ("GA", "Georgia"),
        ("NC", "North Carolina"), ("MI", "Michigan")
    ]
    
    geography_ids = []
    for state_code, state_name in states:
        for _ in range(5):  # 5 counties per state
            county = fake.city() + " County"
            jurisdiction = fake.random_element(["District Court", "Superior Court", "Municipal Court"])
            court_type = fake.random_element(["Criminal", "Civil", "Traffic"])
            cur.execute("""INSERT INTO Geographies (state_code, state_name, county, jurisdiction, court_type) 
                           VALUES (?, ?, ?, ?, ?)""", 
                        (state_code, state_name, county, jurisdiction, court_type))
            geography_ids.append(cur.lastrowid)
    
    # Generate Subjects and Orders
    for _ in range(100):
        # Subject
        name = fake.name()
        dob = fake.date_of_birth(minimum_age=18, maximum_age=65)
        ssn_hash = hashlib.sha256(fake.ssn().encode()).hexdigest()[:16]
        email_hash = hashlib.sha256(fake.email().encode()).hexdigest()[:16]
        phone_hash = hashlib.sha256(fake.phone_number().encode()).hexdigest()[:16]
        address = fake.address()
        created_date = fake.date_this_year()
        
        cur.execute("""INSERT INTO Subjects (name, dob, ssn_hash, email_hash, phone_hash, current_address, created_date) 
                       VALUES (?, ?, ?, ?, ?, ?, ?)""",
                    (name, dob, ssn_hash, email_hash, phone_hash, address, created_date))
        subject_id = cur.lastrowid
        
        # Background Order
        recruiter_id = fake.random_element(recruiter_ids)
        order_type = fake.random_element(order_types)
        status = fake.random_element(order_statuses)
        priority = fake.random_element(priorities)
        order_date = fake.date_this_year()
        requested_completion = fake.date_between(start_date=order_date, end_date='today')
        actual_completion = None
        if status == "Completed":
            # Ensure actual completion is between order date and requested completion
            max_actual_completion = min(requested_completion, datetime.date.today())
            if max_actual_completion >= order_date:
                actual_completion = fake.date_between(start_date=order_date, end_date=max_actual_completion)
            else:
                actual_completion = order_date
        
        total_cost = round(fake.random.uniform(50.0, 500.0), 2)
        
        cur.execute("""INSERT INTO Background_Orders 
                       (subject_id, recruiter_id, order_type, status, priority, order_date, 
                        requested_completion, actual_completion, total_cost) 
                       VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                    (subject_id, recruiter_id, order_type, status, priority, order_date,
                     requested_completion, actual_completion, total_cost))
        order_id = cur.lastrowid
        
        # Background Searches
        num_searches = fake.random_int(min=2, max=6)
        for _ in range(num_searches):
            search_type = fake.random_element(search_types)
            geography_id = fake.random_element(geography_ids) if search_type in ["CRIM"] else None
            search_status = fake.random_element(order_statuses)
            start_date = fake.date_between(start_date=order_date, end_date='today')
            completion_date = None
            if search_status == "Completed":
                # Ensure completion date is after start date but not in future
                max_completion_date = min(
                    start_date + datetime.timedelta(days=14),
                    datetime.date.today()
                )
                if max_completion_date > start_date:
                    completion_date = fake.date_between(start_date=start_date, end_date=max_completion_date)
                else:
                    completion_date = start_date
            
            result_status = fake.random_element(result_statuses)
            cost = round(fake.random.uniform(15.0, 75.0), 2)
            notes = fake.text(max_nb_chars=100) if fake.random.random() < 0.3 else None
            
            cur.execute("""INSERT INTO Background_Searches 
                           (order_id, search_type, geography_id, status, start_date, 
                            completion_date, result_status, cost, notes) 
                           VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)""",
                        (order_id, search_type, geography_id, search_status, start_date,
                         completion_date, result_status, cost, notes))
            search_id = cur.lastrowid
            
            # Occasional disputes
            if fake.random.random() < 0.1:  # 10% chance of dispute
                dispute_type = fake.random_element(dispute_types)
                dispute_status = fake.random_element(dispute_statuses)
                filed_date = fake.date_between(start_date=completion_date or start_date, end_date='today')
                resolution_date = None
                if dispute_status == "Resolved":
                    # Ensure resolution date is after filed date but not too far in future
                    max_resolution_date = min(
                        filed_date + datetime.timedelta(days=21),
                        datetime.date.today()
                    )
                    if max_resolution_date > filed_date:
                        resolution_date = fake.date_between(start_date=filed_date, end_date=max_resolution_date)
                    else:
                        resolution_date = filed_date
                
                description = fake.text(max_nb_chars=150)
                resolution_notes = fake.text(max_nb_chars=100) if resolution_date else None
                
                cur.execute("""INSERT INTO Disputes 
                               (search_id, dispute_type, status, filed_date, resolution_date, 
                                description, resolution_notes) 
                               VALUES (?, ?, ?, ?, ?, ?, ?)""",
                            (search_id, dispute_type, dispute_status, filed_date, resolution_date,
                             description, resolution_notes))
        
        # Compliance Records
        if fake.random.random() < 0.8:  # 80% have compliance records
            regulation_types = ["FCRA", "EEOC", "State Law", "Company Policy"]
            for reg_type in fake.random_elements(regulation_types, length=fake.random_int(1, 3), unique=True):
                compliance_status = fake.random_element(["Compliant", "Non-Compliant", "Under Review"])
                # Ensure audit date is reasonable
                max_audit_date = min(
                    order_date + datetime.timedelta(days=60),
                    datetime.date.today()
                )
                audit_date = fake.date_between(start_date=order_date, end_date=max_audit_date)
                notes = fake.text(max_nb_chars=100) if compliance_status != "Compliant" else None
                
                cur.execute("""INSERT INTO Compliance_Records 
                               (order_id, regulation_type, compliance_status, audit_date, notes) 
                               VALUES (?, ?, ?, ?, ?)""",
                            (order_id, reg_type, compliance_status, audit_date, notes))


# ================================
# INTELLIGENT VISUALIZATION SYSTEM
# ================================
def analyze_data_for_visualization(df: pd.DataFrame, query_context: str) -> Dict[str, Any]:
    """Analyze dataframe and query context to determine best visualization"""
    if df.empty:
        return {"type": "none", "reason": "No data to visualize"}
    
    cols = df.columns.tolist()
    num_cols = len(cols)
    num_rows = len(df)
    
    # Analyze column types
    numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
    date_cols = []
    categorical_cols = []
    
    for col in cols:
        if df[col].dtype == 'object':
            # Check if it might be a date
            try:
                pd.to_datetime(df[col].iloc[0])
                date_cols.append(col)
            except:
                categorical_cols.append(col)
    
    analysis = {
        "num_cols": num_cols,
        "num_rows": num_rows,
        "numeric_cols": numeric_cols,
        "date_cols": date_cols,
        "categorical_cols": categorical_cols,
        "query_lower": query_context.lower()
    }
    
    return determine_chart_type(df, analysis)

def determine_chart_type(df: pd.DataFrame, analysis: Dict[str, Any]) -> Dict[str, Any]:
    """Determine the best chart type based on data analysis"""
    
    # Time series detection
    if analysis["date_cols"] and analysis["numeric_cols"]:
        if any(word in analysis["query_lower"] for word in ["trend", "over time", "timeline", "daily", "monthly", "weekly"]):
            return {
                "type": "time_series",
                "x": analysis["date_cols"][0],
                "y": analysis["numeric_cols"][0],
                "reason": "Time series data detected with temporal keywords"
            }
    
    # Geographic/map visualization
    if any(word in analysis["query_lower"] for word in ["geography", "state", "region", "location", "county"]):
        if "state" in [col.lower() for col in df.columns] or "geography" in analysis["query_lower"]:
            return {
                "type": "geographic",
                "data": df,
                "reason": "Geographic data detected"
            }
    
    # Distribution analysis
    if len(analysis["numeric_cols"]) == 1 and analysis["num_rows"] > 20:
        if any(word in analysis["query_lower"] for word in ["distribution", "histogram", "frequency"]):
            return {
                "type": "histogram",
                "x": analysis["numeric_cols"][0],
                "reason": "Distribution analysis requested"
            }
    
    # Comparison charts
    if len(analysis["categorical_cols"]) >= 1 and len(analysis["numeric_cols"]) >= 1:
        cat_col = analysis["categorical_cols"][0]
        num_col = analysis["numeric_cols"][0]
        unique_categories = df[cat_col].nunique()
        
        # Pie chart for parts of whole
        if any(word in analysis["query_lower"] for word in ["breakdown", "composition", "percentage", "proportion"]) and unique_categories <= 8:
            return {
                "type": "pie",
                "labels": cat_col,
                "values": num_col,
                "reason": "Composition analysis with manageable categories"
            }
        
        # Bar chart for comparisons
        if unique_categories <= 15:
            return {
                "type": "bar",
                "x": cat_col,
                "y": num_col,
                "reason": "Categorical comparison with numeric values"
            }
        else:
            return {
                "type": "horizontal_bar",
                "x": num_col,
                "y": cat_col,
                "reason": "Many categories - horizontal bar for readability"
            }
    
    # Correlation analysis
    if len(analysis["numeric_cols"]) >= 2:
        if any(word in analysis["query_lower"] for word in ["correlation", "relationship", "vs", "against"]):
            return {
                "type": "scatter",
                "x": analysis["numeric_cols"][0],
                "y": analysis["numeric_cols"][1],
                "reason": "Correlation analysis between numeric variables"
            }
    
    # Multi-metric dashboard
    if len(analysis["numeric_cols"]) > 2:
        return {
            "type": "metrics_grid",
            "data": df,
            "reason": "Multiple metrics - dashboard view"
        }
    
    # Default to table for complex data
    return {
        "type": "table",
        "data": df,
        "reason": "Complex data structure - tabular view recommended"
    }

def create_visualization(df: pd.DataFrame, viz_config: Dict[str, Any]) -> Optional[go.Figure]:
    """Create the appropriate visualization based on configuration"""
    
    if viz_config["type"] == "none" or viz_config["type"] == "table":
        return None
    
    try:
        if viz_config["type"] == "time_series":
            fig = px.line(df, x=viz_config["x"], y=viz_config["y"], 
                         title=f"{viz_config['y']} Over Time",
                         markers=True)
            fig.update_layout(hovermode='x unified')
            
        elif viz_config["type"] == "bar":
            fig = px.bar(df, x=viz_config["x"], y=viz_config["y"],
                        title=f"{viz_config['y']} by {viz_config['x']}")
            
        elif viz_config["type"] == "horizontal_bar":
            fig = px.bar(df, x=viz_config["x"], y=viz_config["y"], 
                        orientation='h',
                        title=f"{viz_config['x']} by {viz_config['y']}")
            
        elif viz_config["type"] == "pie":
            fig = px.pie(df, names=viz_config["labels"], values=viz_config["values"],
                        title=f"Distribution of {viz_config['values']}")
            
        elif viz_config["type"] == "scatter":
            fig = px.scatter(df, x=viz_config["x"], y=viz_config["y"],
                           title=f"{viz_config['y']} vs {viz_config['x']}")
            
        elif viz_config["type"] == "histogram":
            fig = px.histogram(df, x=viz_config["x"], 
                             title=f"Distribution of {viz_config['x']}")
            
        elif viz_config["type"] == "geographic":
            # Simple geographic visualization
            if 'state_name' in df.columns or 'state' in [col.lower() for col in df.columns]:
                state_col = next((col for col in df.columns if 'state' in col.lower()), None)
                value_col = next((col for col in df.columns if df[col].dtype in ['int64', 'float64']), None)
                if state_col and value_col:
                    fig = px.choropleth(df, locations=state_col, 
                                      locationmode="USA-states",
                                      color=value_col,
                                      scope="usa",
                                      title=f"{value_col} by State")
                else:
                    return None
            else:
                return None
                
        elif viz_config["type"] == "metrics_grid":
            # Create a metrics dashboard
            numeric_cols = df.select_dtypes(include=['number']).columns.tolist()
            if len(numeric_cols) >= 2:
                fig = make_subplots(rows=2, cols=2, 
                                  subplot_titles=numeric_cols[:4],
                                  specs=[[{"type": "scatter"}, {"type": "bar"}],
                                        [{"type": "scatter"}, {"type": "bar"}]])
                
                for i, col in enumerate(numeric_cols[:4]):
                    row = (i // 2) + 1
                    col_pos = (i % 2) + 1
                    fig.add_trace(go.Histogram(x=df[col], name=col), 
                                row=row, col=col_pos)
                
                fig.update_layout(title="Metrics Overview", showlegend=False)
            else:
                return None
        else:
            return None
            
        # Common styling
        fig.update_layout(
            template="plotly_white",
            font=dict(size=12),
            title_font_size=16,
            height=400
        )
        
        return fig
        
    except Exception as e:
        st.warning(f"⚠️ Visualization error: {str(e)}")
        return None

# ================================
# ENHANCED LLM → SQL WITH CONTEXT
# ================================
def get_enhanced_schema_info() -> str:
    """Get comprehensive schema information for LLM"""
    return """
    Background Screening Database Schema:
    
    1. Subjects: Core candidate information
       - subject_id (PK), name, dob, ssn_hash, email_hash, phone_hash, current_address, created_date
    
    2. Recruiters: HR personnel managing orders
       - recruiter_id (PK), name, company, department, region, active
    
    3. Geographies: Jurisdictions for searches
       - geography_id (PK), state_code, state_name, county, jurisdiction, court_type
    
    4. Background_Orders: Main screening orders
       - order_id (PK), subject_id (FK), recruiter_id (FK), order_type, status, priority, 
         order_date, requested_completion, actual_completion, total_cost
       - Order Types: 'Standard', 'Enhanced', 'Executive'
       - Status: 'Draft', 'Pending', 'In Progress', 'Completed', 'On Hold'
       - Priority: 'Low', 'Normal', 'High', 'Rush'
    
    5. Background_Searches: Individual search components
       - search_id (PK), order_id (FK), search_type, geography_id (FK), status, 
         start_date, completion_date, result_status, cost, notes
       - Search Types: 'CRIM', 'EMP', 'EDU', 'MVR', 'DHS', 'DRUG', 'CREDIT', 'SSN', 'ADDR', 'REF'
       - Result Status: 'Clear', 'Review Required', 'Red Flag', 'Unable to Complete'
    
    6. Disputes: Candidate disputes of results
       - dispute_id (PK), search_id (FK), dispute_type, status, filed_date, resolution_date, 
         description, resolution_notes
       - Types: 'Inaccuracy', 'Incomplete', 'Not Mine', 'Outdated'
       - Status: 'Open', 'Under Review', 'Resolved', 'Rejected'
    
    7. Compliance_Records: Regulatory compliance tracking
       - compliance_id (PK), order_id (FK), regulation_type, compliance_status, audit_date, notes
       - Regulation Types: 'FCRA', 'EEOC', 'State Law', 'Company Policy'
       - Status: 'Compliant', 'Non-Compliant', 'Under Review'
    """

def generate_enhanced_sql(question: str, context: Dict[str, Any] = None) -> str:
    """Generate SQL with enhanced context awareness"""
    
    schema_info = get_enhanced_schema_info()
    
    # Build context-aware prompt
    context_prompt = ""
    if context and context.get('last_table'):
        context_prompt = f"\nPrevious query context: The user was looking at {context['last_table']} data. "
    
    # Add follow-up query detection
    follow_up_indicators = ["break that down", "show me more", "drill down", "by recruiter", "by state", "by type"]
    is_follow_up = any(indicator in question.lower() for indicator in follow_up_indicators)
    
    if is_follow_up and context:
        context_prompt += "This appears to be a follow-up query. "
    
    prompt = f"""
    You are an expert SQL assistant for a background screening database. 
    Convert the following question into a SQL query for SQLite.
    
    IMPORTANT RULES:
    1. ONLY return the SQL query, no explanations or markdown
    2. Use appropriate JOINs to get meaningful data
    3. Include relevant columns that provide business context
    4. Use aliases for readability
    5. Consider aggregation for summary questions
    6. For time-based queries, use appropriate date functions
    7. Limit results to reasonable numbers (use LIMIT)
    
    {schema_info}
    
    {context_prompt}
    
    Question: {question}
    
    SQL Query:
    """

    try:
        response = client.chat.completions.create(
            model="llama-3.1-8b-instant",  # Updated to faster instant model
            messages=[{"role": "user", "content": prompt}],
            temperature=0.1,
            max_tokens=500
        )
        
        sql = response.choices[0].message.content.strip()
        
        # Clean up the SQL
        sql = sql.replace("```sql", "").replace("```", "").strip()
        
        return sql
        
    except Exception as e:
        st.error(f"❌ Error generating SQL: {str(e)}")
        return ""

def provide_knowledge_assistance(question: str) -> Optional[str]:
    """Check if question is asking for industry term explanation"""
    question_lower = question.lower()
    
    for term, info in INDUSTRY_KNOWLEDGE.items():
        if term.lower() in question_lower or any(alias in question_lower for alias in [term.lower()]):
            return f"**{term}**: {info['definition']}\n\n*Context*: {info['context']}"
    
    # Check for general knowledge questions
    knowledge_indicators = ["what is", "define", "explain", "meaning of", "stands for"]
    if any(indicator in question_lower for indicator in knowledge_indicators):
        # Try to extract the term
        for term in INDUSTRY_KNOWLEDGE.keys():
            if term.lower() in question_lower:
                info = INDUSTRY_KNOWLEDGE[term]
                return f"**{term}**: {info['definition']}\n\n*Context*: {info['context']}"
    
    return None


# ================================
# SQL EXECUTION WITH SAFETY
# ================================
def execute_sql_safely(sql: str) -> pd.DataFrame:
    """Execute SQL with safety checks and error handling"""
    
    # Basic SQL injection prevention
    dangerous_keywords = ['drop', 'delete', 'insert', 'update', 'alter', 'create', 'truncate']
    sql_lower = sql.lower()
    
    for keyword in dangerous_keywords:
        if keyword in sql_lower and 'select' in sql_lower:
            if sql_lower.find(keyword) < sql_lower.find('select'):
                st.error("❌ Potentially dangerous SQL operation detected. Only SELECT queries are allowed.")
                return pd.DataFrame()
    
    # Use timeout and proper connection handling
    conn = sqlite3.connect(DB_FILE, timeout=30.0)
    conn.execute("PRAGMA journal_mode=WAL;")
    
    try:
        df = pd.read_sql(sql, conn)
        
        # Apply privacy controls
        if not df.empty:
            for column in df.columns:
                if column.endswith('_hash') or 'ssn' in column.lower() or 'email' in column.lower():
                    df[column] = '[REDACTED]'
        
        return df
        
    except Exception as e:
        st.error(f"❌ SQL Execution Error: {str(e)}")
        return pd.DataFrame()
    finally:
        conn.close()

# ================================
# CONTEXT MANAGEMENT
# ================================
def update_conversation_context(query: str, df: pd.DataFrame, sql: str):
    """Update conversation context for follow-up queries"""
    context = {
        'query': query,
        'timestamp': datetime.datetime.now(),
        'row_count': len(df),
        'columns': df.columns.tolist() if not df.empty else [],
        'sql': sql
    }
    
    # Determine main table from SQL
    sql_lower = sql.lower()
    main_tables = []
    for table in ['subjects', 'background_orders', 'background_searches', 'recruiters', 'geographies', 'disputes', 'compliance_records']:
        if table in sql_lower:
            main_tables.append(table)
    
    if main_tables:
        context['last_table'] = main_tables[0]
    
    st.session_state.conversation_history.append(context)
    st.session_state.last_query_context = context
    
    # Keep only last 5 conversations for memory management
    if len(st.session_state.conversation_history) > 5:
        st.session_state.conversation_history = st.session_state.conversation_history[-5:]

# ================================
# MAIN APPLICATION INTERFACE
# ================================
def main():
    """Main application interface"""
    
    # Initialize database
    init_enhanced_db()
    
    # Sidebar with features
    with st.sidebar:
        st.header("🔧 Features")
        
        st.markdown("""
        **🗣️ Natural Language Queries**
        Ask questions in plain English
        
        **📊 Smart Visualizations**
        Auto-selected charts based on your data
        
        **📚 Industry Knowledge**
        Get explanations of background screening terms
        
        **🔄 Context Retention**
        Follow-up queries remember your context
        
        **🛡️ Privacy & Compliance**
        Automatic data protection and filtering
        """)
        
        st.markdown("---")
        
        st.header("💡 Example Queries")
        example_queries = [
            "Show me disputes in the last 30 days by geography",
            "What orders are currently in progress?",
            "Break down search types by completion status",
            "Show me high priority orders by recruiter",
            "What is the average cost by order type?",
            "Which states have the most criminal searches?",
            "Show compliance status breakdown",
            "What is DHS?",
            "Orders completed this month by company"
        ]
        
        for query in example_queries:
            if st.button(query, key=f"example_{hash(query)}", use_container_width=True):
                st.session_state.example_query = query
    
    # Main interface
    col1, col2 = st.columns([3, 1])
    
    with col1:
        # Query input
        query_input = st.text_input(
            "💬 Ask a question about background screening data:",
            value=st.session_state.get('example_query', ''),
            placeholder="e.g., 'Show me disputes in the last 30 days by geography'"
        )
        
        # Clear the example query after use
        if 'example_query' in st.session_state:
            del st.session_state.example_query
    
    with col2:
        st.markdown("<br>", unsafe_allow_html=True)  # Alignment spacing
        if st.button("🔍 Analyze", type="primary", use_container_width=True):
            if query_input:
                process_query(query_input)
    
    # Process query on enter
    if query_input and query_input != st.session_state.get('last_processed_query', ''):
        process_query(query_input)
        st.session_state.last_processed_query = query_input
    
    # Show conversation history
    if st.session_state.conversation_history:
        with st.expander("📝 Recent Queries", expanded=False):
            for i, context in enumerate(reversed(st.session_state.conversation_history[-3:])):
                st.markdown(f"**{i+1}.** {context['query']} *({context['row_count']} rows)*")

def process_query(query: str):
    """Process a user query end-to-end"""
    
    with st.spinner("🤔 Analyzing your question..."):
        
        # Check for knowledge base queries first
        knowledge_response = provide_knowledge_assistance(query)
        if knowledge_response:
            st.markdown('<div class="knowledge-card">', unsafe_allow_html=True)
            st.markdown("### 📚 Industry Knowledge")
            st.markdown(knowledge_response)
            st.markdown('</div>', unsafe_allow_html=True)
            return
        
        # Generate SQL
        sql = generate_enhanced_sql(query, st.session_state.last_query_context)
        
        if not sql:
            st.error("❌ Could not generate SQL query. Please try rephrasing your question.")
            return
        
        # Show generated SQL
        with st.expander("🔍 Generated SQL Query", expanded=False):
            st.code(sql, language="sql")
        
        # Execute SQL
        df = execute_sql_safely(sql)
        
        if df.empty:
            st.warning("⚠️ No data found for your query. Try adjusting your question.")
            return
        
        # Update context
        update_conversation_context(query, df, sql)
        
        # Display results
        st.subheader(f"📊 Results for: *{query}*")
        
        # Show key metrics
        col1, col2, col3 = st.columns(3)
        with col1:
            st.metric("📝 Rows Found", len(df))
        with col2:
            st.metric("📋 Columns", len(df.columns))
        with col3:
            if any(col for col in df.columns if df[col].dtype in ['int64', 'float64']):
                numeric_col = next(col for col in df.columns if df[col].dtype in ['int64', 'float64'])
                if df[numeric_col].sum() > 0:
                    st.metric("💰 Total Value", f"${df[numeric_col].sum():,.2f}" if 'cost' in numeric_col.lower() else f"{df[numeric_col].sum():,}")
        
        # Smart visualization
        viz_config = analyze_data_for_visualization(df, query)
        
        if viz_config["type"] != "none" and viz_config["type"] != "table":
            chart = create_visualization(df, viz_config)
            if chart:
                st.plotly_chart(chart, use_container_width=True)
                st.caption(f"📈 Chart Type: {viz_config['type'].title()} - {viz_config['reason']}")
        
        # Data table
        st.subheader("📋 Data Table")
        
        # Enhanced table display
        if len(df) > 100:
            st.info(f"📊 Showing first 100 rows of {len(df)} total results")
            display_df = df.head(100)
        else:
            display_df = df
        
        # Apply styling for better readability
        if not display_df.empty:
            st.dataframe(
                display_df,
                use_container_width=True,
                height=min(400, (len(display_df) + 1) * 35)
            )
        
        # Download option
        if not df.empty:
            csv = df.to_csv(index=False)
            st.download_button(
                label="📥 Download as CSV",
                data=csv,
                file_name=f"background_screening_data_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                mime="text/csv"
            )

# ================================
# RUN APPLICATION
# ================================
if __name__ == "__main__":
    main()
