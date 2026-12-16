import streamlit as st
import database as db
import bug_detect
st.set_page_config(page_title="BugTracker") # browser tab title
db.create_database()
st.title("BugTracker")
st.write("Find bugs in you code, suggest fixes or explain bug you are facing)")
#3 pages
def code_analysis():
    st.header('Code analysis')
    st.write('Upload py file to analyze code for bugs)')
    upload = st.file_uploader("Python file", type=["py"])
    if upload is None:
        return
    try:
        code = bug_detect.read_python_file(upload.name, upload.getvalue())
    except ValueError as error:
        st.error(str(error))
        return
    st.caption(f"{len(code.splitlines())} lines · {upload.size} bytes")  # show size of file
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
   query = st.text_input("Search descriptions")
    severities = sorted({bug["severity"] for bug in bugs})  # severity levels
    categories = sorted({bug["category"] for bug in bugs})
    left, middle, right = st.columns(3)
    severity = left.selectbox("Severity", ["All"] + severities)  # choose severity level
    category = middle.selectbox("Category", ["All"] + categories)
    status = right.selectbox("Status", ["All", "Open", "Resolved"])
    matches = db.search_bugs(bugs, query, severity, category, status)  # apply filters
    if not matches:
        st.info("No matching reports.")
        return
    st.dataframe(matches, hide_index=True)
    reports = {bug["id"]: bug for bug in matches}  # dict of bugs with id as key
    bug_id = st.selectbox("Report ID", list(reports))  # choose id from filtered reports
    report = reports[bug_id]
    st.text(report["title"])
    if report["status"] == "Open":
        new_status = "Resolved" #get new status
    else:
        new_status = "Open"
    if st.button(f"Mark as {new_status}", key=f"status_{bug_id}"):
        db.update_status(bug_id, new_status) # change in db if clicked
        st.rerun()
    confirm = st.checkbox(f"Confirm deletion of bug report #{bug_id}")
    if st.button("Delete bug report", disabled=not confirm) and confirm:  # same as enabled=confirm
        db.delete_bug(bug_id)
        st.rerun()
page = st.sidebar.radio('Navigation', ['Code analysis', 'Bug analyzer', 'Bug reports'])#menu at left select 1 of 3 pages
if page == 'Code analysis':
    code_analysis()
elif page == 'Bug analyzer':
    bug_analyzer()
else:
    bug_reports()