import os

def fix_sync():
    # 1. Update Allocation.jsx
    alloc_path = 'c:\\Exam_Seating\\frontend\\src\\pages\\Allocation.jsx'
    with open(alloc_path, 'r', encoding='utf-8') as f:
        alloc_content = f.read()

    # Change initial state
    target_state = "const [allocationMode, setAllocationMode] = useState('single');"
    replacement_state = "const [allocationMode, setAllocationMode] = useState(localStorage.getItem('allocationMode') || 'single');"
    alloc_content = alloc_content.replace(target_state, replacement_state)

    # Change onChange
    target_onchange = "onChange={setAllocationMode}"
    replacement_onchange = "onChange={(v) => { setAllocationMode(v); localStorage.setItem('allocationMode', v); }}"
    alloc_content = alloc_content.replace(target_onchange, replacement_onchange)

    with open(alloc_path, 'w', encoding='utf-8') as f:
        f.write(alloc_content)

    # 2. Update App.jsx
    app_path = 'c:\\Exam_Seating\\frontend\\src\\App.jsx'
    with open(app_path, 'r', encoding='utf-8') as f:
        app_content = f.read()

    # Change reportMode from useState to inline const
    target_report_mode = "const [reportMode, setReportMode] = useState(localStorage.getItem('allocationMode') || 'single')"
    replacement_report_mode = "const reportMode = localStorage.getItem('allocationMode') || 'single'"
    app_content = app_content.replace(target_report_mode, replacement_report_mode)

    with open(app_path, 'w', encoding='utf-8') as f:
        f.write(app_content)

if __name__ == '__main__':
    fix_sync()
