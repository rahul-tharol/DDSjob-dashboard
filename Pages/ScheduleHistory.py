import streamlit as st
import pandas as pd
import pyodbc

# SQL Server connection
def get_connection():
    return pyodbc.connect(
        "Driver={SQL Server};"
        "Server=DGA1DBS05IBOP;"   # change if needed
        "DATABASE=IntacctDDS;"    # change if needed
        "Trusted_Connection=yes;"
    )

# Query (Last 2 months history)
SQL_QUERY = """
SELECT 
    J.ObjectName, 
    Format((H.LastDatabaseSync AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS LastDatabaseSync,
    Format((H.CompletedTime AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS CompletedTime,
    Format((H.QueueTime AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS QueueTime,
    Format((J.LastRun AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS LastRun,
    Format((J.NextRun AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS NextRun,
    H.RecordsCreated, 
    H.RecordsUpdated, 
    H.RecordsDeleted, 
    H.Status, 
    H.DDSJobRecordNo, 
    H.Error
FROM IntacctDDS.dbo.AAJobScheduleHistory H
LEFT OUTER JOIN IntacctDDS.dbo.AAJobSchedule J 
    ON J.Id = H.JobScheduleId
WHERE J.IsEnabled = 1
  AND Format((H.QueueTime AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g') 
        > DateAdd(m,-2,getdate())
ORDER BY H.QueueTime DESC
"""

# Function to fetch data
def load_data():
    conn = get_connection()
    df = pd.read_sql(SQL_QUERY, conn)
    conn.close()
    return df

# Streamlit UI
st.set_page_config(page_title="Job History Dashboard", layout="wide")
st.title("📊 Job History Dashboard (IntacctDDS)")

# Refresh button
if st.button("🔄 Refresh Data"):
    df = load_data()
    st.session_state["data_hist"] = df

# Auto-load if not already in session
if "data_hist" not in st.session_state:
    st.session_state["data_hist"] = load_data()

df = st.session_state["data_hist"]

# Filters
with st.expander("🔍 Filters"):
    status_filter = st.multiselect("Status", options=df["Status"].unique(), default=df["Status"].unique())
    object_filter = st.multiselect("ObjectName", options=df["ObjectName"].unique(), default=df["ObjectName"].unique())

# Apply filters
filtered_df = df[df["Status"].isin(status_filter) & df["ObjectName"].isin(object_filter)]

# Show table
st.dataframe(filtered_df, use_container_width=True, hide_index=True)

# Summary
st.subheader("Summary")
st.metric("Ongoing Runs", (filtered_df["Status"] != "Synced").sum())
st.metric("Succeeded Runs", (filtered_df["Status"] == "Synced").sum())

