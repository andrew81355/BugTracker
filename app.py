import streamlit as st
import database as db
import bug_detect
import ai_analysis as ai
import pandas as pd
st.set_page_config(page_title="BugTracker") # browser tab title
db.create_database()
st.title("BugTracker")
st.write("Find bugs in you code, suggest fixes or explain bug you are facing)")
def save_button(bug, label, key):
    if "saved_id" in bug:
        st.success(f"Saved report #{bug['saved_id']}.")  #show confirmation if saved
        return
    if st.button(label, key=key):
        bug["saved_id"] = db.save_bug(bug)
        st.rerun()
def show_findings(issues, source):
    st.dataframe(issues, hide_index=True) 
    number = st.selectbox(f"{source} finding number", range(1, len(issues) + 1)) 
    issue = issues[number - 1] 
    st.text(f"Line {issue['line_number']} · {issue['description']}")
    if "explanation" in issue: 
        show_analysis(issue).
    save_button(issue, f"Save {source} finding", f"{source}_{number}") 
#3 pages
def code_analysis():
    st.header('Code analysis')
    st.write('Upload py file to analyze code for bugs)')
    upload = st.file_uploader("Python file (up to 100 KiB, UTF-8)", type=["py"], max_upload_size=1)
    if upload is None:
        st.session_state.pop("scan", None)
        return
    try:
        code = bug_detect.read_python_file(upload.name, upload.getvalue())
    except ValueError as error:
        st.error(str(error))
        return
    st.caption(f"Lines: {len(code.splitlines())} · Bytes: {upload.size}")
    state = st.session_state
    current_file = (upload.name, code)
    if state.get("scan", {}).get("file") != current_file:
        state.pop("scan", None) # delete old scan result
    if st.button("Scan Code"): 
        state.pop("scan", None)
        try:
            messages = bug_detector.run_ruff(code)
            issues = bug_detector.parse_ruff(messages, upload.name)
            state.scan = {"file": current_file, "ruff": issues}
        except RuntimeError as error:
            st.error(str(error))
    if "scan" not in state:
        return
    scan = state.scan 
    if "findings" not in scan and st.button("Analyze with Gemini"):
        try:
            reviews, findings = ai.analyze_code(code, upload.name, scan["ruff"])
            for number, review in reviews.items():
                issue = scan["ruff"][number - 1]
                issue.update(review)
                issue["source"] = "Ruff + Gemini"
                issue.pop("saved_id", None)
            scan["findings"] = findings
        except ValueError as error:
            st.error(str(error))
    st.subheader("Ruff findings")
    if scan["ruff"]:
        show_findings(scan["ruff"], "Ruff")
    else:
        st.success("Ruff found no issues.")
    if "findings" in scan:
        st.subheader("Potential issues suggested by Gemini")
        st.caption("Review these suggestions before applying any fix.") 
        if scan["findings"]:
            show_findings(scan["findings"], "Gemini")
        else: 
            st.text("No additional issues suggested.")
def show_analysis(report):
    st.text(f"Predicted Severity: {report['severity']}")
    st.text(f"Bug Category: {report['category']}")
    st.write("**AI Explanation**")
    st.text(report["explanation"])
    st.text(f"Possible cause: {report['possible_cause']}")
    st.write("**Suggested Fix**")
    st.text(report["suggested_fix"])

def bug_analyzer():
    st.header('Bug analyzer')
    st.write('Describe bug to predict sevirity')
    description = st.text_area("Bug description", max_chars=5000)
    state = st.session_state
    if state.get("report", {}).get("description") != description.strip():
        state.pop("report", None)
    if st.button("Show Result"):
        if not description.strip():
            st.warning("Enter a bug description first.")
            return
        state.pop("report", None)
        try:
            state.report = ai.analyze_bug(description, db.get_all_bugs())
        except ValueError as error:
            st.error(str(error))
    if "report" not in state:
        return
    report = state.report
    st.subheader("Generated Bug Report")
    st.text(f"Title: {report['title']}")
    st.text(f"Description: {report['description']}")
    show_analysis(report)
    st.text(f"Steps to reproduce: {report['steps']}") 
    st.text(f"Expected result: {report['expected_result']}")
    st.text(f"Actual result: {report['actual_result']}")
    st.subheader("Similar Bugs") 
    if not report.get("similar"):
        st.text("No potential duplicates identified.")
    for item in report.get("similar", []):
        st.text(f"#{item['id']}: {item['reason']}")
    save_button(report, "Save Bug Report", "save_report")
def show_statistics(bugs):
    total = len(bugs)
    opened = sum(bug["status"] == "Open" for bug in bugs) 
    first, second, third = st.columns(3)
    first.metric("Total bugs", total)  
    second.metric("Open", opened) 
    third.metric("Resolved", total - opened) 
    if not bugs:
        return
    with st.expander("Statistics"):
        data = pd.DataFrame(bugs) 
        severity = data["severity"].value_counts() 
        dates = data["created_at"].str[:10] 
        st.subheader("Bugs by Severity")  # 1 graph
        st.bar_chart(severity)  # quantity by levels
        st.subheader("Bugs by Date")  # 2 graph
        st.bar_chart(dates.value_counts().sort_index())  # sort by date

def bug_reports():
    st.header('Bug reports')
    bugs = db.get_all_bugs()
    show_statistics(bugs)
    if not bugs:
        st.info("No saved bugs yet.")
        return
    show_report_table(bugs)
    show_priorities()
def show_report_table(bugs):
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
    columns = ["id", "title", "status", "severity", "priority", "category", "description", "source", "created_at"]
    st.dataframe(matches, column_order=columns, hide_index=True)
    reports = {bug["id"]: bug for bug in matches}  # dict of bugs with id as key
    bug_id = st.selectbox("Report ID", list(reports))  # choose id from filtered reports
    report = reports[bug_id]
    st.text(report["title"])
    with st.expander("Report details"):
        for field, value in report.items():
            if value is not None and value != "": 
                label = field.replace("_", " ").capitalize()
                st.text(f"{label}: {value}")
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
# block for ai sorting of open bugs
def show_priorities():
    bugs = db.get_open_bugs()  
    if not bugs:
        return 
    st.subheader("Fix priority")
    ids = [bug["id"] for bug in bugs]
    selected = st.multiselect(
        "Open report IDs (up to 20)",
        ids,
        default=ids[:20],
        max_selections=20, 
    )
    st.warning("AI Prioritization sends selected report summaries to Google Gemini and replaces the previous ranking.")
    if st.button("AI Prioritization", disabled=not selected):
        chosen = [bug for bug in bugs if bug["id"] in selected]
        try:
            ranking = ai.prioritize_bugs(chosen) # get sorted list of bugs from gemini
            db.update_priorities(ranking, selected)
            st.rerun()
        except ValueError as error: 
            st.error(str(error))
    ranked = [bug for bug in bugs if bug["priority"] is not None]
    ranked.sort(key=lambda bug: bug["priority"])
    for bug in ranked:
        st.text(f"{bug['priority']}. #{bug['id']} {bug['title']}")
        st.text(bug["priority_reason"])
page = st.sidebar.radio('Navigation', ['Code analysis', 'Bug analyzer', 'Bug reports'])#menu at left select 1 of 3 pages
if page == 'Code analysis':
    code_analysis()
elif page == 'Bug analyzer':
    bug_analyzer()
else:
    bug_reports()
