"""
Release Ticket Viewer - Main Streamlit Application

A tool for visualizing Jira ticket hierarchies for a specific Fix Version.
"""

import streamlit as st
from jira_client import (
    load_config, connect_to_jira,
    get_accessible_projects, get_fix_versions,
    get_work_tickets_by_version, get_active_sprints,
    JiraAuthError,
)
from hierarchy_builder import build_hierarchy
from ui_components import render_hierarchy, render_progress_table, render_sprints_table, render_report_tab, render_projection_tab, render_capacity_tab, render_scope_changes_tab
from version_checker import check_hierarchy_versions

st.set_page_config(
    page_title="Release Ticket Viewer",
    page_icon="📋",
    layout="wide"
)

st.title("Release Ticket Viewer")


def init_jira_connection():
    """Initialize Jira connection and store in session state."""
    if "jira" not in st.session_state:
        try:
            config = load_config()
            jira = connect_to_jira(config)
            st.session_state["jira"] = jira
            st.session_state["config"] = config
            st.session_state["connected"] = True
        except FileNotFoundError as e:
            st.error(f"Configuration Error: {e}")
            st.session_state["connected"] = False
        except ValueError as e:
            st.error(f"Configuration Error: {e}")
            st.session_state["connected"] = False
        except JiraAuthError as e:
            st.error(f"Jira authentication failed — check your API token.\n\n{e}")
            st.info(
                "Steps to fix:\n"
                "1. Visit https://id.atlassian.com/manage-profile/security/api-tokens\n"
                "2. Revoke the old token and create a new one\n"
                "3. Update `jira.token` in `config.properties`\n"
                "4. Verify `jira.email` matches the account that owns the token\n"
                "5. Restart this app (or click **Refresh Data** once reachable)"
            )
            st.session_state["connected"] = False
        except ConnectionError as e:
            st.error(f"Connection Error: {e}")
            st.session_state["connected"] = False


init_jira_connection()

if not st.session_state.get("connected"):
    st.stop()

# --- Sidebar: Project and Fix Version Selection ---

with st.sidebar:
    st.header("Filters")

    refresh_clicked = st.button("Refresh Data", key="refresh_btn")
    if refresh_clicked:
        # Clear hierarchy data cache so it will be re-fetched below
        st.session_state.pop("hierarchy_data", None)
        st.session_state.pop("active_sprints", None)
        st.session_state.pop("hierarchy_version", None)
        st.session_state.pop("projection_sprint_list", None)
        # Clear version caches so fresh versions are fetched too
        keys_to_clear = [k for k in st.session_state if k.startswith("versions_")]
        for k in keys_to_clear:
            del st.session_state[k]

    # Fetch projects if not cached
    if "projects" not in st.session_state:
        with st.spinner("Loading projects..."):
            st.session_state["projects"] = get_accessible_projects(
                st.session_state["jira"]
            )

    projects = st.session_state["projects"]
    project_options = [f"{p['key']} - {p['name']}" for p in projects]

    selected_project_labels = st.multiselect(
        "Select Project(s)",
        options=project_options,
        key="project_select",
        help="Choose one or more Jira projects to search"
    )

    # Extract project keys from selected labels
    selected_project_keys = [
        label.split(" - ")[0] for label in selected_project_labels
    ]

    # Fetch Fix Versions when projects are selected
    target_version = None
    if selected_project_keys:
        # Build a cache key based on selected projects
        version_cache_key = f"versions_{'_'.join(sorted(selected_project_keys))}"

        if version_cache_key not in st.session_state:
            with st.spinner("Loading Fix Versions..."):
                st.session_state[version_cache_key] = get_fix_versions(
                    st.session_state["jira"],
                    selected_project_keys
                )

        version_list = st.session_state[version_cache_key]

        # Combo: selectbox for known versions + text input for custom
        version_mode = st.radio(
            "Version input",
            ["Select from list", "Type custom"],
            key="version_mode",
            horizontal=True,
            label_visibility="collapsed"
        )

        if version_mode == "Select from list":
            if version_list:
                target_version = st.selectbox(
                    "Fix Version",
                    options=version_list,
                    key="version_select",
                    help="Select the Fix Version to visualize"
                )
            else:
                st.warning("No Fix Versions found in selected project(s)")
        else:
            target_version = st.text_input(
                "Fix Version",
                key="version_input",
                help="Type the Fix Version name exactly (whitespace-sensitive)"
            )
            if target_version:
                target_version = target_version.strip()

# --- Main Area ---

if not selected_project_keys:
    st.info("Select one or more projects from the sidebar to begin.")
    st.stop()

if not target_version:
    st.info("Select or type a Fix Version from the sidebar.")
    st.stop()

# Build a cache key for the current selection
hierarchy_cache_key = (
    f"{'_'.join(sorted(selected_project_keys))}_{target_version}"
)

# Fetch and build hierarchy if not cached or selection changed
if (
    "hierarchy_data" not in st.session_state
    or st.session_state.get("hierarchy_version") != hierarchy_cache_key
):
    with st.spinner("Fetching hierarchy from Jira..."):
        work_tickets = get_work_tickets_by_version(
            st.session_state["jira"],
            selected_project_keys,
            target_version
        )

        if not work_tickets:
            st.warning(
                f"No work tickets found for Fix Version: **{target_version}**"
            )
            st.stop()

        hierarchy_data = build_hierarchy(
            st.session_state["jira"],
            work_tickets
        )

        active_sprints = get_active_sprints(
            st.session_state["jira"],
            selected_project_keys
        )

        st.session_state["hierarchy_data"] = hierarchy_data
        st.session_state["active_sprints"] = active_sprints
        st.session_state["hierarchy_version"] = hierarchy_cache_key

hierarchy_data = st.session_state["hierarchy_data"]

# Annotate hierarchy with Fix Version mismatch flags
check_hierarchy_versions(hierarchy_data, target_version)

st.subheader(f"Hierarchy for Fix Version: {target_version}")

jira_base_url = st.session_state["config"]["jira.url"]

tab_overview, tab_progress, tab_sprints, tab_report, tab_projection, tab_capacity, tab_scope = st.tabs(
    ["Overview", "Progress", "Sprints", "Report", "Projection", "Capacity", "Scope changes"]
)

with tab_overview:
    render_hierarchy(hierarchy_data, jira_base_url)

with tab_progress:
    render_progress_table(hierarchy_data, jira_base_url)

with tab_sprints:
    render_sprints_table(hierarchy_data, jira_base_url,
                         active_sprints=st.session_state.get("active_sprints", set()))

with tab_report:
    render_report_tab(hierarchy_data, jira_base_url, target_version,
                      selected_project_keys)

with tab_projection:
    render_projection_tab(hierarchy_data, jira_base_url, target_version,
                          selected_project_keys, st.session_state["jira"])

with tab_capacity:
    render_capacity_tab(hierarchy_data, jira_base_url, target_version)

with tab_scope:
    render_scope_changes_tab(jira_base_url, target_version, selected_project_keys)
