# Task 1.0 Proof Artifacts - Project Scaffolding and Jira Connection

## CLI Output - pip install

```
$ pip install -r requirements.txt
Successfully installed altair-6.0.0 gitdb-4.0.12 gitpython-3.1.46 pydeck-0.9.1 smmap-5.0.2 streamlit-1.54.0 toml-0.10.2 watchdog-6.0.0
```

All dependencies install without errors.

## .gitignore Verification

```
$ cat .gitignore
# Sensitive configuration
config.properties

# Python
__pycache__/
*.pyc
*.pyo
*.egg-info/
dist/
build/
*.egg

# Virtual environments
venv/
.venv/
env/

# Streamlit
.streamlit/

# IDE
.idea/
.vscode/
*.swp
*.swo

# OS
.DS_Store
Thumbs.db
```

`config.properties` is excluded from version control.

## Files Created

- `.gitignore` - Git ignore rules for sensitive and generated files
- `requirements.txt` - Python dependencies (streamlit, jira)
- `jira_client.py` - Config loading (`load_config`) and Jira connection (`connect_to_jira`) using REST API v3
- `app.py` - Streamlit entry point that connects to Jira and displays success/error

## App Verification

The app can be launched with `streamlit run app.py`. On successful connection, it displays "Connected to Jira successfully" via `st.success`. On failure (missing config, bad credentials, connection error), it displays the specific error via `st.error`.

**Note:** Screenshot of running app to be captured when user verifies with their `config.properties`.
