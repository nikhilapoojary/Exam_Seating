import os

def refactor_frontend():
    file_path = 'c:\\Exam_Seating\\frontend\\src\\pages\\Allocation.jsx'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. State changes
    state_target = "const [selectedSession, setSelectedSession] = useState(null);"
    state_replacement = """const [selectedSession, setSelectedSession] = useState(null);
  const [allocationMode, setAllocationMode] = useState('single');
  const [allSessions, setAllSessions] = useState([]);"""
    content = content.replace(state_target, state_replacement)

    # 2. useEffect and fetchAllSessions
    useeffect_target = """useEffect(() => {
    fetchExams();
    API.get('/api/classrooms').then(res => setClassrooms(res.data.data || []));
  }, []);"""
    useeffect_replacement = """const fetchAllSessions = async () => {
    try {
      const res = await API.get('/api/allocation/all_sessions');
      if (res.data.success) {
        setAllSessions(res.data.data || []);
      }
    } catch {
      console.error('Failed to fetch all sessions');
    }
  };

  useEffect(() => {
    fetchExams();
    API.get('/api/classrooms').then(res => setClassrooms(res.data.data || []));
    fetchAllSessions();
  }, []);"""
    content = content.replace(useeffect_target, useeffect_replacement)

    # 3. handleDeleteSession
    handle_delete_target = """const handleDelete = async () => {
    if (!selectedSession) return;
    const [date, session] = selectedSession.split('_');
    try {
      const res = await API.delete('/api/allocation/session', { params: { date, session } });
      if (res.data.success) {
        message.success(res.data.message);
        setAllocations([]);
        setRoomSeats([]);
      }
    } catch {
      message.error('Delete failed');
    }
  };"""
    handle_delete_replacement = """const handleDeleteSession = async (sessionKey) => {
    const [date, session] = sessionKey.split('_');
    try {
      const res = await API.delete('/api/allocation/session', { params: { date, session } });
      if (res.data.success) {
        message.success(res.data.message);
        fetchAllSessions();
        if (selectedSession === sessionKey) {
          setAllocations([]);
          setRoomSeats([]);
        }
      }
    } catch {
      message.error('Delete failed');
    }
  };

  const handleDelete = () => handleDeleteSession(selectedSession);"""
    content = content.replace(handle_delete_target, handle_delete_replacement)

    # 4. handleGenerate
    handle_generate_target = """const handleGenerate = async () => {
    if (!selectedSession) return message.warning('Select a session first');
    const [date, session] = selectedSession.split('_');
    setGenerating(true);
    setOtherError('');
    setSuccessMsg('');
    try {
      const res = await API.post('/api/allocation/generate', { date, session, mix_sems: mixSems });
      if (res.data.success) {
        setSuccessMsg(`✅ Seating generated successfully for ${res.data.allocated} students!`);
        setTimeout(() => setSuccessMsg(''), 3000);
        fetchAllocations(selectedSession);
      } else {
        handleGenerationError(res.data.error);
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed';
      handleGenerationError(errorMsg);
    } finally {
      setGenerating(false);
    }
  };"""
    handle_generate_replacement = """const handleGenerate = async () => {
    if (allocationMode === 'single' && !selectedSession) return message.warning('Select a session first');
    setGenerating(true);
    setOtherError('');
    setSuccessMsg('');
    try {
      if (allocationMode === 'single') {
        const [date, session] = selectedSession.split('_');
        const res = await API.post('/api/allocation/generate', { date, session, mix_sems: mixSems });
        if (res.data.success) {
          setSuccessMsg(`✅ Seating generated successfully for ${res.data.allocated} students!`);
          setTimeout(() => setSuccessMsg(''), 3000);
          fetchAllocations(selectedSession);
          fetchAllSessions();
        } else {
          handleGenerationError(res.data.error);
        }
      } else {
        const res = await API.post('/api/allocation/generate_all', { mix_sems: mixSems });
        if (res.data.success) {
          setSuccessMsg(`✅ Global seating generated successfully! ${res.data.allocated} allocations made.`);
          setTimeout(() => setSuccessMsg(''), 3000);
          setAllocations([]);
          setRoomSeats([]);
          fetchAllSessions();
        } else {
          handleGenerationError(res.data.error);
        }
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed';
      handleGenerationError(errorMsg);
    } finally {
      setGenerating(false);
    }
  };"""
    content = content.replace(handle_generate_target, handle_generate_replacement)

    # 5. handleDownloadPdf
    handle_pdf_target = """const handleDownloadPdf = async () => {
    if (!selectedSession) return;
    const [date, session] = selectedSession.split('_');
    try {
      message.loading('Generating PDF...', 1.5);
      const res = await API.get('/api/reports/session/pdf', {
        params: { date, session },
        responseType: 'blob'
      });
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const link = document.createElement('a');
      link.href = window.URL.createObjectURL(blob);
      link.download = `seating_chart_${date}_${session}.pdf`;
      link.click();
    } catch {
      message.error('Failed to download PDF');
    }
  };"""
    handle_pdf_replacement = """const handleDownloadPdf = async () => {
    if (allocationMode === 'single' && !selectedSession) return;
    try {
      message.loading('Generating PDF...', 1.5);
      let res;
      let filename;
      if (allocationMode === 'single') {
        const [date, session] = selectedSession.split('_');
        res = await API.get('/api/reports/session/pdf', {
          params: { date, session },
          responseType: 'blob'
        });
        filename = `seating_chart_${date}_${session}.pdf`;
      } else {
        res = await API.get('/api/reports/all_sessions/pdf', {
          responseType: 'blob'
        });
        filename = `seating_all_sessions.pdf`;
      }
      const blob = new Blob([res.data], { type: 'application/pdf' });
      const link = document.createElement('a');
      link.href = window.URL.createObjectURL(blob);
      link.download = filename;
      link.click();
    } catch {
      message.error('Failed to download PDF');
    }
  };"""
    content = content.replace(handle_pdf_target, handle_pdf_replacement)

    # 6. UI Update: Row and Col
    ui_target = """<Row gutter={[16, 16]} align="middle">
          <Col xs={24} md={10}>
            <Select
              placeholder="Select an exam session to allocate"
              style={{ width: '100%', height: 40 }}
              onChange={handleSessionChange}
              value={selectedSession}
              size="large"
            >
              {uniqueSessions.map(s => (
                <Select.Option key={s.key} value={s.key}>
                  {s.label}
                </Select.Option>
              ))}
            </Select>
          </Col>
          <Col xs={24} md={5}>
            <Select
              value={mixSems}
              onChange={setMixSems}
              style={{ width: '100%', height: 40 }}
              size="large"
            >
              <Select.Option value={true}>Mix Different Semesters</Select.Option>
              <Select.Option value={false}>Keep Semesters Separate</Select.Option>
            </Select>
          </Col>
          <Col>
            <Button
              type="primary"
              icon={<ThunderboltOutlined />}
              loading={generating}
              onClick={handleGenerate}
              disabled={!selectedSession || hasExamsWithoutSem}
              size="large"
              style={{ height: 40 }}
            >
              Generate Seating
            </Button>
          </Col>
          <Col>
            <Button
              type="default"
              icon={<FilePdfOutlined />}
              onClick={handleDownloadPdf}
              disabled={!selectedSession || allocations.length === 0}
              size="large"
              style={{ height: 40 }}
            >
              Download PDF
            </Button>
          </Col>
          <Col>
            <Popconfirm
              title="Clear all allocations for this session?"
              onConfirm={handleDelete}
              okText="Yes" cancelText="No"
              disabled={!selectedSession || allocations.length === 0}
            >
              <Button
                danger
                icon={<DeleteOutlined />}
                disabled={!selectedSession || allocations.length === 0}
                size="large"
                style={{ height: 40 }}
              >
                Clear Allocation
              </Button>
            </Popconfirm>
          </Col>
        </Row>"""
        
    ui_replacement = """<Row gutter={[16, 16]} align="middle">
          <Col xs={24} md={5}>
            <Select
              value={allocationMode}
              onChange={setAllocationMode}
              style={{ width: '100%', height: 40 }}
              size="large"
            >
              <Select.Option value="single">Different Seating per Day</Select.Option>
              <Select.Option value="all">Same Seating for All Days</Select.Option>
            </Select>
          </Col>
          {allocationMode === 'single' && (
            <Col xs={24} md={5}>
              <Select
                placeholder="Select session"
                style={{ width: '100%', height: 40 }}
                onChange={handleSessionChange}
                value={selectedSession}
                size="large"
              >
                {uniqueSessions.map(s => (
                  <Select.Option key={s.key} value={s.key}>
                    {s.label}
                  </Select.Option>
                ))}
              </Select>
            </Col>
          )}
          <Col xs={24} md={5}>
            <Select
              value={mixSems}
              onChange={setMixSems}
              style={{ width: '100%', height: 40 }}
              size="large"
            >
              <Select.Option value={true}>Mix Different Semesters</Select.Option>
              <Select.Option value={false}>Keep Semesters Separate</Select.Option>
            </Select>
          </Col>
          <Col>
            <Button
              type="primary"
              icon={<ThunderboltOutlined />}
              loading={generating}
              onClick={handleGenerate}
              disabled={allocationMode === 'single' ? (!selectedSession || hasExamsWithoutSem) : false}
              size="large"
              style={{ height: 40 }}
            >
              Generate Seating
            </Button>
          </Col>
          <Col>
            <Button
              type="default"
              icon={<FilePdfOutlined />}
              onClick={handleDownloadPdf}
              disabled={allocationMode === 'single' ? (!selectedSession || allocations.length === 0) : allSessions.length === 0}
              size="large"
              style={{ height: 40 }}
            >
              Download PDF
            </Button>
          </Col>
          {allocationMode === 'single' && (
            <Col>
              <Popconfirm
                title="Clear all allocations for this session?"
                onConfirm={handleDelete}
                okText="Yes" cancelText="No"
                disabled={!selectedSession || allocations.length === 0}
              >
                <Button
                  danger
                  icon={<DeleteOutlined />}
                  disabled={!selectedSession || allocations.length === 0}
                  size="large"
                  style={{ height: 40 }}
                >
                  Clear Allocation
                </Button>
              </Popconfirm>
            </Col>
          )}
        </Row>"""
    content = content.replace(ui_target, ui_replacement)

    # 7. Add Table below the Card
    table_injection_target = """{hasExamsWithoutSem && ("""
    table_replacement = """{allocationMode === 'all' && (
        <Card style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }} title="Allocated Sessions">
          {allSessions.length === 0 ? (
            <Empty description="No sessions have been allocated globally yet." />
          ) : (
            <div style={{ overflowX: 'auto' }}>
              <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
                <thead>
                  <tr>
                    <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Date</th>
                    <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Session</th>
                    <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Status</th>
                    <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Action</th>
                  </tr>
                </thead>
                <tbody>
                  {allSessions.map(sess => (
                    <tr key={sess.key}>
                      <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>{sess.date}</td>
                      <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>{sess.session === 'MN' ? 'Morning' : 'Afternoon'}</td>
                      <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}><Tag color="green">Allocated</Tag></td>
                      <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                        <Button danger size="small" onClick={() => handleDeleteSession(sess.key)}>Remove</Button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </Card>
      )}

      {hasExamsWithoutSem && ("""
    content = content.replace(table_injection_target, table_replacement)

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    refactor_frontend()
