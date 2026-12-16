MAX_BYTES = 100 * 1024


#check name and bytes of file
def read_python_file(name, data):
    if not name.lower().endswith(".py"):
        raise ValueError("Choose a .py file.")
    if len(data) > MAX_BYTES:
        raise ValueError("The file must be <100 Kb .")
    try:
        code = data.decode("utf-8-sig") 
    except UnicodeDecodeError:
        raise ValueError("Save the file as UTF-8.") from None
    if not code.strip() or "\x00" in code:
        raise ValueError("Choose a non-empty Python text file.")
    return code