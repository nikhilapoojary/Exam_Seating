import os

def refactor_reports():
    file_path = 'c:\\Exam_Seating\\frontend\\src\\App.jsx'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Add reportMode state
    target_state = """function Reports() {
  const [exams, setExams] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [downloading, setDownloading] = useState({ pdf: false, excel: false })"""
    replacement_state = """function Reports() {
  const [exams, setExams] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [reportMode, setReportMode] = useState('single')
  const [downloading, setDownloading] = useState({ pdf: false, excel: false })"""
    content = content.replace(target_state, replacement_state)

    # 2. Update handleDownload
    target_download = """  const handleDownload = async (type) => {
    if (!selectedSession) return message.warning('Select a session first')
    const [date, session] = selectedSession.split('_')
    setDownloading(prev => ({ ...prev, [type]: true }))
    try {
      const res = await API.get(
        `/api/reports/session/${type}`,
        {
          params: { date, session },
          responseType: 'blob'
        }
      )
      const ext = type === 'pdf' ? 'pdf' : 'xlsx'
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `seating_${date}_${session}.${ext}`)
      document.body.appendChild(link)
      link.click()
      link.remove()
      message.success(`${type.toUpperCase()} downloaded successfully`)
    } catch {
      message.error(`Failed to download ${type.toUpperCase()}`)
    } finally {
      setDownloading(prev => ({ ...prev, [type]: false }))
    }
  }"""
    
    replacement_download = """  const handleDownload = async (type) => {
    if (reportMode === 'single' && !selectedSession) return message.warning('Select a session first')
    setDownloading(prev => ({ ...prev, [type]: true }))
    try {
      let res;
      let ext = type === 'pdf' ? 'pdf' : 'xlsx'
      let filename = '';

      if (reportMode === 'all') {
        if (type === 'excel') {
          message.warning('Excel download for global seating not available yet')
          setDownloading(prev => ({ ...prev, [type]: false }))
          return
        }
        res = await API.get('/api/reports/all_sessions/pdf', { responseType: 'blob' })
        filename = 'global_seating_arrangement.pdf'
      } else {
        const [date, session] = selectedSession.split('_')
        res = await API.get(
          `/api/reports/session/${type}`,
          {
            params: { date, session },
            responseType: 'blob'
          }
        )
        filename = `seating_${date}_${session}.${ext}`
      }
      
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', filename)
      document.body.appendChild(link)
      link.click()
      link.remove()
      message.success(`${type.toUpperCase()} downloaded successfully`)
    } catch {
      message.error(`Failed to download ${type.toUpperCase()}`)
    } finally {
      setDownloading(prev => ({ ...prev, [type]: false }))
    }
  }"""
    content = content.replace(target_download, replacement_download)

    # 3. Update UI Steps
    target_ui = """      <Card title="Download Seating Report">
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div>
            <div style={{ marginBottom: 8 }}><b>Step 1:</b> Select an exam session</div>
            <Select
              placeholder="Select exam session"
              style={{ width: 400 }}
              onChange={setSelectedSession}
              value={selectedSession}
            >
              {uniqueSessions.map(s => (
                <Select.Option key={s.key} value={s.key}>
                  {s.label}
                </Select.Option>
              ))}
            </Select>
          </div>

          <div>
            <div style={{ marginBottom: 8 }}><b>Step 2:</b> Download report</div>
            <Row gutter={16}>
              <Col>
                <Button
                  type="primary"
                  danger
                  size="large"
                  icon={<FilePdfOutlined />}
                  loading={downloading.pdf}
                  onClick={() => handleDownload('pdf')}
                  disabled={!selectedSession}
                  style={{ background: '#ff4d4f', borderColor: '#ff4d4f' }}
                >
                  Download PDF
                </Button>
              </Col>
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
            </Row>
          </div>
        </Space>
      </Card>"""
      
    replacement_ui = """      <Card title="Download Seating Report">
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div>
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
              >
                {uniqueSessions.map(s => (
                  <Select.Option key={s.key} value={s.key}>
                    {s.label}
                  </Select.Option>
                ))}
              </Select>
            </div>
          )}

          <div>
            <div style={{ marginBottom: 8 }}><b>{reportMode === 'single' ? 'Step 3' : 'Step 2'}:</b> Download report</div>
            <Row gutter={16}>
              <Col>
                <Button
                  type="primary"
                  danger
                  size="large"
                  icon={<FilePdfOutlined />}
                  loading={downloading.pdf}
                  onClick={() => handleDownload('pdf')}
                  disabled={reportMode === 'single' && !selectedSession}
                  style={{ background: '#ff4d4f', borderColor: '#ff4d4f' }}
                >
                  Download PDF
                </Button>
              </Col>
              {reportMode === 'single' && (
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
              )}
            </Row>
          </div>
        </Space>
      </Card>"""
    content = content.replace(target_ui, replacement_ui)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    refactor_reports()
