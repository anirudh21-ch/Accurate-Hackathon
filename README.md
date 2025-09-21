# 🔍 Accurate Background Intelligence Platform

*"Precision in Every Search"*

A sophisticated AI-powered background verification analysis platform that transforms natural language queries into intelligent SQL operations with beautiful visualizations and actionable insights.

## 🌟 Features

### 🧠 **Intelligent Query Processing**
- **Natural Language to SQL**: Convert plain English questions into precise SQL queries
- **Automatic Retry Mechanism**: Smart error detection and automatic query correction (up to 3 attempts)
- **Schema-Aware**: Understands your database structure for accurate query generation

### 📊 **Advanced Analytics**
- **Smart Visualizations**: Automatic chart type selection based on data patterns
- **Data Insights Generation**: AI-powered analysis with key findings and recommendations
- **Interactive Dashboards**: Professional UI with real-time data exploration

### 🎨 **Professional Interface**
- **Modern Design**: Clean, responsive interface with gradient cards and animations
- **Intelligence Hub**: Dedicated insights panel with beautiful styling
- **Performance Tracking**: Query success rates and retry statistics
- **Export Capabilities**: Download results in CSV format

## 📁 Project Structure

```
accurate/
├── app_ui.py              # 🎯 Main application (Professional UI version)
├── app_loop.py            # 🔄 Version with enhanced retry mechanism
├── app_new.py             # ✅ Basic working version
├── app_enhanced.py        # 📈 Enhanced features version
├── data.db                # 🗄️ SQLite database with background verification data
├── DataSet_Hackathon.xlsx # 📊 Original dataset
├── requirements.txt       # 📦 Python dependencies
├── schema_info.txt        # 📋 Database schema information
├── .streamlit/
│   └── secrets.toml       # 🔐 API keys and configuration
└── README.md              # 📖 This file
```

## 🚀 Quick Start

### Prerequisites

- **Python 3.9+** installed on your system
- **Git** (for cloning the repository)
- **Groq API Key** (for AI-powered SQL generation)

### 1. Clone the Repository

```bash
git clone https://github.com/anirudh21-ch/Accurate-Hackathon.git
cd accurate
```

### 2. Set Up Virtual Environment (Recommended)

```bash
# Create virtual environment
python -m venv venv

# Activate virtual environment
# On Windows:
venv\Scripts\activate
# On macOS/Linux:
source venv/bin/activate
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure API Keys

Create or update `.streamlit/secrets.toml`:

```toml
groq_api_key = "your_groq_api_key_here"
```

**🔗 Get Your Groq API Key:**
1. Visit [Groq Console](https://console.groq.com/)
2. Sign up/Login
3. Navigate to API Keys section
4. Create a new API key
5. Copy and paste it into `secrets.toml`

### 5. Run the Application

```bash
# Professional UI version (Recommended)
streamlit run app_ui.py --server.port 8511

# Or try other versions:
streamlit run app_loop.py --server.port 8506  # Enhanced retry version
streamlit run app_new.py --server.port 8505   # Basic version
```

### 6. Access the Application

Open your browser and navigate to:
- **Main App**: http://localhost:8511
- **Alternative ports**: http://localhost:8506 or http://localhost:8505

## 🎯 How to Use

### 1. **Natural Language Queries**
Simply type your questions in plain English:

```
"Show me all companies in California"
"Find subjects with verification failures"
"What are the top 5 states by search volume?"
"Show me recent background checks"
"Which companies have the most searches?"
```

### 2. **Automatic Processing**
- The AI converts your question to SQL
- Executes the query against the database
- Automatically retries if there are errors
- Generates insights and visualizations

### 3. **View Results**
- **Data Analysis Results**: Clean data tables with summaries
- **Intelligence Hub**: Key findings and smart recommendations
- **Visualizations**: Automatic charts based on data patterns
- **Export Options**: Download results as CSV files

## 📊 Database Schema

The platform works with a comprehensive background verification database containing:

### Tables:
- **🔍 search_table** (892 records): Search activities and verification requests
- **👤 subject_table** (114 records): Individual subject profiles and information
- **🏢 company_table** (66 records): Company details and organizational data
- **📍 address_table**: Address information and locations
- **📧 email_table**: Email verification records
- **📱 phone_table**: Phone number verification data
- **🆔 ssn_table**: SSN verification records

### Key Fields:
- Subject identifiers and personal information
- Company details and verification status
- Geographic data (states, addresses)
- Verification outcomes and timestamps
- Search patterns and activities

## 🔧 Available Versions

### 🎨 **app_ui.py** (Recommended)
- **Professional Interface**: Beautiful UI with gradient cards and animations
- **Intelligence Hub**: Dedicated insights panel with AI-generated findings
- **Enhanced Styling**: Modern design with hover effects and transitions
- **Performance Tracking**: Query statistics and success rates

### 🔄 **app_loop.py**
- **Enhanced Retry Logic**: Up to 3 automatic retry attempts
- **Error Detection**: Smart SQL error identification and correction
- **Validation Features**: Comprehensive query validation
- **Statistics Tracking**: Detailed retry and success metrics

### ✅ **app_new.py**
- **Stable Baseline**: Reliable basic functionality
- **Corrected Prompts**: Fixed table name casing issues
- **Simple Interface**: Clean, straightforward UI
- **Core Features**: Essential query and display capabilities

## 🛠️ Troubleshooting

### Common Issues:

**1. Port Already in Use**
```bash
# Try different ports
streamlit run app_ui.py --server.port 8512
```

**2. Missing API Key**
```bash
# Check secrets.toml file exists and contains valid Groq API key
cat .streamlit/secrets.toml
```

**3. Package Installation Issues**
```bash
# Upgrade pip and reinstall
pip install --upgrade pip
pip install -r requirements.txt --force-reinstall
```

**4. Database Connection Issues**
```bash
# Verify data.db file exists in project directory
ls -la data.db
```

**5. Virtual Environment Issues**
```bash
# Deactivate and recreate virtual environment
deactivate
rm -rf venv
python -m venv venv
venv\Scripts\activate  # Windows
pip install -r requirements.txt
```

## 📈 Performance Tips

### For Best Results:

1. **Use Specific Queries**: More specific questions yield better SQL generation
2. **Include Context**: Mention table names or fields when known
3. **Check Retry Stats**: Monitor the performance metrics in the UI
4. **Export Large Results**: Use CSV export for datasets > 100 rows
5. **Clear Cache**: Restart app if experiencing persistent issues

## 🤝 Contributing

### Development Setup:

1. Fork the repository
2. Create a feature branch: `git checkout -b feature-name`
3. Make your changes
4. Test thoroughly with different query types
5. Commit your changes: `git commit -m "Add feature"`
6. Push to the branch: `git push origin feature-name`
7. Submit a pull request

### Code Style:
- Follow PEP 8 for Python code
- Use descriptive variable names
- Add comments for complex logic
- Test with various query patterns

## 📞 Support

### Getting Help:

- **Issues**: Report bugs or request features via GitHub Issues
- **Documentation**: Check this README and inline code comments
- **API Documentation**: Visit [Groq Documentation](https://console.groq.com/docs)
- **Streamlit Docs**: [Streamlit Documentation](https://docs.streamlit.io)

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- **Groq AI** for powerful language model API
- **Streamlit** for the excellent web framework
- **Plotly** for interactive visualizations
- **Pandas** for data manipulation capabilities

---

**🚀 Ready to explore your background verification data with AI-powered intelligence!**

*For the latest updates and features, check the `ui` branch on GitHub.*