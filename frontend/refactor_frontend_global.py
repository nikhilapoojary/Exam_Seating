import os

def refactor_frontend():
    file_path = 'c:\\Exam_Seating\\frontend\\src\\pages\\Allocation.jsx'
    with open(file_path, 'r', encoding='utf-8') as f:
        content = f.read()

    # 1. Remove "View Map" button
    target_view_map = """                        <Button type="primary" size="small" style={{ marginRight: 8 }} onClick={() => { setSelectedSession(sess.key); fetchAllocations(sess.key); }}>View Map</Button>"""
    content = content.replace(target_view_map, "")

    # 2. Add fetchGlobalPattern
    target_fetch_alloc = """const fetchAllocations = async (sessionKey) => {"""
    replacement_fetch_global = """const fetchGlobalPattern = async () => {
    setLoading(true);
    try {
      const res = await API.get('/api/allocation/global_pattern');
      if (res.data.success) {
        setAllocations(res.data.data || []);
        setRoomSeats(res.data.seats || []);
      } else {
        setAllocations([]);
        setRoomSeats([]);
      }
    } catch {
      setAllocations([]);
      setRoomSeats([]);
    } finally {
      setLoading(false);
    }
  };

  const fetchAllocations = async (sessionKey) => {"""
    content = content.replace(target_fetch_alloc, replacement_fetch_global)

    # 3. Call fetchGlobalPattern after generate_all
    target_generate_all = """          const sessionsRes = await API.get('/api/allocation/all_sessions');
          if (sessionsRes.data.success && sessionsRes.data.data.length > 0) {
            setAllSessions(sessionsRes.data.data);
            const firstKey = sessionsRes.data.data[0].key;
            setSelectedSession(firstKey);
            fetchAllocations(firstKey);
          } else {
            setAllocations([]);
            setRoomSeats([]);
            setAllSessions([]);
          }"""
    replacement_generate_all = """          fetchAllSessions();
          fetchGlobalPattern();"""
    content = content.replace(target_generate_all, replacement_generate_all)

    # 4. Also call fetchGlobalPattern if they switch to 'all' mode?
    # Or just call it in useEffect if mode is all. Let's add an effect for mode change
    target_useEffect = """useEffect(() => {
    fetchExams();
    API.get('/api/classrooms').then(res => setClassrooms(res.data.data || []));
    fetchAllSessions();
  }, []);"""
    replacement_useEffect = """useEffect(() => {
    fetchExams();
    API.get('/api/classrooms').then(res => setClassrooms(res.data.data || []));
    fetchAllSessions();
  }, []);

  useEffect(() => {
    if (allocationMode === 'all') {
      fetchGlobalPattern();
    } else if (allocationMode === 'single') {
      if (selectedSession) {
        fetchAllocations(selectedSession);
      } else {
        setAllocations([]);
        setRoomSeats([]);
      }
    }
  }, [allocationMode]);"""
    content = content.replace(target_useEffect, replacement_useEffect)

    # 5. Fix UI Grid conditions
    target_ui_grid_start = """      {selectedSession && !hasExamsWithoutSem && selectedSessionExams.length > 0 && (
        <Card style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }} title="Session Details">
          <Row gutter={[16, 16]}>
            <Col xs={12} sm={6}>
              <Statistic title="Session Date" value={selectedSession.split('_')[0]} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Session Time" value={selectedSession.split('_')[1] === 'MN' ? 'Morning (MN)' : 'Afternoon (AN)'} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Allocated Students" value={allocations.length} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Rooms Used" value={new Set(allocations.map(a => a.room_id)).size} />
            </Col>
          </Row>"""
    
    replacement_ui_grid_start = """      {((allocationMode === 'single' && selectedSession && !hasExamsWithoutSem && selectedSessionExams.length > 0) || (allocationMode === 'all' && allocations.length > 0)) && (
        <Card style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }} title={allocationMode === 'single' ? "Session Details" : "Global Seating Arrangement"}>
          {allocationMode === 'single' ? (
            <Row gutter={[16, 16]}>
              <Col xs={12} sm={6}>
                <Statistic title="Session Date" value={selectedSession.split('_')[0]} />
              </Col>
              <Col xs={12} sm={6}>
                <Statistic title="Session Time" value={selectedSession.split('_')[1] === 'MN' ? 'Morning (MN)' : 'Afternoon (AN)'} />
              </Col>
              <Col xs={12} sm={6}>
                <Statistic title="Allocated Students" value={allocations.length} />
              </Col>
              <Col xs={12} sm={6}>
                <Statistic title="Rooms Used" value={new Set(allocations.map(a => a.room_id)).size} />
              </Col>
            </Row>
          ) : (
            <Row gutter={[16, 16]}>
              <Col xs={12} sm={6}>
                <Statistic title="Total Allocated Students" value={allocations.length} />
              </Col>
              <Col xs={12} sm={6}>
                <Statistic title="Rooms Used" value={new Set(allocations.map(a => a.room_id)).size} />
              </Col>
            </Row>
          )}"""
    content = content.replace(target_ui_grid_start, replacement_ui_grid_start)
    
    # 6. Ensure the room grid doesn't try to access undefined subjects
    # The Grid render already handles this (it just displays `a.exam.subject` which we spoofed to Branch - Sem)
    # Wait, in the frontend, `subject_name` or `subject`? The backend returns `subject`.
    # Let's check `renderColumnGroup` for `subject` or `subject_name`.
    # The backend returns `subject` -> we use `const subject = seatAlloc.subject || 'N/A';`

    with open(file_path, 'w', encoding='utf-8') as f:
        f.write(content)

if __name__ == '__main__':
    refactor_frontend()
