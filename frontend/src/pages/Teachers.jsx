import React, { useState, useEffect } from 'react';
import { Card, Upload, message, Button, Table, Select, Space, Typography, Tag, Popconfirm, Row, Col, Avatar, Drawer } from 'antd';
import { InboxOutlined, FilePdfOutlined, SyncOutlined, CalendarOutlined, DeleteOutlined } from '@ant-design/icons';
import axios from 'axios';

const { Title, Text } = Typography;
const { Dragger } = Upload;

const API = axios.create({ baseURL: 'http://localhost:5000' });

export default function Teachers() {
  const [allocationMode, setAllocationMode] = useState('single');
  const [sessions, setSessions] = useState([]);
  const [selectedSession, setSelectedSession] = useState(null);
  const [teachers, setTeachers] = useState([]);
  const [duties, setDuties] = useState([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [isDrawerVisible, setIsDrawerVisible] = useState(false);
  const [selectedGroup, setSelectedGroup] = useState(null);

  const groupedDuties = React.useMemo(() => {
    if (allocationMode !== 'all') return [];
    const groups = {};
    sessions.forEach(s => {
      groups[s.key] = { session_key: s.key, duties: [] };
    });
    duties.forEach(duty => {
      const key = duty.session_key || 'Unknown';
      if (!groups[key]) {
        groups[key] = { session_key: key, duties: [] };
      }
      groups[key].duties.push(duty);
    });
    return Object.values(groups).sort((a, b) => a.session_key.localeCompare(b.session_key));
  }, [duties, sessions, allocationMode]);

  const handleViewDuties = (group) => {
    setSelectedGroup(group);
    setIsDrawerVisible(true);
  };

  useEffect(() => {
    const mode = localStorage.getItem('allocationMode') || 'single';
    setAllocationMode(mode);
    fetchTeachers();
    fetchSessions();
    if (mode === 'all') {
      fetchDuties('GLOBAL');
    }
  }, []);

  useEffect(() => {
    if (allocationMode === 'single' && selectedSession) {
      fetchDuties(selectedSession);
    }
  }, [selectedSession, allocationMode]);

  const fetchTeachers = async () => {
    try {
      const res = await API.get('/api/teachers');
      setTeachers(res.data);
    } catch {
      message.error('Failed to fetch teachers');
    }
  };

  const fetchSessions = async () => {
    try {
      const res = await API.get('/api/allocation/all_sessions');
      const sessionsList = res.data.data || [];
      const uniqueSessions = sessionsList.map(s => ({
        key: s.key,
        date: s.date,
        session: s.session,
        label: `${s.date} - ${s.session === 'MN' ? 'Morning' : 'Afternoon'}`
      }));
      
      uniqueSessions.sort((a, b) => {
        if (a.date !== b.date) return a.date.localeCompare(b.date);
        // Sort MN before AN
        if (a.session === 'MN' && b.session !== 'MN') return -1;
        if (a.session !== 'MN' && b.session === 'MN') return 1;
        return a.session.localeCompare(b.session);
      });
      
      setSessions(uniqueSessions);
      if (uniqueSessions.length > 0 && !selectedSession) {
        setSelectedSession(uniqueSessions[0].key);
      }
    } catch {
      message.error('Failed to fetch allocated sessions');
    }
  };

  const fetchDuties = async (sessionKey) => {
    setLoading(true);
    try {
      const res = await API.get('/api/invigilation', { params: { session_key: sessionKey } });
      setDuties(res.data);
    } catch {
      message.error('Failed to fetch invigilation duties');
    } finally {
      setLoading(false);
    }
  };

  const handleGenerate = async () => {
    const sessionKey = allocationMode === 'all' ? 'GLOBAL' : selectedSession;
    if (allocationMode === 'single' && !sessionKey) {
      message.warning('Please select a session first');
      return;
    }

    setGenerating(true);
    try {
      const res = await API.post('/api/invigilation/allocate', {
        mode: allocationMode,
        session_key: sessionKey
      });
      if (res.data.success) {
        message.success(res.data.message);
        fetchDuties(sessionKey);
      } else {
        message.error(res.data.error);
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to allocate invigilators');
    } finally {
      setGenerating(false);
    }
  };

  const handleAllocateSingleSession = async (sessionKey) => {
    setGenerating(true);
    try {
      const res = await API.post('/api/invigilation/allocate', {
        mode: 'single',
        session_key: sessionKey
      });
      if (res.data.success) {
        message.success(res.data.message);
        if (allocationMode === 'all') {
          fetchDuties('GLOBAL');
        } else {
          fetchDuties(selectedSession);
        }
      } else {
        message.error(res.data.error);
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to allocate invigilators');
    } finally {
      setGenerating(false);
    }
  };

  const handleEditTeacher = async (dutyId, newTeacherId) => {
    try {
      const res = await API.put(`/api/invigilation/${dutyId}`, { teacher_id: newTeacherId });
      if (res.data.success) {
        message.success('Invigilator updated manually');
        const sessionKey = allocationMode === 'all' ? 'GLOBAL' : selectedSession;
        fetchDuties(sessionKey);
      }
    } catch {
      message.error('Failed to update invigilator');
    }
  };

  const handleDeleteSession = async (sessionKey) => {
    try {
      const res = await API.delete(`/api/invigilation/session/${sessionKey}`);
      if (res.data.success) {
        message.success(`Removed ${res.data.deleted_count} invigilation duties for session ${sessionKey.replace('_', ' ')}.`);
        if (allocationMode === 'all') {
          await fetchDuties('GLOBAL');
        } else {
          await fetchDuties(selectedSession);
        }
      }
    } catch {
      message.error('Failed to remove invigilation duties for this session');
    }
  };

  const handleDownloadPdf = () => {
    const sessionKey = allocationMode === 'all' ? 'GLOBAL' : selectedSession;
    if (!sessionKey || duties.length === 0) {
      message.warning('No invigilation duties to download for this session.');
      return;
    }
    window.open(`http://localhost:5000/api/reports/invigilation/pdf?session_key=${sessionKey}`, '_blank');
  };

  const handleDeleteTeacher = async (teacherId) => {
    try {
      const res = await API.delete(`/api/teachers/${teacherId}`);
      if (res.data.success) {
        message.success('Teacher deleted successfully');
        fetchTeachers();
        const sessionKey = allocationMode === 'all' ? 'GLOBAL' : selectedSession;
        if (sessionKey) fetchDuties(sessionKey);
      }
    } catch {
      message.error('Failed to delete teacher');
    }
  };

  const uploadProps = {
    name: 'file',
    multiple: false,
    action: 'http://localhost:5000/api/teachers/upload',
    onChange(info) {
      const { status } = info.file;
      if (status === 'done') {
        if (info.file.response && info.file.response.success === false) {
          message.error(info.file.response.error || 'Upload failed due to an unknown backend error.');
        } else {
          message.success(`${info.file.name} uploaded successfully.`);
          fetchTeachers();
        }
      } else if (status === 'error') {
        const errorMsg = info.file.response?.error || info.file.error?.message || `${info.file.name} upload failed.`;
        message.error(errorMsg);
      }
    },
    showUploadList: false,
  };

  const columns = [
    ...(allocationMode === 'all' ? [{
      title: 'Session',
      dataIndex: 'session_key',
      key: 'session_key',
      width: '20%',
      render: (text) => text ? text.replace('_', ' - ') : 'Unknown'
    }] : []),
    {
      title: 'Room Number',
      dataIndex: 'room_number',
      key: 'room_number',
      width: allocationMode === 'all' ? '20%' : '30%',
      render: (_, record) => record.room?.room_number || record.room_number || 'N/A'
    },
    {
      title: 'Assigned Teacher / Invigilator',
      key: 'teacher',
      render: (_, record) => {
        const assignedTeacherIdsInSession = duties
          .filter(d => d.session_key === record.session_key && d.id !== record.id && d.teacher_id)
          .map(d => d.teacher_id);
          
        return (
          <Select
            showSearch
            style={{ width: '100%' }}
            value={record.teacher_id}
            onChange={(val) => handleEditTeacher(record.id, val)}
            filterOption={(input, option) => (option?.label ?? '').toLowerCase().includes(input.toLowerCase())}
            options={teachers
              .filter(t => !assignedTeacherIdsInSession.includes(t.teacher_id))
              .map(t => {
                let init = t.email || '';
                if (init.includes('@example.com')) {
                  init = init.split('@')[0].toUpperCase();
                }
                return { value: t.teacher_id, label: `${t.name} (${init})` };
              })
            }
          />
        );
      },
    }
  ];

  const teacherColumns = [
    {
      title: 'ID',
      key: 'id',
      width: '10%',
      render: (text, record, index) => index + 1,
    },
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
      width: '40%',
    },
    {
      title: 'Initials',
      key: 'initials',
      width: '30%',
      render: (_, record) => {
        let init = record.email || '';
        if (init.includes('@example.com')) {
          init = init.split('@')[0].toUpperCase();
        }
        return init;
      }
    },
    {
      title: 'Action',
      key: 'action',
      render: (_, record) => (
        <Popconfirm
          title="Delete this teacher?"
          onConfirm={() => handleDeleteTeacher(record.teacher_id)}
          okText="Yes"
          cancelText="No"
        >
          <Button danger type="text">Remove</Button>
        </Popconfirm>
      ),
    }
  ];

  return (
    <div style={{ padding: 24, maxWidth: 1000, margin: '0 auto' }}>
      <Title level={3}>Teacher & Invigilation Dashboard</Title>

      <Card title="1. Upload Teachers" style={{ marginBottom: 24 }}>
        <Text type="secondary" style={{ display: 'block', marginBottom: 16 }}>
          Upload an Excel file containing teacher details. Required columns: <b>NAME</b> (and optionally <b>INIT</b>).
        </Text>
        <Dragger {...uploadProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">Click or drag Excel file to this area to upload</p>
        </Dragger>
      </Card>

      <Card title="Uploaded Teachers" style={{ marginBottom: 24 }}>
        <Table 
          columns={teacherColumns} 
          dataSource={teachers} 
          rowKey="teacher_id" 
          pagination={{ pageSize: 5 }}
          size="small"
        />
      </Card>

      <Card title="2. Invigilation Allocation" style={{ marginBottom: 24 }}>
        {allocationMode === 'all' ? (
          <div style={{ marginBottom: 16 }}>
            <Tag color="blue">All Sessions Mode</Tag>
            <Text> Invigilators will be automatically allocated for all scheduled exam sessions.</Text>
          </div>
        ) : (
          <div style={{ marginBottom: 16 }}>
            <Text strong style={{ marginRight: 16 }}>Select Exam Session:</Text>
            <Select
              style={{ width: 300 }}
              value={selectedSession}
              onChange={setSelectedSession}
              options={sessions.map(s => ({
                value: s.key,
                label: `${s.date} - ${s.session === 'MN' ? 'Morning' : 'Afternoon'}`
              }))}
            />
          </div>
        )}

        <Space style={{ marginBottom: 24 }} wrap>
          <Button 
            type="primary" 
            icon={<SyncOutlined />} 
            onClick={handleGenerate} 
            loading={generating}
          >
            Auto-Allocate Invigilators
          </Button>
          <Button 
            icon={<FilePdfOutlined />} 
            onClick={handleDownloadPdf}
            disabled={duties.length === 0}
          >
            Download PDF Report
          </Button>
          {allocationMode === 'single' && (
            <Popconfirm
              title="Delete session allocation?"
              description={`This will remove all allocated invigilators for session ${selectedSession?.replace('_', ' ')}.`}
              onConfirm={() => handleDeleteSession(selectedSession)}
              okText="Delete"
              cancelText="Cancel"
              okButtonProps={{ danger: true }}
            >
              <Button danger icon={<DeleteOutlined />} disabled={duties.length === 0}>
                Delete Allocation
              </Button>
            </Popconfirm>
          )}
        </Space>

        {allocationMode === 'all' ? (
          <Row gutter={[16, 16]}>
            {groupedDuties.map(group => (
              <Col xs={24} sm={12} lg={8} key={group.session_key}>
                <Card 
                  hoverable 
                  actions={group.duties.length > 0 ? [
                    <Button type="link" onClick={() => handleViewDuties(group)}>
                      View Details
                    </Button>,
                    <Popconfirm
                      title="Delete session allocation?"
                      description={`This will remove all allocated invigilators for session ${group.session_key.replace('_', ' ')}.`}
                      onConfirm={() => handleDeleteSession(group.session_key)}
                      okText="Delete"
                      cancelText="Cancel"
                      okButtonProps={{ danger: true }}
                    >
                      <Button type="link" danger>
                        Delete
                      </Button>
                    </Popconfirm>
                  ] : [
                    <Button type="link" onClick={() => handleAllocateSingleSession(group.session_key)}>
                      Allocate Invigilators
                    </Button>
                  ]}
                >
                  <Card.Meta
                    avatar={<Avatar style={{ backgroundColor: '#1890ff' }} icon={<CalendarOutlined />} size="large" />}
                    title={group.session_key.replace('_', ' - ')}
                    description={`${group.duties.length} rooms allocated`}
                  />
                </Card>
              </Col>
            ))}
          </Row>
        ) : (
          <Table 
            columns={columns} 
            dataSource={duties} 
            rowKey="id" 
            loading={loading}
            pagination={false}
            bordered
          />
        )}
      </Card>

      <Drawer
        title={selectedGroup ? `Invigilation Duties — ${selectedGroup.session_key.replace('_', ' - ')}` : 'Invigilation Duties'}
        placement="right"
        width={650}
        onClose={() => setIsDrawerVisible(false)}
        open={isDrawerVisible}
      >
        <Table 
          columns={columns.filter(c => c.dataIndex !== 'session_key')}
          dataSource={
            selectedGroup
              ? duties.filter(d => d.session_key === selectedGroup.session_key)
              : []
          }
          rowKey="id" 
          pagination={{ pageSize: 10 }}
        />
      </Drawer>
    </div>
  );
}
