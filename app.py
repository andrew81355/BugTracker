import streamlit as st
import database as db
import bug_detect
import ai_analysis as ai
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
    upload = st.file_uploader("Python file", type=["py"])
    if upload is None:
        st.session_state.pop("scan", None)
        return
    try:
        code = bug_detect.read_python_file(upload.name, upload.getvalue())
    except ValueError as error:
        st.error(str(error))
        return
    st.caption(f"{len(code.splitlines())} lines · {upload.size} bytes")  # show size of file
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
    if description and not description.strip():
        st.warning("Enter a description with more than just spaces.")
    state = st.session_state
    if state.get("report", {}).get("description") != description.strip():
        state.pop("report", None)
    if st.button("Show Result", disabled=not description.strip()):
        state.pop("report", None)
        try:
            state.report = ai.analyze_bug(description, db.get_all_bugs())
        except ValueError as error:
            st.error(str(error))
    if "report" not in state:
        return
    report = state.report 
    show_analysis(report)
    st.subheader("Similar Bugs") 
    if not report.get("similar"):
        st.text("No potential duplicates identified.")
    for item in report.get("similar", []):
        st.text(f"#{item['id']}: {item['reason']}")
    st.subheader("Generated Bug Report")
    for field, value in report.items():
        if field not in ("similar", "source", "saved_id"):
            label = field.replace("_", " ").capitalize()
            st.text(f"{label}: {value}")
    save_button(report, "Save Bug Report", "save_report")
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
# ask ai to check ruff's findings and find logic problems
def analyze_code(code, file_name, issues):
    lines = len(code.splitlines())
    if not code.strip():
        raise ValueError("Choose a non-empty Python file.")
    fields = ANALYSIS_FIELDS.copy() 
    fields["title"] = TEXT
    fields["description"] = TEXT
    fields["line_number"] = {"type": "integer", "minimum": 1, "maximum": lines} 
    result_fields = {
        "findings": {"type": "array", "items": object_schema(fields), "maxItems": 10},
    }
    diagnostics = []
    for number, issue in enumerate(issues[:10], start=1): 
        diagnostics.append({
            "number": number, 
            "line": issue["line_number"],
            "message": issue["description"], 
        })
    task = ANALYSIS_TASK + (
        "Check the Python code. Report up to 10 additional logic bugs with valid line numbers. "
        "Do not repeat Ruff findings. Return an empty findings list if there is no proof. "
    )
    if diagnostics:
        review = ANALYSIS_FIELDS.copy()
        review["number"] = {"type": "integer", "minimum": 1, "maximum": len(diagnostics)}
        result_fields["reviews"] = {"type": "array", "items": object_schema(review)} 
        task += "Assess each supplied Ruff diagnostic exactly once in reviews, using its number."
    data = {"code": code, "ruff": diagnostics}
    result = ask_gemini(task, data, object_schema(result_fields)) 
    reviews = {}
    for review in result.get("reviews", []):
        number = review.pop("number")
        if type(number) is not int or number in reviews:
            raise ValueError("Invalid Ruff review number.")
        reviews[number] = review 
    if len(reviews) != len(diagnostics):
        raise ValueError("Gemini skipped a Ruff finding. Please retry.")
    for finding in result["findings"]:
        finding["source"] = "Gemini"
        finding["file_name"] = file_name
    return reviews, result["findings"]