import React, { useState, useEffect, useRef, useMemo } from 'react';
import { Card, Select, Button, Upload, Table, Tag, Space, message, Input, Divider, Popconfirm, Typography, Row, Col, Avatar, Drawer } from 'antd';
import { UploadOutlined, DeleteOutlined, PlusOutlined, SearchOutlined, UserOutlined, FileExcelOutlined, DownloadOutlined } from '@ant-design/icons';
import axios from 'axios';
import * as XLSX from 'xlsx';

const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000' });
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});
const { Title, Text } = Typography;

const BRANCH_COLORS = {
  AIML: '#1890ff',
  CSBS: '#52c41a',
  CSDS: '#722ed1',
  CSE: '#13c2c2',
  ISE: '#fa8c16',
  ECE: '#f5222d',
  ME: '#faad14',
  CV: '#eb2f96',
};

const Students = () => {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [branches, setBranches] = useState(['AIML', 'CSBS', 'CSDS', 'CSE', 'ISE', 'ECE', 'ME', 'CV']);
  const [customBranch, setCustomBranch] = useState('');
  
  const [selectedBranch, setSelectedBranch] = useState(null);
  const [selectedSem, setSelectedSem] = useState(null);
  const [fileList, setFileList] = useState([]);
  const [uploadHistory, setUploadHistory] = useState([]);
  
  const [searchText, setSearchText] = useState('');
  
  const [isDrawerVisible, setIsDrawerVisible] = useState(false);
  const [selectedGroup, setSelectedGroup] = useState(null);
  const [downloadingTemplate, setDownloadingTemplate] = useState(false);

  const inputRef = useRef(null);

  useEffect(() => {
    fetchStudents();
  }, []);

  const fetchStudents = async () => {
    setLoading(true);
    try {
      const response = await API.get('/api/students');
      if (response.data.success) {
        setStudents(response.data.data);
      }
    } catch (error) {
      message.error('Failed to fetch students');
    } finally {
      setLoading(false);
    }
  };

  const handleDelete = async (usn) => {
    try {
      const res = await API.delete(`/api/students/${usn}`);
      if (res.data.success) {
        message.success('Student deleted');
        fetchStudents();
        if (selectedGroup) {
          setSelectedGroup(prev => ({
            ...prev,
            students: prev.students.filter(s => s.usn !== usn)
          }));
        }
      }
    } catch (error) {
      message.error('Failed to delete student');
    }
  };

  const handleDeleteGroup = async (branch, sem) => {
    try {
      const res = await API.delete('/api/students/group', { params: { branch, sem } });
      if (res.data.success) {
        message.success(res.data.message);
        fetchStudents();
      }
    } catch (error) {
      message.error(error.response?.data?.error || 'Failed to delete group');
    }
  };

  const handleAddBranch = (e) => {
    e.preventDefault();
    if (customBranch && !branches.includes(customBranch)) {
      setBranches([...branches, customBranch]);
      setSelectedBranch(customBranch);
      setCustomBranch('');
      setTimeout(() => {
        inputRef.current?.focus();
      }, 0);
    }
  };

  const handleDownloadTemplate = () => {
    try {
      const ws = XLSX.utils.aoa_to_sheet([['USN', 'Student Name']]);
      ws['!cols'] = [{ wch: 18 }, { wch: 32 }];
      const wb = XLSX.utils.book_new();
      XLSX.utils.book_append_sheet(wb, ws, 'Students');
      XLSX.writeFile(wb, 'student_template.xlsx');
      message.success('Excel template downloaded successfully');
    } catch (err) {
      console.error('Local template error, attempting API download', err);
      API.get('/api/students/template', { responseType: 'blob' })
        .then(res => {
          const url = window.URL.createObjectURL(new Blob([res.data]));
          const link = document.createElement('a');
          link.href = url;
          link.setAttribute('download', 'student_template.xlsx');
          document.body.appendChild(link);
          link.click();
          link.remove();
          window.URL.revokeObjectURL(url);
          message.success('Excel template downloaded successfully');
        })
        .catch(() => {
          message.error('Failed to download Excel template');
        });
    }
  };

  const handleUpload = async () => {
    if (!selectedBranch) {
      message.warning('Please select branch first');
      return;
    }
    if (!selectedSem) {
      message.warning('Please select semester first');
      return;
    }
    if (fileList.length === 0) {
      message.warning('Please select a file first');
      return;
    }

    const file = fileList[0];
    const actualFile = file.originFileObj || file;
    const formData = new FormData();
    formData.append('file', actualFile);
    formData.append('branch', selectedBranch);
    formData.append('sem', selectedSem);

    try {
      const response = await API.post('/api/students/upload', formData, {
        headers: { 'Content-Type': 'multipart/form-data' },
      });
      
      if (response.data.success) {
        const { inserted, skipped } = response.data;
        message.success(`File uploaded: ${inserted} students added for Branch ${selectedBranch} Sem ${selectedSem}`);
        setUploadHistory(prev => [{
          filename: actualFile.name,
          branch: selectedBranch,
          sem: selectedSem,
          inserted,
          skipped,
          status: 'success'
        }, ...prev]);
        setFileList([]);
        fetchStudents();
      } else {
        message.error(response.data.error || 'Upload failed');
        setUploadHistory(prev => [{
          filename: actualFile.name,
          branch: selectedBranch,
          sem: selectedSem,
          inserted: 0,
          skipped: 0,
          status: 'error'
        }, ...prev]);
      }
    } catch (error) {
      message.error(error.response?.data?.error || 'Upload failed');
      setUploadHistory(prev => [{
        filename: actualFile.name,
        branch: selectedBranch,
        sem: selectedSem,
        inserted: 0,
        skipped: 0,
        status: 'error'
      }, ...prev]);
    }
  };

  const uploadProps = {
    onRemove: (file) => {
      setFileList(prev => prev.filter(f => f.uid !== file.uid));
    },
    beforeUpload: (file) => {
      if (!selectedBranch) {
        message.warning('Please select branch first');
        return Upload.LIST_IGNORE;
      }
      if (!selectedSem) {
        message.warning('Please select semester first');
        return Upload.LIST_IGNORE;
      }
      const isExcel = file.name.endsWith('.xlsx');
      if (!isExcel) {
        message.error('You can only upload .xlsx files!');
        return Upload.LIST_IGNORE;
      }
      setFileList([file]);
      return false;
    },
    fileList,
    accept: ".xlsx"
  };

  const groupedStudents = useMemo(() => {
    const groups = {};
    students.forEach(student => {
      const key = `${student.branch}-${student.sem}`;
      if (!groups[key]) {
        groups[key] = {
          branch: student.branch,
          sem: student.sem,
          students: []
        };
      }
      groups[key].students.push(student);
    });
    return Object.values(groups).sort((a, b) => {
      if (a.branch !== b.branch) return a.branch.localeCompare(b.branch);
      return a.sem - b.sem;
    });
  }, [students]);

  const filteredStudents = useMemo(() => {
    if (!searchText) return students;
    const lowerSearch = searchText.toLowerCase();
    return students.filter(s => 
      s.usn.toLowerCase().includes(lowerSearch) || 
      s.name.toLowerCase().includes(lowerSearch)
    );
  }, [students, searchText]);

  const flatColumns = [
    { title: 'USN', dataIndex: 'usn', key: 'usn' },
    { title: 'Name', dataIndex: 'name', key: 'name' },
    {
      title: 'Branch',
      dataIndex: 'branch',
      key: 'branch',
      render: (branch) => <Tag color={BRANCH_COLORS[branch] || '#8c8c8c'}>{branch}</Tag>
    },
    {
      title: 'Sem',
      dataIndex: 'sem',
      key: 'sem',
      render: (sem) => <Tag color="green">Sem {sem}</Tag>
    },
    {
      title: 'Action',
      key: 'action',
      render: (_, record) => (
        <Popconfirm title="Sure to delete?" onConfirm={() => handleDelete(record.usn)}>
          <Button type="text" danger icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  const drawerColumns = [
    { title: 'USN', dataIndex: 'usn', key: 'usn' },
    { title: 'Name', dataIndex: 'name', key: 'name' },
    {
      title: 'Action',
      key: 'action',
      render: (_, record) => (
        <Popconfirm title="Sure to delete?" onConfirm={() => handleDelete(record.usn)}>
          <Button type="text" danger icon={<DeleteOutlined />} />
        </Popconfirm>
      ),
    },
  ];

  const handleViewStudents = (group) => {
    setSelectedGroup(group);
    setIsDrawerVisible(true);
  };

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card title="Upload Excel files (Columns: usn, name)">
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Space wrap>
            <Select
              placeholder="Select Branch"
              style={{ width: 200 }}
              value={selectedBranch}
              onChange={setSelectedBranch}
              dropdownRender={(menu) => (
                <>
                  {menu}
                  <Divider style={{ margin: '8px 0' }} />
                  <Space style={{ padding: '0 8px 4px' }}>
                    <Input
                      placeholder="Add Branch"
                      ref={inputRef}
                      value={customBranch}
                      onChange={(e) => setCustomBranch(e.target.value)}
                      onKeyDown={(e) => e.stopPropagation()}
                    />
                    <Button type="text" icon={<PlusOutlined />} onClick={handleAddBranch}>
                      Add
                    </Button>
                  </Space>
                </>
              )}
              options={branches.map(b => ({ label: b, value: b }))}
            />
            
            <Select
              placeholder="Select Semester"
              style={{ width: 150 }}
              value={selectedSem}
              onChange={setSelectedSem}
              options={[1,2,3,4,5,6,7,8].map(s => ({ label: `Sem ${s}`, value: s }))}
            />
          </Space>
          
          <Space wrap>
            <Upload {...uploadProps}>
              <Button icon={<UploadOutlined />}>Select Excel File</Button>
            </Upload>
            <Button 
              type="primary" 
              onClick={handleUpload}
              disabled={!selectedBranch || !selectedSem || fileList.length === 0}
            >
              Upload
            </Button>
            <Button 
              icon={<FileExcelOutlined />} 
              onClick={handleDownloadTemplate}
              loading={downloadingTemplate}
              style={{ color: '#52c41a', borderColor: '#52c41a' }}
            >
              Excel Template
            </Button>
          </Space>
          
          {uploadHistory.length > 0 && (
            <div style={{ marginTop: 16 }}>
              <Text strong>Upload History:</Text>
              <ul style={{ listStyleType: 'none', padding: 0 }}>
                {uploadHistory.map((h, i) => (
                  <li key={i} style={{ color: h.status === 'success' ? 'green' : 'red', margin: '4px 0' }}>
                    {h.filename} | {h.branch} | Sem {h.sem} | Inserted: {h.inserted} | Skipped: {h.skipped}
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Space>
      </Card>

      <Space direction="vertical" size="middle" style={{ width: '100%' }}>
        <Card>
          <Row justify="space-between" align="middle" gutter={[16, 16]}>
            <Col>
              <Title level={4} style={{ margin: 0 }}>
                Total Students: {students.length} across {groupedStudents.length} groups
              </Title>
            </Col>
            <Col>
              <Input
                placeholder="Search USN or Name"
                prefix={<SearchOutlined />}
                value={searchText}
                onChange={e => setSearchText(e.target.value)}
                style={{ width: 250 }}
                allowClear
              />
            </Col>
          </Row>
        </Card>

        {searchText ? (
          <Card>
            <Table 
              columns={flatColumns} 
              dataSource={filteredStudents} 
              rowKey="usn" 
              loading={loading}
              pagination={{ pageSize: 10 }}
            />
          </Card>
        ) : (
          <Row gutter={[16, 16]}>
            {groupedStudents.map(group => (
              <Col xs={24} sm={12} lg={6} key={`${group.branch}-${group.sem}`}>
                <Card 
                  hoverable 
                  actions={[
                    <Button type="link" onClick={() => handleViewStudents(group)}>
                      View Students
                    </Button>,
                    <Popconfirm 
                      title={`Delete all ${group.students.length} students in this group?`} 
                      onConfirm={() => handleDeleteGroup(group.branch, group.sem)}
                      okText="Yes"
                      cancelText="No"
                    >
                      <Button type="text" danger icon={<DeleteOutlined />}>
                        Delete Group
                      </Button>
                    </Popconfirm>
                  ]}
                >
                  <Card.Meta
                    avatar={
                      <Avatar 
                        style={{ backgroundColor: BRANCH_COLORS[group.branch] || '#8c8c8c' }} 
                        icon={<UserOutlined />} 
                        size="large"
                      />
                    }
                    title={`${group.branch} — Semester ${group.sem}`}
                    description={`${group.students.length} students`}
                  />
                </Card>
              </Col>
            ))}
          </Row>
        )}
      </Space>

      <Drawer
        title={selectedGroup ? `${selectedGroup.branch} — Semester ${selectedGroup.sem} Students (${selectedGroup.students.length})` : 'Students'}
        placement="right"
        width={500}
        onClose={() => setIsDrawerVisible(false)}
        open={isDrawerVisible}
      >
        <Table 
          columns={drawerColumns} 
          dataSource={selectedGroup ? selectedGroup.students : []} 
          rowKey="usn" 
          pagination={{ pageSize: 10 }}
        />
      </Drawer>
    </Space>
  );
};

export default Students;
