import streamlit as st
import pandas as pd
import pyodbc
import time

# SQL Server connection
def get_connection():
    return pyodbc.connect(
        "Driver={SQL Server};"
        "Server=DGA1DBS05IBOP;"   # change
        "DATABASE=IntacctDDS;"  # change if needed
        "Trusted_Connection=yes;"
    )

# Query
SQL_QUERY = """
SELECT 
    S.id,
    S.ObjectName, 
    Format((Q.QueueTime AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS QueueTime,
    Format((S.LastRun AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS LastRun,
    Format((S.LastDatabaseSync AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS LastDatabaseSync,
    Format((S.NextRun AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','g')  AS NextRun,
    Format((S.NextRun AT TIME ZONE 'UTC') AT TIME ZONE 'Eastern Standard Time','HH:mm')  AS NextRunTime,
    S.LastRunError,
    S.Status,
    S.ScheduleInterval,
    'Every ' + Cast(S.ScheduleInterval/60 as nvarchar(20)) + ' hours' as Schedule,
    RunNow
FROM IntacctDDS.dbo.AAJobSchedule S
LEFT OUTER JOIN (
    SELECT H.JobScheduleId, Max(H.QueueTime) as QueueTime
    FROM IntacctDDS.dbo.AAJobScheduleHistory H 
    GROUP BY H.JobScheduleId
) Q on Q.JobScheduleId = S.id
WHERE S.isenabled = 1
and s.ScheduleInterval ='720'
ORDER BY S.NextRun
"""

# Function to fetch data
def load_data():
    conn = get_connection()
    df = pd.read_sql(SQL_QUERY, conn)
    conn.close()
    return df

# Streamlit UI
st.set_page_config(page_title="Job Schedule Dashboard", layout="wide")
st.title("📊 Job Schedule Dashboard (IntacctDDS)")

# Refresh button
if st.button("🔄 Refresh Data"):
    df = load_data()
    st.session_state["data"] = df

# Auto-load if not in session yet
if "data" not in st.session_state:
    st.session_state["data"] = load_data()

df = st.session_state["data"]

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
st.metric("Total Jobs", len(filtered_df))
st.metric("Ongoing Runs", (filtered_df["Status"] != "Done").sum())
st.metric("Succeeded Jobs", (filtered_df["Status"] == "Done").sum())
