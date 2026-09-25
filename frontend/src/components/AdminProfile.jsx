import React, { useState, useEffect } from 'react';
import { Modal, Tabs, Form, Input, Button, message, List, Popconfirm, Space } from 'antd';
import { UserOutlined, MailOutlined, LockOutlined, PlusOutlined, EditOutlined, KeyOutlined } from '@ant-design/icons';
import axios from 'axios';

const API = axios.create({ baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000' });
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default function AdminProfile({ open, onClose }) {
  const [activeTab, setActiveTab] = useState('1');
  const [profileForm] = Form.useForm();
  const [teacherForm] = Form.useForm();
  const [loading, setLoading] = useState(false);
  const [teachers, setTeachers] = useState([]);
  const [editingTeacher, setEditingTeacher] = useState(null);

  useEffect(() => {
    if (open) {
      fetchProfile();
      if (activeTab === '2') fetchTeachers();
    }
  }, [open, activeTab]);

  const fetchProfile = async () => {
    try {
      const res = await API.get('/api/auth/admin/profile');
      if (res.data.success) {
        profileForm.setFieldsValue(res.data.profile);
      }
    } catch (err) {
      message.error('Failed to load profile');
    }
  };

  const fetchTeachers = async () => {
    try {
      const res = await API.get('/api/auth/teacher-logins');
      setTeachers(res.data);
    } catch (err) {
      message.error('Failed to fetch teacher logins');
    }
  };

  const updateProfile = async (values) => {
    setLoading(true);
    try {
      const res = await API.put('/api/auth/admin/profile', values);
      if (res.data.success) {
        message.success('Profile updated successfully');
        profileForm.setFieldValue('password', '');
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to update profile');
    } finally {
      setLoading(false);
    }
  };

  const addTeacher = async (values) => {
    setLoading(true);
    try {
      if (editingTeacher) {
        const res = await API.put(`/api/auth/teacher-logins/${editingTeacher.id}`, values);
        if (res.data.success) {
          message.success('Teacher login updated successfully');
          setEditingTeacher(null);
          teacherForm.resetFields();
          fetchTeachers();
        }
      } else {
        const res = await API.post('/api/auth/teacher-logins', values);
        if (res.data.success) {
          message.success('Teacher login added successfully');
          teacherForm.resetFields();
          fetchTeachers();
        }
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to save teacher login');
    } finally {
      setLoading(false);
    }
  };

  const deleteTeacher = async (id) => {
    try {
      const res = await API.delete(`/api/auth/teacher-logins/${id}`);
      if (res.data.success) {
        message.success('Teacher login deleted successfully');
        fetchTeachers();
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to delete teacher login');
    }
  };

  return (
    <Modal
      title="Admin Profile & Settings"
      open={open}
      onCancel={() => {
        onClose();
        setEditingTeacher(null);
        teacherForm.resetFields();
      }}
      footer={null}
      width={600}
      destroyOnClose
    >
      <Tabs activeKey={activeTab} onChange={setActiveTab}>
        <Tabs.TabPane tab="My Profile" key="1">
          <Form form={profileForm} layout="vertical" onFinish={updateProfile}>
            <Form.Item name="fullname" label="Full Name">
              <Input prefix={<UserOutlined />} placeholder="Admin Name" />
            </Form.Item>
            <Form.Item name="username" label="Username (Read-only)">
              <Input disabled prefix={<UserOutlined />} />
            </Form.Item>
            <Form.Item name="email" label="Email">
              <Input prefix={<MailOutlined />} type="email" placeholder="admin@example.com" />
            </Form.Item>
            <Form.Item name="password" label="New Password (leave blank to keep current)">
              <Input.Password prefix={<LockOutlined />} placeholder="New Password" />
            </Form.Item>
            <Button type="primary" htmlType="submit" loading={loading} block>
              Save Profile
            </Button>
          </Form>
        </Tabs.TabPane>

        <Tabs.TabPane tab="Teacher Portal Logins" key="2">
          <div style={{ marginBottom: 20 }}>
            <h4 style={{ margin: 0, marginBottom: 10 }}>
              {editingTeacher ? `Edit Login: ${editingTeacher.username}` : 'Add New Teacher Login'}
            </h4>
            <Form form={teacherForm} layout="vertical" onFinish={addTeacher}>
              <Form.Item name="username" rules={[{ required: true, message: 'Username is required' }]} style={{ marginBottom: 12 }}>
                <Input placeholder="Teacher Username" />
              </Form.Item>
              <Form.Item name="password" rules={[{ required: !editingTeacher, message: 'Required' }]} style={{ marginBottom: 12 }}>
                <Input.Password placeholder={editingTeacher ? "New Password (leave blank to keep current)" : "Password"} />
              </Form.Item>
              <Space>
                <Button type="primary" htmlType="submit" loading={loading} icon={editingTeacher ? <EditOutlined /> : <PlusOutlined />}>
                  {editingTeacher ? 'Update Teacher' : 'Add Teacher'}
                </Button>
                {editingTeacher && (
                  <Button onClick={() => {
                    setEditingTeacher(null);
                    teacherForm.resetFields();
                  }}>
                    Cancel
                  </Button>
                )}
              </Space>
            </Form>
          </div>
          
          <h4>Existing Logins</h4>
          <List
            size="small"
            bordered
            dataSource={teachers}
            style={{ maxHeight: 200, overflowY: 'auto' }}
            renderItem={t => (
              <List.Item
                actions={[
                  <Button 
                    type="link" 
                    size="small" 
                    icon={<EditOutlined />}
                    onClick={() => {
                      setEditingTeacher(t);
                      teacherForm.setFieldsValue({ username: t.username, password: '' });
                    }}
                  >
                    Edit
                  </Button>,
                  <Popconfirm
                    title="Are you sure you want to delete this login?"
                    onConfirm={() => deleteTeacher(t.id)}
                    okText="Yes"
                    cancelText="No"
                  >
                    <Button type="link" danger size="small">Delete</Button>
                  </Popconfirm>
                ]}
              >
                <List.Item.Meta
                  title={t.username}
                />
              </List.Item>
            )}
          />
        </Tabs.TabPane>
      </Tabs>
    </Modal>
  );
}
