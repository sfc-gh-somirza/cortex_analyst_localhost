# Snowflake Cortex Analyst - Streamlit App

A localhost Streamlit application that uses the Snowflake Cortex Analyst API to perform natural language to SQL conversion and generate visualizations from query results.

## Features

- 🔐 **Secure JWT Authentication** - Uses key pair authentication via `~/.snowflake/config.toml`
- 💬 **Natural Language Queries** - Ask questions in plain English about your data
- 📊 **Auto Visualization** - Automatically generates appropriate charts (bar, line, scatter, pie, histogram)
- 🎨 **Interactive Charts** - Powered by Plotly for interactive data exploration
- 📥 **Export Results** - Download query results as CSV
- 🔄 **Chat History** - Keep track of your conversation with the assistant
- 🎯 **Multi-Model Support** - Query across multiple semantic models
- 🌍 **Environment-Based Config** - Easy configuration via environment variables

## Prerequisites

- **Python 3.8+**
- **Snowflake Account** with Cortex Analyst enabled
- **Key Pair Authentication** set up for your Snowflake user
- **Semantic Model(s)** uploaded to a Snowflake stage

## Installation

### 1. Clone or download this repository

```bash
cd /path/to/sfguide-snowflake-cortex-analyst-slack-app
```

### 2. Install dependencies

```bash
pip install -r requirements_streamlit.txt
```

### 3. Set up Key Pair Authentication (if not already done)

Generate a key pair for Snowflake authentication:

```bash
# Generate private key (unencrypted - no passphrase)
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.ssh/snowflake_rsa_key.p8 -nocrypt

# Generate public key
openssl rsa -in ~/.ssh/snowflake_rsa_key.p8 -pubout -out ~/.ssh/snowflake_rsa_key.pub

# Get the public key (copy this output)
cat ~/.ssh/snowflake_rsa_key.pub | grep -v "PUBLIC KEY" | tr -d '\n'
echo ""
```

Register the public key in Snowflake:

```sql
ALTER USER your_username SET RSA_PUBLIC_KEY='<paste_your_public_key_here>';
```

## Configuration

### Step 1: Create Environment Configuration

Copy the example environment file and customize it:

```bash
cp .env.example .env
nano .env  # or use your preferred editor
```

Edit `.env` with your settings:

```bash
# Required: Connection name from your config.toml
SNOWFLAKE_CONNECTION_NAME=default

# Optional: Override config file location
# SNOWFLAKE_CONFIG_PATH=~/.snowflake/config.toml

# Optional: Pre-load semantic models (comma-separated, no spaces)
# DEFAULT_SEMANTIC_MODELS=@DB.SCHEMA.STAGE/model1.yaml,@DB.SCHEMA.STAGE/model2.yaml
```

### Step 2: Create Snowflake Configuration

Create or update `~/.snowflake/config.toml`:

```bash
mkdir -p ~/.snowflake
cp config.toml.example ~/.snowflake/config.toml
nano ~/.snowflake/config.toml
```

Configure your connection (must match `SNOWFLAKE_CONNECTION_NAME` in `.env`):

```toml
[connections.default]  # or use your connection name
account = "your-account-identifier"
user = "your-username"
authenticator = "SNOWFLAKE_JWT"
private_key_file = "/path/to/your/rsa_key.p8"
warehouse = "your-warehouse"
database = "your-database"
schema = "your-schema"
role = "your-role"
```

**Note:** Both uppercase and lowercase field names are supported (e.g., `DATABASE` or `database`).

### Step 3: Upload Semantic Models to Snowflake

Create a stage and upload your semantic model YAML files:

```sql
-- Create a stage for semantic models
CREATE STAGE IF NOT EXISTS your_database.your_schema.SEMANTIC_MODELS;

-- Upload semantic model (use SnowSQL or Snowflake UI)
PUT file:///path/to/your/semantic_model.yaml 
    @your_database.your_schema.SEMANTIC_MODELS 
    AUTO_COMPRESS=FALSE;
```

## Running the Application

### Option 1: Direct Run

```bash
streamlit run streamlit_cortex_app.py
```

### Option 2: Using Helper Script

```bash
./run_streamlit_app.sh
```

The app will open in your browser at `http://localhost:8501`.

## Using the App

### 1. Configure Connection

The app automatically loads your connection from `.env` and `config.toml`. Verify the connection details in the sidebar.

### 2. Add Semantic Models

In the sidebar:
1. Enter the fully qualified path to your semantic model
2. Format: `@DATABASE.SCHEMA.STAGE/model_file.yaml`
3. Example: `@MYDB.MYSCHEMA.SEMANTIC_MODELS/sales_model.yaml`
4. Click "Add Model"

You can add multiple semantic models to query across different data domains.

### 3. Ask Questions

Type natural language questions in the chat input:
- "What is the average shipping time by vendor?"
- "Show me the top 10 customers by revenue"
- "Compare sales between Q1 and Q2"
- "What are the trends in user signups over the last 6 months?"

### 4. View Results

The app will display:
- ✅ **Generated SQL query** - See how your question was translated
- ✅ **Result table** - Interactive data table with the query results
- ✅ **Automatic visualization** - Charts generated based on data types
- ✅ **Download option** - Export results as CSV
- ✅ **Suggested questions** - Follow-up questions to explore further

### 5. Customize Visualizations

Use the chart type dropdown to choose:
- **Auto** - Automatically selects best chart type
- **Bar Chart** - Categorical comparisons
- **Line Chart** - Trends over time
- **Scatter Plot** - Correlations between variables
- **Pie Chart** - Proportional distributions
- **Histogram** - Data distributions

## Environment Variables Reference

### `SNOWFLAKE_CONNECTION_NAME` (Required)

The name of the Snowflake connection to use from your `config.toml` file.

- **Default:** `default`
- **Example:** `my_connection`, `prod_connection`, `dev_connection`
- **Usage:** Must match a connection name in `~/.snowflake/config.toml`

```bash
SNOWFLAKE_CONNECTION_NAME=my_connection
```

### `SNOWFLAKE_CONFIG_PATH` (Optional)

Override the default location of your Snowflake configuration file.

- **Default:** `~/.snowflake/config.toml`
- **Example:** `/custom/path/to/config.toml`

```bash
SNOWFLAKE_CONFIG_PATH=/path/to/custom/config.toml
```

### `DEFAULT_SEMANTIC_MODELS` (Optional)

Comma-separated list of semantic model paths to load automatically on startup.

- **Default:** None (empty)
- **Example:** `@DB.SCHEMA.STAGE/model1.yaml,@DB.SCHEMA.STAGE/model2.yaml`

```bash
DEFAULT_SEMANTIC_MODELS=@MYDB.MYSCHEMA.MODELS/sales.yaml,@MYDB.MYSCHEMA.MODELS/inventory.yaml
```

## Configuration Examples

### Development Environment

`.env`:
```bash
SNOWFLAKE_CONNECTION_NAME=dev_connection
DEFAULT_SEMANTIC_MODELS=@DEV_DB.PUBLIC.MODELS/test_model.yaml
```

`~/.snowflake/config.toml`:
```toml
[connections.dev_connection]
account = "dev-account"
user = "dev_user"
authenticator = "SNOWFLAKE_JWT"
private_key_file = "~/.ssh/dev_key.p8"
warehouse = "DEV_WH"
database = "DEV_DB"
schema = "PUBLIC"
role = "DEV_ROLE"
```

### Production Environment

`.env`:
```bash
SNOWFLAKE_CONNECTION_NAME=prod_connection
SNOWFLAKE_CONFIG_PATH=/secure/location/prod_config.toml
DEFAULT_SEMANTIC_MODELS=@PROD_DB.ANALYTICS.MODELS/sales.yaml,@PROD_DB.ANALYTICS.MODELS/inventory.yaml
```

`/secure/location/prod_config.toml`:
```toml
[connections.prod_connection]
account = "prod-account"
user = "prod_user"
authenticator = "SNOWFLAKE_JWT"
private_key_file = "/secure/keys/prod_key.p8"
warehouse = "PROD_WH"
database = "PROD_DB"
schema = "ANALYTICS"
role = "ANALYST_ROLE"
```

## Troubleshooting

### Connection Issues

#### "Connection not found in config.toml"
- Verify `SNOWFLAKE_CONNECTION_NAME` in `.env` matches a connection in your `config.toml`
- Check that the connection is under `[connections.name]` or `[name]`
- Ensure `config.toml` file exists at the specified path

#### "Config file not found"
- Verify the file exists: `ls ~/.snowflake/config.toml`
- If using `SNOWFLAKE_CONFIG_PATH`, ensure the path is correct
- Check file permissions: `chmod 600 ~/.snowflake/config.toml`

#### "Private key file not found"
- Verify the private key exists at the path specified in `config.toml`
- Use absolute paths or `~` for home directory
- Check file permissions: `chmod 600 /path/to/key.p8`

### Authentication Issues

#### "MFA with TOTP is required"
This means password authentication is being attempted. Ensure your config has:
- `authenticator = "SNOWFLAKE_JWT"`
- `private_key_file = "/path/to/your/rsa_key.p8"`
- **NO** `password` field in your connection

#### "Failed to authenticate"
Verify your public key is registered in Snowflake:

```sql
-- Show current RSA public key
DESC USER your_username;

-- Set/update public key if needed
ALTER USER your_username SET RSA_PUBLIC_KEY='<your_public_key>';
```

### API Issues

#### "Cortex Analyst API requires JWT authentication"
The Cortex Analyst API specifically requires JWT key pair authentication. Add to your connection:

```toml
authenticator = "SNOWFLAKE_JWT"
private_key_file = "/path/to/your/rsa_key.p8"
```

#### "Semantic model not found"
- Verify the stage path: `@DATABASE.SCHEMA.STAGE/file.yaml`
- Check that the file exists in Snowflake: `LIST @DATABASE.SCHEMA.STAGE;`
- Ensure your role has permissions to access the stage

### Application Issues

#### "Semantic models not loading"
- Check `DEFAULT_SEMANTIC_MODELS` syntax (comma-separated, no spaces around commas)
- Verify the paths are correct and accessible in Snowflake
- You can always add models manually via the UI

#### "No visualization appears"
- Ensure your query returns data
- Check that data has appropriate types for visualization (numeric columns for charts)
- Try selecting a different chart type manually

## Security Best Practices

### 1. Protect Sensitive Files

- **Never commit `.env` files** - Already in `.gitignore`
- **Never commit private keys** - Store outside project directory if possible
- **Set proper file permissions**:
  ```bash
  chmod 600 ~/.ssh/snowflake_rsa_key.p8
  chmod 600 ~/.snowflake/config.toml
  chmod 600 .env
  ```

### 2. Use Appropriate Roles

- Create separate connections for dev, staging, and prod
- Use roles with minimal required permissions
- Avoid using ACCOUNTADMIN for regular queries

### 3. Rotate Keys Regularly

Generate new key pairs periodically and update in Snowflake:

```bash
# Generate new key pair
openssl genrsa 2048 | openssl pkcs8 -topk8 -inform PEM -out ~/.ssh/snowflake_rsa_key_new.p8 -nocrypt
openssl rsa -in ~/.ssh/snowflake_rsa_key_new.p8 -pubout -out ~/.ssh/snowflake_rsa_key_new.pub

# Update in Snowflake
ALTER USER your_username SET RSA_PUBLIC_KEY='<new_public_key>';

# Update config.toml with new private key path
```

### 4. Review Configurations

Before deploying or sharing, verify:
- No credentials in code or example files
- `.env` is in `.gitignore`
- Only `.env.example` is committed
- Example files use placeholder values

## File Structure

```
Project Root/
├── .env                          # Your environment config (ignored by git)
├── .env.example                  # Template for environment variables
├── .gitignore                    # Git ignore rules
├── LICENSE                       # License file
├── README.md                     # This file
├── config.toml.example           # Template for Snowflake config
├── generate_jwt.py               # JWT token generator
├── requirements_streamlit.txt    # Python dependencies
├── run_streamlit_app.sh          # Helper script to run the app
└── streamlit_cortex_app.py       # Main Streamlit application
```

## Dependencies

- `streamlit` - Web UI framework
- `snowflake-connector-python` - Snowflake database connection
- `pandas` - Data manipulation
- `plotly` - Interactive visualizations
- `toml` - Configuration file parsing
- `requests` - HTTP API calls
- `PyJWT` - JWT token generation
- `cryptography` - Key pair handling
- `python-dotenv` - Environment variable management

## Architecture

```
User Input (Natural Language)
    ↓
Streamlit UI
    ↓
Cortex Analyst API (via REST + JWT)
    ↓
SQL Generation (using Semantic Models)
    ↓
Query Execution (Snowflake)
    ↓
Results + Visualization
```

## Support

For issues related to:
- **Cortex Analyst**: [Snowflake Cortex Documentation](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst)
- **Key Pair Auth**: [Snowflake Key Pair Authentication](https://docs.snowflake.com/en/user-guide/key-pair-auth)
- **Semantic Models**: [Semantic Model Specification](https://docs.snowflake.com/en/user-guide/snowflake-cortex/cortex-analyst/semantic-model-spec)
- **Streamlit**: [Streamlit Documentation](https://docs.streamlit.io)

---
## References:
- https://github.com/Snowflake-Labs/sfguide-snowflake-cortex-analyst-slack-app/tree/main


**Ready to start?** Run `streamlit run streamlit_cortex_app.py` and begin querying your data! 🚀❄️

