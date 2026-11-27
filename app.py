import streamlit as st
st.set_page_config(page_title="BugTracker") # browser tab title
st.title("BugTracker")
st.write("Find bugs in you code, suggest fixes or explain bug you are facing)")
#3 pages
def code_analysis():
    st.header('Code analysis')
    st.write('Upload py file to analyze code for bugs)')
def bug_analyzer():
    st.header('Bug analyzer')
    st.write('Describe bug to predict sevirity')
def bug_reports():
    st.header('Bug reports')
    st.write('View saves bugs')

page = st.sidebar.radio('Navigation', ['Code analysis', 'Bug analyzer', 'Bug reports'])#menu at left select 1 of 3 pages
if page == 'Code analysis':
    code_analysis()
elif page == 'Bug analyzer':
    bug_analyzer()
else:
    bug_reports()