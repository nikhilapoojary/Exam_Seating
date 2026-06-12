import os

def fix_frontend():
    # 1. Update Allocation.jsx to save allocationMode to localStorage
    alloc_path = 'c:\\Exam_Seating\\frontend\\src\\pages\\Allocation.jsx'
    with open(alloc_path, 'r', encoding='utf-8') as f:
        alloc_content = f.read()

    # Before we call generate_all or generate, we should set the localStorage
    # Actually, we can just do it inside handleGenerate
    target_handle_generate = """const handleGenerate = async () => {
    setLoading(true)
    try {"""
    replacement_handle_generate = """const handleGenerate = async () => {
    setLoading(true)
    localStorage.setItem('allocationMode', allocationMode)
    try {"""
    if "localStorage.setItem('allocationMode'" not in alloc_content:
        alloc_content = alloc_content.replace(target_handle_generate, replacement_handle_generate)
        with open(alloc_path, 'w', encoding='utf-8') as f:
            f.write(alloc_content)

    # 2. Update App.jsx to remove "Select Allocation Mode" dropdown and use localStorage
    app_path = 'c:\\Exam_Seating\\frontend\\src\\App.jsx'
    with open(app_path, 'r', encoding='utf-8') as f:
        app_content = f.read()

    # Replace state initialization
    target_state = "const [reportMode, setReportMode] = useState('single')"
    replacement_state = "const [reportMode, setReportMode] = useState(localStorage.getItem('allocationMode') || 'single')"
    app_content = app_content.replace(target_state, replacement_state)

    # Enable Excel for global mode
    target_excel_disable = """        if (type === 'excel') {
          message.warning('Excel download for global seating not available yet')
          setDownloading(prev => ({ ...prev, [type]: false }))
          return
        }
        res = await API.get('/api/reports/all_sessions/pdf', { responseType: 'blob' })
        filename = 'global_seating_arrangement.pdf'"""
    replacement_excel_enable = """        if (type === 'excel') {
          res = await API.get('/api/reports/all_sessions/excel', { responseType: 'blob' })
          filename = 'global_seating_arrangement.xlsx'
        } else {
          res = await API.get('/api/reports/all_sessions/pdf', { responseType: 'blob' })
          filename = 'global_seating_arrangement.pdf'
        }"""
    app_content = app_content.replace(target_excel_disable, replacement_excel_enable)

    # Update UI Steps in App.jsx
    target_ui = """          <div>
            <div style={{ marginBottom: 8 }}><b>Step 1:</b> Select Allocation Mode</div>
            <Select value={reportMode} onChange={setReportMode} style={{ width: 400 }}>
              <Select.Option value="single">Different Seating per Day (Select Session)</Select.Option>
              <Select.Option value="all">Same Seating for All Days (Global Download)</Select.Option>
            </Select>
          </div>

          {reportMode === 'single' && (
            <div>
              <div style={{ marginBottom: 8 }}><b>Step 2:</b> Select an exam session</div>
              <Select
                placeholder="Select exam session"
                style={{ width: 400 }}
                onChange={setSelectedSession}
                value={selectedSession}
              >"""
    
    replacement_ui = """          {reportMode === 'single' && (
            <div>
              <div style={{ marginBottom: 8 }}><b>Step 1:</b> Select an exam session</div>
              <Select
                placeholder="Select exam session"
                style={{ width: 400 }}
                onChange={setSelectedSession}
                value={selectedSession}
              >"""
    app_content = app_content.replace(target_ui, replacement_ui)

    # Change Step numbers in buttons
    target_step_3 = "<div style={{ marginBottom: 8 }}><b>{reportMode === 'single' ? 'Step 3' : 'Step 2'}:</b> Download report</div>"
    replacement_step_3 = "<div style={{ marginBottom: 8 }}><b>{reportMode === 'single' ? 'Step 2' : 'Step 1'}:</b> Download report</div>"
    app_content = app_content.replace(target_step_3, replacement_step_3)

    # Allow Excel button for all modes
    target_excel_btn = """              {reportMode === 'single' && (
                <Col>
                  <Button
                    type="primary"
                    size="large"
                    icon={<FileExcelOutlined />}
                    loading={downloading.excel}
                    onClick={() => handleDownload('excel')}
                    disabled={!selectedSession}
                    style={{ background: '#52c41a', borderColor: '#52c41a' }}
                  >
                    Download Excel
                  </Button>
                </Col>
              )}"""
    replacement_excel_btn = """              <Col>
                <Button
                  type="primary"
                  size="large"
                  icon={<FileExcelOutlined />}
                  loading={downloading.excel}
                  onClick={() => handleDownload('excel')}
                  disabled={reportMode === 'single' && !selectedSession}
                  style={{ background: '#52c41a', borderColor: '#52c41a' }}
                >
                  Download Excel
                </Button>
              </Col>"""
    app_content = app_content.replace(target_excel_btn, replacement_excel_btn)

    with open(app_path, 'w', encoding='utf-8') as f:
        f.write(app_content)

if __name__ == '__main__':
    fix_frontend()
