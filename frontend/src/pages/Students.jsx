import React, { useState, useEffect, useRef } from 'react';
import { Card, Select, Button, Upload, Table, Tag, Space, message, Input, Divider, Popconfirm, Typography } from 'antd';
import { UploadOutlined, DeleteOutlined, PlusOutlined } from '@ant-design/icons';
import axios from '../api/axios';

const { Title, Text } = Typography;

const Students = () => {
  const [students, setStudents] = useState([]);
  const [loading, setLoading] = useState(false);
  const [branches, setBranches] = useState(['AIML', 'CSBS', 'CSDS', 'CSE', 'ISE', 'ECE', 'ME', 'CV']);
  const [customBranch, setCustomBranch] = useState('');
  
  const [selectedBranch, setSelectedBranch] = useState(null);
  const [selectedSem, setSelectedSem] = useState(null);
  const [fileList, setFileList] = useState([]);
  const [uploadHistory, setUploadHistory] = useState([]);
  
  const [filterBranch, setFilterBranch] = useState('All');
  const [filterSem, setFilterSem] = useState('All');

  const inputRef = useRef(null);

  useEffect(() => {
    fetchStudents();
  }, []);

  const fetchStudents = async () => {
    setLoading(true);
    try {
      const response = await axios.get('/api/students');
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
      const res = await axios.delete(`/api/students/${usn}`);
      if (res.data.success) {
        message.success('Student deleted');
        fetchStudents();
      }
    } catch (error) {
      message.error('Failed to delete student');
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
    const actualFile = file.originFileObj || file; // Ant Design wraps the file; get the real File object
    const formData = new FormData();
    formData.append('file', actualFile);
    formData.append('branch', selectedBranch);
    formData.append('sem', selectedSem);

    try {
      const response = await axios.post('/api/students/upload', formData, {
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
      return false; // Prevent automatic upload
    },
    fileList,
    accept: ".xlsx"
  };

  const filteredStudents = students.filter(student => {
    const branchMatch = filterBranch === 'All' || student.branch === filterBranch;
    const semMatch = filterSem === 'All' || String(student.sem) === String(filterSem);
    return branchMatch && semMatch;
  });

  const columns = [
    {
      title: 'USN',
      dataIndex: 'usn',
      key: 'usn',
    },
    {
      title: 'Name',
      dataIndex: 'name',
      key: 'name',
    },
    {
      title: 'Branch',
      dataIndex: 'branch',
      key: 'branch',
      render: (branch) => <Tag color="blue">{branch}</Tag>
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

  return (
    <Space direction="vertical" size="large" style={{ width: '100%' }}>
      <Card title="Upload Excel files (Columns: usn, name)">
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Space>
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
          
          <Space>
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

      <Card>
        <Space direction="vertical" size="middle" style={{ width: '100%' }}>
          <Space style={{ marginBottom: 16 }}>
            <Select
              value={filterBranch}
              onChange={setFilterBranch}
              style={{ width: 150 }}
              options={[{ label: 'All Branches', value: 'All' }, ...branches.map(b => ({ label: b, value: b }))]}
            />
            <Select
              value={filterSem}
              onChange={setFilterSem}
              style={{ width: 150 }}
              options={[{ label: 'All Semesters', value: 'All' }, ...[1,2,3,4,5,6,7,8].map(s => ({ label: `Sem ${s}`, value: s }))]}
            />
            <Button onClick={() => { setFilterBranch('All'); setFilterSem('All'); }}>Clear Filters</Button>
          </Space>
          
          <Text strong>Showing {filteredStudents.length} of {students.length} students</Text>
          
          <Table 
            columns={columns} 
            dataSource={filteredStudents} 
            rowKey="usn" 
            loading={loading}
            pagination={{ pageSize: 10 }}
          />
        </Space>
      </Card>
    </Space>
  );
};

export default Students;
