import React, { useState, useEffect } from 'react';
import { Card, Row, Col, Select, Button, message, Popconfirm, Tag, Spin, Empty, Alert, Tabs, Modal, Statistic, Input, Typography } from 'antd';
import { ThunderboltOutlined, FilePdfOutlined, FileWordOutlined, DeleteOutlined, SearchOutlined, WarningOutlined } from '@ant-design/icons';
import { useNavigate, useLocation } from 'react-router-dom';
import axios from 'axios';

const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000' });
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

const Allocation = () => {
  const navigate = useNavigate();
  const location = useLocation();
  const [exams, setExams] = useState([]);
  const [classrooms, setClassrooms] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [allocationMode, setAllocationMode] = useState(localStorage.getItem('allocationMode') || 'single');
  const [allSessions, setAllSessions] = useState([]);
  const [mixSems, setMixSems] = useState(true);
  const [allocations, setAllocations] = useState([]);
  const [roomSeats, setRoomSeats] = useState([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [searchUsn, setSearchUsn] = useState('');

  const [isErrorModalVisible, setIsErrorModalVisible] = useState(false);
  const [extraSeatsModalVisible, setExtraSeatsModalVisible] = useState(false);
  const [extraSeatsCount, setExtraSeatsCount] = useState(0);
  const [errorModalContent, setErrorModalContent] = useState({ students: 0, available: 0 });
  const [otherError, setOtherError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');
  
  const [warningModalVisible, setWarningModalVisible] = useState(false);
  const [warningMessage, setWarningMessage] = useState('');

  const fetchExams = async () => {
    try {
      const res = await API.get('/api/exams');
      setExams(res.data.data || []);
    } catch {
      message.error('Failed to fetch exams');
    }
  };

  const fetchAllSessions = async () => {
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
  }, []);

  useEffect(() => {
    if (location.state && location.state.sessionKey) {
      setAllocationMode('single');
      setSelectedSession(location.state.sessionKey);
      fetchAllocations(location.state.sessionKey);
    }
  }, [location.state]);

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
  }, [allocationMode]);

  const fetchGlobalPattern = async () => {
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

  const fetchAllocations = async (sessionKey) => {
    if (!sessionKey) return;
    const [date, session] = sessionKey.split('_');
    setLoading(true);
    try {
      const res = await API.get('/api/allocation/session', { params: { date, session } });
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

  const handleSessionChange = (val) => {
    setSelectedSession(val);
    setOtherError('');
    setSuccessMsg('');
    fetchAllocations(val);
  };

  const handleGenerate = async () => {
    if (allocationMode === 'single' && !selectedSession) return message.warning('Select a session first');
    setGenerating(true);
    setOtherError('');
    setSuccessMsg('');
    try {
      if (allocationMode === 'single') {
        const [date, session] = selectedSession.split('_');
        const res = await API.post('/api/allocation/generate', { date, session, mix_sems: mixSems });
        if (res.data.success) {
          if (res.data.warning) {
            setWarningMessage(res.data.warning);
            setWarningModalVisible(true);
          } else {
            setSuccessMsg(`✅ Seating generated successfully for ${res.data.allocated} students!`);
            setTimeout(() => setSuccessMsg(''), 3000);
          }
          fetchAllocations(selectedSession);
          fetchAllSessions();
        } else {
          handleGenerationError(res.data.error, res.data.extra_seats);
        }
      } else {
        const res = await API.post('/api/allocation/generate_all', { mix_sems: mixSems });
        if (res.data.success) {
          if (res.data.warning) {
            setWarningMessage(res.data.warning);
            setWarningModalVisible(true);
          } else {
            setSuccessMsg(`✅ Global seating generated successfully! ${res.data.allocated} allocations made.`);
            setTimeout(() => setSuccessMsg(''), 3000);
          }
          fetchAllSessions();
          fetchGlobalPattern();
        } else {
          handleGenerationError(res.data.error, res.data.extra_seats);
        }
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed';
      const extraSeats = err.response?.data?.extra_seats;
      handleGenerationError(errorMsg, extraSeats);
    } finally {
      setGenerating(false);
    }
  };

  const handleGenerationError = (errorMsg, extraSeats) => {
    const match = errorMsg.match(/Students:\s*(\d+),\s*Available:\s*(\d+)/i);
    if (match) {
      const x = parseInt(match[1], 10);
      const y = parseInt(match[2], 10);
      setErrorModalContent({ students: x, available: y });
      setIsErrorModalVisible(true);
    } else if (extraSeats !== undefined && extraSeats > 0) {
      setExtraSeatsCount(extraSeats);
      setExtraSeatsModalVisible(true);
    } else {
      setOtherError(errorMsg);
    }
  };

  const handleDragStart = (e, allocationId) => {
    e.dataTransfer.setData('text/plain', String(allocationId));
  };

  const handleDrop = async (e, targetSeatId) => {
    e.preventDefault();
    const allocationIdStr = e.dataTransfer.getData('text/plain');
    if (!allocationIdStr) return;
    const allocationId = parseInt(allocationIdStr, 10);

    try {
      const res = await API.put('/api/allocation/move', {
        allocation_id: allocationId,
        target_seat_id: targetSeatId,
        mode: allocationMode
      });
      if (res.data.success) {
        message.success('Seat swapped successfully');
        if (allocationMode === 'all') {
          fetchGlobalPattern();
        } else {
          fetchAllocations(selectedSession);
        }
      } else {
        message.error(res.data.error);
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to move seat');
    }
  };

  const handleDeleteSession = async (sessionKey) => {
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

  const handleDelete = () => handleDeleteSession(selectedSession);

  const handleClearAll = async () => {
    try {
      // Delete all sessions one by one
      await Promise.all(allSessions.map(sess => {
        const [date, session] = sess.key.split('_');
        return API.delete('/api/allocation/session', { params: { date, session } });
      }));
      message.success('All allocations cleared successfully');
      fetchAllSessions();
      setAllocations([]);
      setRoomSeats([]);
    } catch {
      message.error('Failed to clear all allocations');
    }
  };

  const handleDownloadPdf = async () => {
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
  };

  const handleDownloadWord = async () => {
    if (allocationMode === 'single' && !selectedSession) return;
    try {
      message.loading('Generating Word Doc...', 1.5);
      let res;
      let filename;
      if (allocationMode === 'single') {
        const [date, session] = selectedSession.split('_');
        res = await API.get('/api/reports/session/word', {
          params: { date, session },
          responseType: 'blob'
        });
        filename = `seating_chart_${date}_${session}.docx`;
      } else {
        res = await API.get('/api/reports/all_sessions/word', {
          responseType: 'blob'
        });
        filename = `seating_all_sessions.docx`;
      }
      const blob = new Blob([res.data], { type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document' });
      const link = document.createElement('a');
      link.href = window.URL.createObjectURL(blob);
      link.download = filename;
      link.click();
    } catch {
      message.error('Failed to download Word Document');
    }
  };

  const uniqueSessions = [];
  const seenSessions = new Set();
  // Build a set of already-allocated session keys
  const allocatedSessionKeys = new Set(allSessions.map(s => s.key));
  exams.forEach(e => {
    const key = `${e.date}_${e.session || 'MN'}`;
    if (!seenSessions.has(key)) {
      seenSessions.add(key);
      uniqueSessions.push({
        key,
        date: e.date,
        session: e.session || 'MN',
        label: `${e.date} (${(e.session === 'MN' || e.session === 'FN') ? 'AM' : 'PM'})`
      });
    }
  });
  uniqueSessions.sort((a, b) => {
    if (a.date !== b.date) return a.date.localeCompare(b.date);
    if (a.session === 'MN' && b.session !== 'MN') return -1;
    if (a.session !== 'MN' && b.session === 'MN') return 1;
    return a.session.localeCompare(b.session);
  });
  // Filter out sessions that already have allocations
  const availableSessions = uniqueSessions.filter(s => !allocatedSessionKeys.has(s.key));

  const selectedSessionExams = selectedSession
    ? exams.filter(e => {
        const [date, session] = selectedSession.split('_');
        return e.date === date && (e.session || 'MN') === session;
      })
    : [];

  const hasExamsWithoutSem = selectedSessionExams.some(e => e.sem === null || e.sem === undefined);

  const uniqueBranches = Array.from(new Set(allocations.map(a => a.branch).filter(Boolean)));
  const colorsList = ['#1890ff', '#52c41a', '#fa8c16', '#722ed1', '#eb2f96'];
  const getBranchColor = (branch) => {
    if (!branch) return '#d9d9d9';
    const idx = uniqueBranches.indexOf(branch);
    if (idx !== -1) {
      return colorsList[idx % colorsList.length];
    }
    return '#d9d9d9';
  };

  const roomsUsed = Array.from(new Set(allocations.map(a => a.room_id).filter(Boolean))).length;
  const uniqueRooms = Array.from(
    new Map(
      allocations
        .filter(a => a.room_id)
        .map(a => [a.room_id, a.room_number || `Room ${a.room_id}`])
    )
  ).sort((a, b) => a[1].localeCompare(b[1], undefined, { numeric: true }));

  const renderColumnGroup = (roomConfig, type, startBench, count) => {
    const benches = [];
    const spb = roomConfig.seats_per_bench || 2;
    const isLab = roomConfig.room_number.toLowerCase().includes('lab');

    for (let i = 0; i < count; i++) {
      const benchNum = startBench + i;
      benches.push(
        <div key={benchNum} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
          <div style={{ width: 35, fontWeight: 'bold', fontSize: 12, color: '#8c8c8c', textAlign: 'right' }}>
            B{benchNum}
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            {Array.from({ length: spb }).map((_, idx) => {
              const seatPos = idx + 1;
              const seatAlloc = allocations.find(
                a => a.room_id === roomConfig.room_id &&
                  a.bench_number === benchNum &&
                  a.seat_position === seatPos
              );
              const usn = seatAlloc?.usn || '';
              const branch = seatAlloc?.branch || '';
              const subject = seatAlloc?.subject || '';
              const displayName = usn || '—';
              const isHighlighted = searchUsn && usn && usn.toUpperCase().includes(searchUsn);
              const bgColor = usn ? getBranchColor(branch) : '#f5f5f5';

              const seatObj = roomSeats.find(
                s => s.room_id === roomConfig.room_id &&
                  s.bench_number === benchNum &&
                  s.seat_position === seatPos
              );
              const seatId = seatObj?.seat_id;

              const seatDiv = (
                <div
                  key={seatPos}
                  draggable={!!usn}
                  onDragStart={(e) => usn && handleDragStart(e, seatAlloc.allocation_id)}
                  onDragOver={(e) => e.preventDefault()}
                  onDrop={(e) => seatId && handleDrop(e, seatId)}
                  style={{
                    width: 90,
                    height: 42,
                    border: isHighlighted ? '2px dashed #fadb14' : '1px solid #d9d9d9',
                    borderRadius: 6,
                    backgroundColor: isHighlighted ? '#fffb8f' : bgColor,
                    color: isHighlighted ? '#000000' : (usn ? '#ffffff' : '#bfbfbf'),
                    display: 'flex',
                    flexDirection: 'column',
                    justifyContent: 'center',
                    alignItems: 'center',
                    boxShadow: usn ? '0 2px 4px rgba(0,0,0,0.1)' : 'none',
                    transition: 'all 0.3s',
                    cursor: usn ? 'grab' : 'default'
                  }}
                  title={usn ? `${usn} - ${seatAlloc.student_name} (${branch})` : 'Empty Seat'}
                >
                  {usn ? (
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', lineHeight: '1.2', width: '100%', padding: '0 2px' }}>
                      <span style={{ fontSize: '10.5px', fontWeight: 'bold', whiteSpace: 'nowrap', letterSpacing: '-0.2px' }}>{displayName}</span>
                      <span style={{ fontSize: '9px', opacity: 0.85, marginTop: 2, whiteSpace: 'nowrap' }}>{subject}</span>
                    </div>
                  ) : (
                    <span style={{ fontSize: '12px' }}>—</span>
                  )}
                </div>
              );

              if (isLab && idx < spb - 1) {
                  return (
                      <React.Fragment key={`frag-${seatPos}`}>
                          {seatDiv}
                          <div style={{
                            width: 90,
                            height: 42,
                            border: '1px dashed #e8e8e8',
                            borderRadius: 6,
                            backgroundColor: '#fafafa',
                            color: '#d9d9d9',
                            display: 'flex',
                            justifyContent: 'center',
                            alignItems: 'center'
                          }}>
                              <span style={{ fontSize: '12px' }}>—</span>
                          </div>
                      </React.Fragment>
                  );
              }

              if (spb === 2 && idx === 0) {
                return (
                  <React.Fragment key={`group-${seatPos}`}>
                    {seatDiv}
                    <div style={{
                      width: 90,
                      height: 42,
                      border: '1px dashed #e8e8e8',
                      borderRadius: 6,
                      backgroundColor: '#fafafa',
                      color: '#d9d9d9',
                      display: 'flex',
                      justifyContent: 'center',
                      alignItems: 'center'
                    }}>
                      <span style={{ fontSize: '12px' }}>—</span>
                    </div>
                  </React.Fragment>
                );
              }
              
              return seatDiv;
            })}
          </div>
        </div>
      );
    }

    return (
      <div style={{ display: 'flex', flexDirection: 'column', gap: 6 }}>
        <div style={{ textAlign: 'center', fontWeight: 'bold', marginBottom: 16, fontSize: 14, color: '#262626', backgroundColor: '#fafafa', padding: '6px 12px', borderRadius: 4, border: '1px solid #f0f0f0' }}>
          {type === 'LEFT' && 'COLUMN 1 (Left)'}
          {type === 'MIDDLE' && 'COLUMN 2 (Middle)'}
          {type === 'RIGHT' && 'COLUMN 3 (Right)'}
        </div>
        {benches}
      </div>
    );
  };

  const renderRoomGrid = (roomId) => {
    const roomConfig = classrooms.find(c => c.room_id === parseInt(roomId, 10));
    if (!roomConfig) return null;

    const isLab = roomConfig.room_number.toLowerCase().includes('lab');
    const L = roomConfig.left_benches || 0;
    const M = roomConfig.middle_benches || 0;
    const R = isLab ? 0 : (roomConfig.right_benches || 0);

    return (
      <div style={{ display: 'flex', justifyContent: 'flex-start', gap: 40, padding: '24px 16px', overflowX: 'auto', backgroundColor: '#ffffff', borderRadius: 8, border: '1px solid #f0f0f0' }}>
        {renderColumnGroup(roomConfig, 'LEFT', 1, L)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'MIDDLE', L + 1, M)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'RIGHT', L + M + 1, R)}
      </div>
    );
  };

  return (
    <div style={{ padding: 24, background: '#f5f7fa', minHeight: '100vh' }}>
      <h2 style={{ marginBottom: 24, fontSize: 24, fontWeight: 600 }}>Seating Allocation</h2>

      <Card style={{ marginBottom: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.06)' }}>
        <Row gutter={[16, 16]} align="middle">
          <Col xs={24} md={5}>
            <Select
              value={allocationMode}
              onChange={(v) => { setAllocationMode(v); localStorage.setItem('allocationMode', v); }}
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
                {availableSessions.map(s => (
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
          <Col>
            <Button
              type="default"
              icon={<FileWordOutlined />}
              onClick={handleDownloadWord}
              disabled={allocationMode === 'single' ? (!selectedSession || allocations.length === 0) : allSessions.length === 0}
              size="large"
              style={{ height: 40, color: '#1890ff', borderColor: '#1890ff' }}
            >
              Download Word
            </Button>
          </Col>

        </Row>
        
        {successMsg && (
          <Alert
            message={successMsg}
            type="success"
            showIcon
            style={{ marginTop: 16 }}
          />
        )}
        
        {otherError && (
          <Alert
            message={otherError}
            type="error"
            showIcon
            style={{ marginTop: 16 }}
          />
        )}
      </Card>

      {allocationMode === 'all' && (
        <Card
          style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }}
          title="Allocated Sessions"
          extra={
            allSessions.length > 0 ? (
              <Popconfirm
                title="Clear ALL session allocations? This cannot be undone."
                onConfirm={handleClearAll}
                okText="Yes, Clear All"
                cancelText="Cancel"
                okButtonProps={{ danger: true }}
              >
                <Button danger size="small" icon={<DeleteOutlined />}>
                  Clear All
                </Button>
              </Popconfirm>
            ) : null
          }
        >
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
                      <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>{(sess.session === 'MN' || sess.session === 'FN') ? 'AM' : 'PM'}</td>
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

      {hasExamsWithoutSem && (
        <Alert
          message="Semester Configuration Required"
          description={
            <div>
              <p>Some exams scheduled in this session do not have a semester assigned (this happens when importing a timetable).</p>
              <p>Please set their semesters below before generating seating:</p>
              <div style={{ marginTop: 12, background: '#fff', padding: 12, borderRadius: 6, border: '1px solid #ffe58f' }}>
                {selectedSessionExams.filter(e => e.sem === null || e.sem === undefined).map(e => (
                  <div key={e.id} style={{ marginBottom: 8, display: 'flex', alignItems: 'center', gap: 12 }}>
                    <span style={{ fontWeight: 'bold', minWidth: 200 }}>{e.subject} ({e.branch}):</span>
                    <Select
                      placeholder="Assign Semester"
                      style={{ width: 150 }}
                      onChange={async (val) => {
                        try {
                          await API.put(`/api/exams/${e.id}`, { sem: val });
                          message.success(`Assigned Sem ${val} to ${e.subject}`);
                          fetchExams();
                        } catch {
                          message.error('Failed to assign semester');
                        }
                      }}
                    >
                      {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
                        <Select.Option key={s} value={s}>Sem {s}</Select.Option>
                      ))}
                    </Select>
                  </div>
                ))}
              </div>
            </div>
          }
          type="warning"
          showIcon
          style={{ marginBottom: 24 }}
        />
      )}

      {selectedSession && !hasExamsWithoutSem && selectedSessionExams.length > 0 && (
        <Card style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }} title="Session Details"
          extra={
            allocations.length > 0 && allocationMode === 'single' ? (
              <Popconfirm
                title="Clear all allocations for this session?"
                onConfirm={handleDelete}
                okText="Yes" cancelText="No"
              >
                <Button danger icon={<DeleteOutlined />} size="small">
                  Clear Allocation
                </Button>
              </Popconfirm>
            ) : null
          }
        >
          <Row gutter={[16, 16]}>
            <Col xs={12} sm={6}>
              <Statistic title="Session Date" value={selectedSession.split('_')[0]} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Session Time" value={(selectedSession.split('_')[1] === 'MN' || selectedSession.split('_')[1] === 'FN') ? 'AM' : 'PM'} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Allocated Students" value={allocations.length} />
            </Col>
            <Col xs={12} sm={6}>
              <Statistic title="Rooms Used" value={roomsUsed} />
            </Col>
          </Row>
          <div style={{ marginTop: 12 }}>
            <b>Exams in this session:</b>{' '}
            {selectedSessionExams.map(e => (
              <Tag key={e.id} color="purple">
                {e.subject} (Sem {e.sem} - {e.branch})
              </Tag>
            ))}
          </div>
        </Card>
      )}

      <Spin spinning={loading}>
        {allocations.length > 0 ? (
          <Card style={{ boxShadow: '0 2px 8px rgba(0,0,0,0.06)' }}>
            <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: 24, flexWrap: 'wrap', gap: 16 }}>
              <div style={{ display: 'flex', gap: 12, flexWrap: 'wrap', alignItems: 'center' }}>
                <span style={{ fontWeight: 'bold', color: '#595959' }}>Branch Colors:</span>
                {uniqueBranches.map(branch => (
                  <Tag key={branch} color={getBranchColor(branch)} style={{ color: '#fff', fontWeight: 'bold', padding: '4px 10px', borderRadius: 4 }}>
                    {branch}
                  </Tag>
                ))}
              </div>
              <div>
                <Input
                  placeholder="Search USN to highlight"
                  prefix={<SearchOutlined style={{ color: '#bfbfbf' }} />}
                  value={searchUsn}
                  onChange={e => {
                    const val = e.target.value.toUpperCase();
                    setSearchUsn(val);
                    if (val && val.length >= 3) {
                      const foundAlloc = allocations.find(a => a.usn && a.usn.toUpperCase().includes(val));
                      if (foundAlloc && foundAlloc.room_id) {
                        // We will use a custom event to tell Tabs to switch if needed
                        window.dispatchEvent(new CustomEvent('switchTab', { detail: foundAlloc.room_id.toString() }));
                      }
                    }
                  }}
                  style={{ width: 280, height: 38, borderRadius: 6 }}
                  allowClear
                />
              </div>
            </div>

            {uniqueRooms.length > 1 ? (
              <TabsSwitcher uniqueRooms={uniqueRooms} renderRoomGrid={renderRoomGrid} />
            ) : (
              uniqueRooms.length === 1 && renderRoomGrid(uniqueRooms[0][0])
            )}
          </Card>
        ) : (
          selectedSession && !hasExamsWithoutSem && (
            <div style={{ marginTop: 16 }}>
              <Empty description="No allocation found for this session. Click Generate Seating to create one." />
            </div>
          )
        )}
      </Spin>

      <Modal
        centered
        footer={null}
        width={480}
        open={extraSeatsModalVisible}
        onCancel={() => setExtraSeatsModalVisible(false)}
      >
        <div style={{ textAlign: 'center', padding: '20px 0' }}>
          <div style={{ 
            width: 64, height: 64, borderRadius: '50%', background: '#fff1f0', 
            display: 'flex', alignItems: 'center', justifyContent: 'center', 
            margin: '0 auto 16px' 
          }}>
            <WarningOutlined style={{ fontSize: 32, color: '#ff4d4f' }} />
          </div>
          <Typography.Title level={4} style={{ fontWeight: 600, marginTop: 0 }}>
            Not Enough Seats Available
          </Typography.Title>
          <div style={{ fontSize: 15, color: '#595959', lineHeight: 1.6, marginBottom: 24 }}>
            All remaining students have the same exam, so middle seats would be left empty.{' '}
            <strong style={{ color: '#ff4d4f' }}>{extraSeatsCount}</strong> extra seats are required. Add more rooms/benches or mix exams.
          </div>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 12 }}>
            <Button size="large" onClick={() => setExtraSeatsModalVisible(false)}>
              Close
            </Button>
            <Button size="large" type="primary" danger onClick={() => {
              setExtraSeatsModalVisible(false);
              navigate('/classrooms');
            }}>
              Go to Classrooms
            </Button>
          </div>
        </div>
      </Modal>

      <Modal
        centered
        title={<span style={{ color: '#ff4d4f', fontSize: 18, fontWeight: 'bold' }}>⚠️ Not Enough Seats!</span>}
        open={isErrorModalVisible}
        onCancel={() => setIsErrorModalVisible(false)}
        footer={[
          <Button key="cancel" size="large" onClick={() => setIsErrorModalVisible(false)}>
            Cancel
          </Button>,
          <Button key="go" type="primary" size="large" onClick={() => {
            setIsErrorModalVisible(false);
            navigate('/classrooms');
          }}>
            Go to Classrooms
          </Button>
        ]}
      >
        <div style={{ padding: '12px 0' }}>
          <Alert 
            type="error" 
            message="Cannot generate seating arrangement." 
            style={{ marginBottom: 16, fontWeight: 'bold' }} 
          />
          <Card size="small" style={{ marginBottom: 16, background: '#fafafa' }}>
            <p style={{ margin: '4px 0', fontSize: 15 }}>Students to seat: <strong>{errorModalContent.students}</strong></p>
            <p style={{ margin: '4px 0', fontSize: 15 }}>Available seats: <strong>{errorModalContent.available}</strong></p>
            <p style={{ margin: '8px 0 4px', fontSize: 15, color: '#ff4d4f', fontWeight: 'bold' }}>
              Seats needed: {errorModalContent.students} - {errorModalContent.available} = {errorModalContent.students - errorModalContent.available} more seats required
            </p>
          </Card>
          <p style={{ fontSize: 15, color: '#595959', marginBottom: 16 }}>
            Please add <strong>{errorModalContent.students - errorModalContent.available}</strong> more seats by adding a new classroom before generating the seating arrangement.
          </p>
          
          {classrooms.length > 0 && (
            <div>
              <p style={{ fontWeight: 'bold', marginBottom: 8 }}>Current classrooms:</p>
              <div style={{ maxHeight: 150, overflowY: 'auto', border: '1px solid #f0f0f0', borderRadius: 4, padding: 8 }}>
                {classrooms.map(c => (
                  <div key={c.room_id} style={{ display: 'flex', justifyContent: 'space-between', borderBottom: '1px solid #f0f0f0', padding: '4px 0' }}>
                    <span>Room {c.room_number}:</span>
                    <strong>{c.capacity} seats</strong>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>
      </Modal>

      <Modal
        title={<span style={{ color: '#faad14', fontSize: 18, fontWeight: 'bold' }}>⚠️ Warning: Low Capacity Room</span>}
        open={warningModalVisible}
        onCancel={() => {
            setWarningModalVisible(false);
            setSuccessMsg(`✅ Seating generated successfully!`);
            setTimeout(() => setSuccessMsg(''), 3000);
        }}
        footer={[
          <Button key="cancel" size="large" onClick={() => {
            setWarningModalVisible(false);
            setSuccessMsg(`✅ Seating generated successfully!`);
            setTimeout(() => setSuccessMsg(''), 3000);
          }}>
            No, Continue
          </Button>,
          <Button key="go" type="primary" size="large" onClick={async () => {
            setWarningModalVisible(false);
            if (allocationMode === 'single') {
              await handleDeleteSession(selectedSession);
            } else {
              await handleClearAll();
            }
            navigate('/classrooms');
          }}>
            Yes, Add Extra Benches
          </Button>
        ]}
      >
        <p style={{ fontSize: 15 }}>{warningMessage}</p>
      </Modal>
    </div>
  );
};

const TabsSwitcher = ({ uniqueRooms, renderRoomGrid }) => {
  const [activeTab, setActiveTab] = useState(uniqueRooms[0][0].toString());

  useEffect(() => {
    const handleSwitch = (e) => {
      if (e.detail) {
        setActiveTab(e.detail);
      }
    };
    window.addEventListener('switchTab', handleSwitch);
    return () => window.removeEventListener('switchTab', handleSwitch);
  }, []);

  return (
    <Tabs activeKey={activeTab} onChange={setActiveTab} type="card">
      {uniqueRooms.map(([roomId, roomNum]) => (
        <Tabs.TabPane tab={roomNum} key={roomId.toString()}>
          {renderRoomGrid(roomId)}
        </Tabs.TabPane>
      ))}
    </Tabs>
  );
};

export default Allocation;
