import streamlit as st
import database as db
st.set_page_config(page_title="BugTracker") # browser tab title
db.create_database()
st.title("BugTracker")
st.write("Find bugs in you code, suggest fixes or explain bug you are facing)")
#3 pages
def code_analysis():
    st.header('Code analysis')
    st.write('Upload py file to analyze code for bugs)')
    upload = st.file_uploader("Python file", type=["py"])
    if upload is not None:
        st.text(f"{upload.name} · {upload.size} bytes")
def bug_analyzer():
    st.header('Bug analyzer')
    st.write('Describe bug to predict sevirity')
    description = st.text_area("Bug description", max_chars=5000)
    if description and not description.strip():
        st.warning("Enter a description with more than just spaces.")
def bug_reports():
    st.header('Bug reports')
    bugs = db.get_all_bugs()
    if not bugs:
        st.info("No saved bugs yet.")
        return
    st.dataframe(bugs, hide_index=True)

page = st.sidebar.radio('Navigation', ['Code analysis', 'Bug analyzer', 'Bug reports'])#menu at left select 1 of 3 pages
if page == 'Code analysis':
    code_analysis()
elif page == 'Bug analyzer':
    bug_analyzer()
else:
    bug_reports()