import React, { useState, useEffect } from 'react';
import { Card, Upload, message, Button, Table, Select, Space, Typography, Tag, Popconfirm, Row, Col, Avatar, Drawer } from 'antd';
import { InboxOutlined, FilePdfOutlined, FileWordOutlined, SyncOutlined, CalendarOutlined, DeleteOutlined, FileExcelOutlined } from '@ant-design/icons';
import axios from 'axios';
import * as XLSX from 'xlsx';

const { Title, Text } = Typography;
const { Dragger } = Upload;

const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000' });
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default function Teachers() {
  const [sessions, setSessions] = useState([]);
  const [teachers, setTeachers] = useState([]);
  const [duties, setDuties] = useState([]);
  const [loading, setLoading] = useState(false);
  const [generating, setGenerating] = useState(false);
  const [isDrawerVisible, setIsDrawerVisible] = useState(false);
  const [selectedGroup, setSelectedGroup] = useState(null);

  const groupedDuties = React.useMemo(() => {
    const groups = {};
    duties.forEach(duty => {
      const key = duty.session_key || 'Unknown';
      if (!groups[key]) {
        groups[key] = { session_key: key, duties: [] };
      }
      groups[key].duties.push(duty);
    });
    return Object.values(groups).sort((a, b) => a.session_key.localeCompare(b.session_key));
  }, [duties]);

  const handleViewDuties = (group) => {
    setSelectedGroup(group);
    setIsDrawerVisible(true);
  };

  useEffect(() => {
    fetchTeachers();
    fetchSessions();
    fetchDuties('GLOBAL');
  }, []);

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
        label: `${s.date} - ${(s.session === 'MN' || s.session === 'FN') ? 'AM' : 'PM'}`
      }));
      
      uniqueSessions.sort((a, b) => {
        if (a.date !== b.date) return a.date.localeCompare(b.date);
        // Sort MN before AN
        if (a.session === 'MN' && b.session !== 'MN') return -1;
        if (a.session !== 'MN' && b.session === 'MN') return 1;
        return a.session.localeCompare(b.session);
      });
      
      setSessions(uniqueSessions);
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
    setGenerating(true);
    try {
      const res = await API.post('/api/invigilation/allocate', {
        mode: 'all',
        session_key: 'GLOBAL'
      });
      if (res.data.success) {
        message.success(res.data.message);
        fetchDuties('GLOBAL');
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
        fetchDuties('GLOBAL');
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
        fetchDuties('GLOBAL');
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
        await fetchDuties('GLOBAL');
      }
    } catch {
      message.error('Failed to remove invigilation duties for this session');
    }
  };

  const handleDownloadPdf = async () => {
    const sessionKey = 'GLOBAL';
    if (duties.length === 0) {
      message.warning('No invigilation duties to download.');
      return;
    }
    try {
      message.loading('Generating PDF...', 1.5);
      const res = await API.get('/api/reports/invigilation/pdf', {
        params: { session_key: sessionKey },
        responseType: 'blob',
      });
      const blobUrl = window.URL.createObjectURL(
        new Blob([res.data], { type: 'application/pdf' })
      );
      const link = document.createElement('a');
      link.href = blobUrl;
      link.setAttribute('download', `invigilation_${sessionKey}.pdf`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch {
      message.error('Failed to download PDF');
    }
  };

  const handleDownloadWord = async () => {
    const sessionKey = 'GLOBAL';
    if (duties.length === 0) {
      message.warning('No invigilation duties to download.');
      return;
    }
    try {
      message.loading('Generating Word Document...', 1.5);
      const res = await API.get('/api/reports/invigilation/word', {
        params: { session_key: sessionKey },
        responseType: 'blob',
      });
      const blobUrl = window.URL.createObjectURL(
        new Blob([res.data], {
          type: 'application/vnd.openxmlformats-officedocument.wordprocessingml.document',
        })
      );
      const link = document.createElement('a');
      link.href = blobUrl;
      link.setAttribute('download', `invigilation_${sessionKey}.docx`);
      document.body.appendChild(link);
      link.click();
      link.remove();
      window.URL.revokeObjectURL(blobUrl);
    } catch {
      message.error('Failed to download Word Document');
    }
  };

  const handleDeleteTeacher = async (teacherId) => {
    try {
      const res = await API.delete(`/api/teachers/${teacherId}`);
      if (res.data.success) {
        message.success('Teacher deleted successfully');
        fetchTeachers();
        fetchDuties('GLOBAL');
      } else {
        message.error(res.data.error || 'Failed to delete teacher');
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to delete teacher');
    }
  };

  const handleDeleteAllTeachers = async () => {
    try {
      const res = await API.delete('/api/teachers/all');
      if (res.data.success) {
        message.success(res.data.message || 'All teachers deleted successfully');
        fetchTeachers();
        fetchDuties('GLOBAL');
      } else {
        message.error(res.data.error || 'Failed to delete all teachers');
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to delete all teachers');
    }
  };

  const handleDownloadTemplate = () => {
    try {
      const ws = XLSX.utils.aoa_to_sheet([['Faculty Name', 'Initial']]);
      ws['!cols'] = [{ wch: 30 }, { wch: 16 }];
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Teachers');
      XLSX.writeFile(wb, 'teacher_template.xlsx');
      message.success('Excel template downloaded successfully');
    } catch (err) {
      console.error(err);
      API.get('/api/teachers/template', { responseType: 'blob' })
        .then(res => {
          const url = window.URL.createObjectURL(new Blob([res.data]));
          const link = document.createElement('a');
          link.href = url;
          link.setAttribute('download', 'teacher_template.xlsx');
          document.body.appendChild(link);
          link.click();
          link.remove();
          window.URL.revokeObjectURL(url);
          message.success('Excel template downloaded successfully');
        })
        .catch(() => message.error('Failed to download Excel template'));
    }
  };

  const uploadProps = {
    name: 'file',
    multiple: false,
    action: `${import.meta.env.VITE_API_URL || 'http://localhost:5000'}/api/teachers/upload`,
    headers: {
      Authorization: `Bearer ${sessionStorage.getItem('authToken')}`,
    },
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
    {
      title: 'Session',
      dataIndex: 'session_key',
      key: 'session_key',
      width: '20%',
      render: (text) => text ? text.replace('_', ' - ') : 'Unknown'
    },
    {
      title: 'Room Number',
      dataIndex: 'room_number',
      key: 'room_number',
      width: '20%',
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
      title: 'Sl No.',
      key: 'id',
      width: '10%',
      render: (text, record) => teachers.indexOf(record) + 1,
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
          Upload an Excel file containing teacher details. Required columns: <b>Faculty Name</b>, <b>Initial</b>.
        </Text>
        <Dragger {...uploadProps}>
          <p className="ant-upload-drag-icon">
            <InboxOutlined />
          </p>
          <p className="ant-upload-text">Click or drag Excel file to this area to upload</p>
        </Dragger>
        <div style={{ marginTop: 16, display: 'flex', justifyContent: 'flex-start' }}>
          <Button 
            icon={<FileExcelOutlined />} 
            onClick={handleDownloadTemplate}
            style={{ color: '#52c41a', borderColor: '#52c41a' }}
          >
            Excel Template
          </Button>
        </div>
      </Card>

      <Card 
        title="Uploaded Teachers" 
        style={{ marginBottom: 24 }}
        extra={
          teachers.length > 0 && (
            <Popconfirm
              title="Delete ALL teachers?"
              description="This will remove all teachers and clear all invigilation duties. Are you sure?"
              onConfirm={handleDeleteAllTeachers}
              okText="Yes, Delete All"
              cancelText="No"
              okButtonProps={{ danger: true }}
            >
              <Button danger icon={<DeleteOutlined />}>Delete All Teachers</Button>
            </Popconfirm>
          )
        }
      >
        <Table 
          columns={teacherColumns} 
          dataSource={teachers} 
          rowKey="teacher_id" 
          pagination={{ pageSize: 5 }}
          size="small"
        />
      </Card>

      <Card title="2. Invigilation Allocation" style={{ marginBottom: 24 }}>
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
          <Button 
            icon={<FileWordOutlined />} 
            onClick={handleDownloadWord}
            disabled={duties.length === 0}
          >
            Download Word Report
          </Button>
          {duties.length > 0 && (
            <Popconfirm
              title="Delete ALL allocations?"
              description="This will clear all invigilation duties across all sessions. Are you sure?"
              onConfirm={() => handleDeleteSession('GLOBAL')}
              okText="Yes, Clear All"
              cancelText="No"
              okButtonProps={{ danger: true }}
            >
              <Button danger icon={<DeleteOutlined />}>Clear All Allocations</Button>
            </Popconfirm>
          )}
        </Space>

        <Row gutter={[16, 16]}>
          {groupedDuties.length > 0 ? (
            groupedDuties.map(group => (
              <Col xs={24} sm={12} lg={8} key={group.session_key}>
                <Card 
                  hoverable 
                  actions={[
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
                  ]}
                >
                  <Card.Meta
                    avatar={<Avatar style={{ backgroundColor: '#1890ff' }} icon={<CalendarOutlined />} size="large" />}
                    title={group.session_key.replace('_', ' - ')}
                    description={`${group.duties.length} rooms allocated`}
                  />
                </Card>
              </Col>
            ))
          ) : (
            <Col span={24}>
              <div style={{ textAlign: 'center', padding: '20px 0' }}>
                <Text type="secondary">No invigilators allocated yet.</Text>
              </div>
            </Col>
          )}
        </Row>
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
