import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
import seaborn as sns
import toml
import os
from pathlib import Path
import snowflake.connector
import requests
from generate_jwt import JWTGenerator
from typing import List, Dict, Any
import plotly.express as px
import plotly.graph_objects as go
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

# Page configuration
st.set_page_config(
    page_title="Cortex Analyst - Text to SQL",
    page_icon="❄️",
    layout="wide"
)

# Initialize session state
if 'connection' not in st.session_state:
    st.session_state.connection = None
if 'semantic_models' not in st.session_state:
    # Load default semantic models from environment variable if specified
    default_models = os.getenv('DEFAULT_SEMANTIC_MODELS', '')
    if default_models:
        st.session_state.semantic_models = [m.strip() for m in default_models.split(',') if m.strip()]
    else:
        st.session_state.semantic_models = []
if 'chat_history' not in st.session_state:
    st.session_state.chat_history = []

def load_snowflake_config():
    """Load Snowflake configuration from config.toml using environment variables"""
    # Get connection name from environment variable or use default
    connection_name = os.getenv('SNOWFLAKE_CONNECTION_NAME', 'default')
    
    # Get config path from environment variable or use default
    config_path_str = os.getenv('SNOWFLAKE_CONFIG_PATH', '~/.snowflake/config.toml')
    config_path = Path(os.path.expanduser(config_path_str))
    
    if not config_path.exists():
        st.error(f"Configuration file not found at {config_path}")
        st.info(f"Please create {config_path} with your Snowflake connection details.")
        st.info(f"Looking for connection: `{connection_name}`")
        return None
    
    try:
        config = toml.load(config_path)
        
        # Try to find the connection in different formats
        if connection_name in config:
            return config[connection_name]
        elif 'connections' in config and connection_name in config['connections']:
            return config['connections'][connection_name]
        else:
            st.error(f"Connection '{connection_name}' not found in config.toml")
            st.info(f"""
            **Available options:**
            1. Add a `[{connection_name}]` or `[connections.{connection_name}]` section to your config file
            2. Set `SNOWFLAKE_CONNECTION_NAME` environment variable to match an existing connection
            
            Current config path: `{config_path}`
            Looking for connection: `{connection_name}`
            """)
            return None
    except Exception as e:
        st.error(f"Error loading config: {str(e)}")
        return None

def get_snowflake_connection(config):
    """Create Snowflake connection using config.toml settings"""
    try:
        # Build base connection parameters
        # Support both uppercase and lowercase key names
        conn_params = {
            'user': config.get('user') or config.get('USER'),
            'account': config.get('account') or config.get('ACCOUNT'),
            'warehouse': config.get('warehouse') or config.get('WAREHOUSE'),
            'database': config.get('database') or config.get('DATABASE'),
            'schema': config.get('schema') or config.get('SCHEMA'),
            'role': config.get('role') or config.get('ROLE')
        }
        
        # Handle different authentication methods
        # Support both 'private_key_file' (Snowflake standard) and 'private_key_path' (common alias)
        private_key_config = config.get('private_key_file') or config.get('private_key_path')
        
        if private_key_config:
            # JWT Key Pair Authentication
            private_key_path = os.path.expanduser(private_key_config)
            
            # Validate that the private key file exists
            if not os.path.exists(private_key_path):
                st.error(f"❌ Private key file not found: `{private_key_path}`")
                st.info(f"Configured path: `{private_key_config}`")
                st.info("""
                **Please check:**
                1. The file path in your `~/.snowflake/config.toml` is correct
                2. The private key file exists at that location
                3. You have read permissions for the file
                
                Example: `private_key_file = "/path/to/your/rsa_key.p8"`
                """)
                return None
            
            # Force JWT authentication and use the private key
            conn_params['authenticator'] = 'SNOWFLAKE_JWT'
            conn_params['private_key_file'] = private_key_path
            # Explicitly remove password to avoid conflicts
            if 'password' in conn_params:
                del conn_params['password']
                
        elif 'authenticator' in config:
            # Use specified authenticator from config
            authenticator = config.get('authenticator')
            
            # Handle case-insensitive authenticator values
            if authenticator and authenticator.upper() == 'SNOWFLAKE_JWT':
                st.error("❌ JWT authenticator specified but no private_key_file found in config")
                st.info("Please add `private_key_file` to your connection configuration")
                return None
            
            conn_params['authenticator'] = authenticator
            # Some authenticators may need password (e.g., username_password_mfa)
            if 'password' in config and authenticator.lower() not in ['externalbrowser', 'oauth']:
                conn_params['password'] = config['password']
                
        elif 'password' in config:
            # Standard password authentication
            conn_params['password'] = config['password']
        else:
            st.error("No authentication method found in config. Please specify one of: private_key_file, authenticator, or password")
            return None
        
        conn = snowflake.connector.connect(**conn_params)
        return conn
    except Exception as e:
        st.error(f"Connection error: {str(e)}")
        return None

def query_cortex_analyst(prompt: str, semantic_models: List[str], config: dict) -> Dict[str, Any]:
    """Query Snowflake Cortex Analyst API"""
    
    # Build endpoint URL
    # Support both uppercase and lowercase
    account = config.get('account') or config.get('ACCOUNT')
    # Remove region/cloud info if present
    if '.' in account:
        account_id = account.split('.')[0]
    else:
        account_id = account
    
    # Construct the Cortex Analyst endpoint
    endpoint = f"https://{account}.snowflakecomputing.com/api/v2/cortex/analyst/message"
    
    # Generate JWT if using key pair authentication
    # Support both 'private_key_file' (Snowflake standard) and 'private_key_path' (common alias)
    private_key_config = config.get('private_key_file') or config.get('private_key_path')
    
    if private_key_config:
        private_key_path = os.path.expanduser(private_key_config)
        
        # Validate that the private key file exists
        if not os.path.exists(private_key_path):
            st.error(f"❌ Private key file not found: `{private_key_path}`")
            st.info(f"Configured path in config: `{private_key_config}`")
            st.info("""
            **To fix this:**
            1. Check your `~/.snowflake/config.toml` has the correct path
            2. Ensure the private key file exists
            3. Verify you have read permissions
            
            Generate a new key pair if needed:
            ```bash
            openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.ssh/snowflake_rsa_key.p8 -nocrypt
            ```
            """)
            return None
        
        try:
            # Get account and user (support both cases)
            account = config.get('account') or config.get('ACCOUNT')
            user = config.get('user') or config.get('USER')
            
            jwt_token = JWTGenerator(
                account=account,
                user=user,
                private_key_file_path=private_key_path
            ).get_token()
        except Exception as e:
            st.error(f"❌ Failed to generate JWT token: {str(e)}")
            st.info("""
            **Common issues:**
            - Private key file is encrypted (passphrase protected)
            - Private key format is incorrect
            - Private key file is corrupted
            
            Try generating a new unencrypted key pair:
            ```bash
            openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.ssh/snowflake_rsa_key.p8 -nocrypt
            ```
            """)
            return None
        
        request_headers = {
            "X-Snowflake-Authorization-Token-Type": "KEYPAIR_JWT",
            "Content-Type": "application/json",
            "Accept": "application/json",
            "Authorization": f"Bearer {jwt_token}",
        }
    else:
        connection_name = os.getenv('SNOWFLAKE_CONNECTION_NAME', 'default')
        st.error("⚠️ Cortex Analyst API requires JWT key pair authentication")
        st.info("""
        While your connection uses `{}`, the Cortex Analyst API specifically requires JWT authentication.
        
        Please add to your config.toml connection:
        ```toml
        [connections.{}]
        authenticator = "SNOWFLAKE_JWT"
        private_key_file = "/path/to/your/rsa_key.p8"
        ```
        
        You can keep your current authenticator for SQL execution.
        """.format(config.get('authenticator', 'password authentication'), connection_name))
        return None
    
    # Build semantic models list
    semantic_model_refs = [{"semantic_model_file": model} for model in semantic_models]
    
    request_body = {
        "messages": [{"role": "user", "content": [{"type": "text", "text": prompt}]}],
        "semantic_models": semantic_model_refs
    }
    
    try:
        response = requests.post(url=endpoint, headers=request_headers, json=request_body)
        
        if response.status_code == 401:
            # Regenerate JWT and retry
            jwt_token = JWTGenerator(
                account=config['account'],
                user=config['user'],
                private_key_file_path=private_key_path
            ).get_token()
            request_headers["Authorization"] = f"Bearer {jwt_token}"
            response = requests.post(url=endpoint, headers=request_headers, json=request_body)
        
        request_id = response.headers.get("X-Snowflake-Request-Id")
        if response.status_code == 200:
            return {**response.json(), "request_id": request_id}
        else:
            st.error(f"Failed request (id: {request_id}) with status {response.status_code}: {response.text}")
            return None
    except Exception as e:
        st.error(f"Error querying Cortex Analyst: {str(e)}")
        return None

def create_visualization(df: pd.DataFrame, chart_type: str = "auto"):
    """Create visualization from dataframe"""
    if df is None or df.empty:
        return None
    
    # Determine best chart type
    num_cols = df.select_dtypes(include=['number']).columns.tolist()
    cat_cols = df.select_dtypes(include=['object', 'string']).columns.tolist()
    
    if chart_type == "auto":
        if len(num_cols) >= 2 and len(cat_cols) == 0:
            chart_type = "scatter"
        elif len(num_cols) >= 1 and len(cat_cols) >= 1:
            chart_type = "bar"
        elif len(num_cols) == 1:
            chart_type = "histogram"
        else:
            chart_type = "table"
    
    try:
        if chart_type == "bar" and len(num_cols) >= 1 and len(cat_cols) >= 1:
            fig = px.bar(df, x=cat_cols[0], y=num_cols[0], title=f"{num_cols[0]} by {cat_cols[0]}")
            return fig
        
        elif chart_type == "line" and len(num_cols) >= 1:
            x_col = df.columns[0]
            y_cols = num_cols
            fig = px.line(df, x=x_col, y=y_cols, title="Line Chart")
            return fig
        
        elif chart_type == "scatter" and len(num_cols) >= 2:
            fig = px.scatter(df, x=num_cols[0], y=num_cols[1], title=f"{num_cols[1]} vs {num_cols[0]}")
            return fig
        
        elif chart_type == "pie" and len(num_cols) >= 1 and len(cat_cols) >= 1:
            fig = px.pie(df, values=num_cols[0], names=cat_cols[0], title=f"{num_cols[0]} Distribution")
            return fig
        
        elif chart_type == "histogram" and len(num_cols) >= 1:
            fig = px.histogram(df, x=num_cols[0], title=f"Distribution of {num_cols[0]}")
            return fig
        
        return None
    except Exception as e:
        st.warning(f"Could not create visualization: {str(e)}")
        return None

def display_analyst_response(response: Dict[str, Any], conn):
    """Display Cortex Analyst response with SQL, results, and visualizations"""
    if not response or 'message' not in response:
        return
    
    content = response['message']['content']
    
    for item in content:
        if item['type'] == 'text':
            st.markdown(item['text'])
        
        elif item['type'] == 'sql':
            st.subheader("Generated SQL")
            st.code(item['statement'], language='sql')
            
            # Execute SQL and display results
            try:
                with st.spinner('Executing query...'):
                    df = pd.read_sql(item['statement'], conn)
                
                st.subheader("Query Results")
                st.dataframe(df, use_container_width=True)
                
                # Download button for CSV
                csv = df.to_csv(index=False)
                st.download_button(
                    label="Download as CSV",
                    data=csv,
                    file_name="query_results.csv",
                    mime="text/csv"
                )
                
                # Create visualizations if data is suitable
                if len(df) > 0 and len(df.columns) > 1:
                    st.subheader("Visualization")
                    
                    # Let user choose chart type
                    col1, col2 = st.columns([3, 1])
                    with col2:
                        chart_type = st.selectbox(
                            "Chart Type",
                            ["auto", "bar", "line", "scatter", "pie", "histogram"],
                            key=f"chart_{item['statement'][:20]}"
                        )
                    
                    fig = create_visualization(df, chart_type)
                    if fig:
                        st.plotly_chart(fig, use_container_width=True)
                    
            except Exception as e:
                st.error(f"Error executing SQL: {str(e)}")
        
        elif item['type'] == 'suggestions':
            st.subheader("Suggested Questions")
            for suggestion in item['suggestions']:
                if st.button(suggestion, key=f"suggestion_{suggestion[:30]}"):
                    st.session_state.selected_suggestion = suggestion
                    st.rerun()

# Main UI
st.title("❄️ Snowflake Cortex Analyst - Text to SQL")
st.markdown("Query your data using natural language powered by Cortex Analyst")

# Sidebar for configuration
with st.sidebar:
    st.header("Configuration")
    
    # Load config
    config = load_snowflake_config()
    
    if config:
        # Support both uppercase and lowercase
        user = config.get('user') or config.get('USER')
        account = config.get('account') or config.get('ACCOUNT')
        
        st.success(f"✓ Connected as: {user}")
        st.info(f"Account: {account}")
        
        # Show connection details
        with st.expander("Connection Details"):
            st.json({
                "user": user,
                "account": account,
                "warehouse": config.get('warehouse') or config.get('WAREHOUSE'),
                "database": config.get('database') or config.get('DATABASE'),
                "schema": config.get('schema') or config.get('SCHEMA'),
                "role": config.get('role') or config.get('ROLE'),
                "authenticator": config.get('authenticator'),
                "private_key_configured": bool(config.get('private_key_file') or config.get('private_key_path'))
            })
        
        # Initialize connection
        if st.session_state.connection is None:
            with st.spinner("Connecting to Snowflake..."):
                st.session_state.connection = get_snowflake_connection(config)
        
        st.divider()
        
        # Semantic model configuration
        st.header("Semantic Models")
        st.markdown("Provide the fully qualified path(s) to your semantic model(s) in Snowflake.")
        st.markdown("Format: `@DATABASE.SCHEMA.STAGE/model.yaml`")
        
        # Add semantic model
        with st.form("add_semantic_model"):
            semantic_model_path = st.text_input(
                "Semantic Model Path",
                placeholder="@MY_DB.MY_SCHEMA.MY_STAGE/semantic_model.yaml",
                help="Enter the full path to your semantic model file in Snowflake"
            )
            submitted = st.form_submit_button("Add Model")
            
            if submitted and semantic_model_path:
                if semantic_model_path not in st.session_state.semantic_models:
                    st.session_state.semantic_models.append(semantic_model_path)
                    st.success(f"Added: {semantic_model_path}")
                    st.rerun()
        
        # Display current semantic models
        if st.session_state.semantic_models:
            st.subheader("Active Models")
            for idx, model in enumerate(st.session_state.semantic_models):
                col1, col2 = st.columns([4, 1])
                with col1:
                    st.text(model)
                with col2:
                    if st.button("🗑️", key=f"remove_{idx}"):
                        st.session_state.semantic_models.pop(idx)
                        st.rerun()
        
        st.divider()
        
        # Clear chat history
        if st.button("Clear Chat History", use_container_width=True):
            st.session_state.chat_history = []
            st.rerun()
    
    else:
        st.error("Unable to load Snowflake configuration")
        st.markdown("""
        ### Setup Instructions
        
        1. Create `~/.snowflake/config.toml` file
        2. Add your connection details:
        
        ```toml
        [default]
        account = "your-account"
        user = "your-username"
        private_key_path = "~/.ssh/snowflake_rsa_key.p8"
        warehouse = "your-warehouse"
        database = "your-database"
        schema = "your-schema"
        role = "your-role"
        ```
        """)

# Main content area
if config and st.session_state.connection:
    
    if not st.session_state.semantic_models:
        st.warning("⚠️ Please add at least one semantic model in the sidebar to start querying.")
    else:
        # Chat interface
        st.header("Ask Questions")
        
        # Display chat history
        for chat in st.session_state.chat_history:
            with st.chat_message("user"):
                st.write(chat['question'])
            with st.chat_message("assistant"):
                display_analyst_response(chat['response'], st.session_state.connection)
        
        # Check if there's a selected suggestion
        if 'selected_suggestion' in st.session_state:
            question = st.session_state.selected_suggestion
            del st.session_state.selected_suggestion
        else:
            # Question input
            question = st.chat_input("Ask a question about your data...")
        
        if question:
            # Add user message to chat
            with st.chat_message("user"):
                st.write(question)
            
            # Query Cortex Analyst
            with st.chat_message("assistant"):
                with st.spinner("Thinking..."):
                    response = query_cortex_analyst(
                        prompt=question,
                        semantic_models=st.session_state.semantic_models,
                        config=config
                    )
                
                if response:
                    display_analyst_response(response, st.session_state.connection)
                    
                    # Add to chat history
                    st.session_state.chat_history.append({
                        'question': question,
                        'response': response
                    })

else:
    st.info("Please configure your Snowflake connection using ~/.snowflake/config.toml")

