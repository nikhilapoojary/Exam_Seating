import React, { useState, useEffect } from 'react';
import { Modal, Tabs, Form, Input, Button, message, List, Popconfirm, Space } from 'antd';
import { UserOutlined, MailOutlined, LockOutlined, PlusOutlined, EditOutlined, KeyOutlined } from '@ant-design/icons';
import axios from 'axios';

const API = axios.create({ baseURL: 'http://localhost:5000' });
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
      const res = await API.get('/api/teachers');
      setTeachers(res.data);
    } catch (err) {
      message.error('Failed to fetch teachers');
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
        const res = await API.put(`/api/teachers/${editingTeacher.teacher_id}`, values);
        if (res.data.success) {
          message.success('Teacher updated successfully');
          setEditingTeacher(null);
          teacherForm.resetFields();
          fetchTeachers();
        }
      } else {
        const res = await API.post('/api/teachers', values);
        if (res.data.success) {
          message.success('Teacher added successfully');
          teacherForm.resetFields();
          fetchTeachers();
        }
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to save teacher');
    } finally {
      setLoading(false);
    }
  };

  const deleteTeacher = async (teacher_id) => {
    try {
      const res = await API.delete(`/api/teachers/${teacher_id}`);
      if (res.data.success) {
        message.success('Teacher deleted successfully');
        fetchTeachers();
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to delete teacher');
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

        <Tabs.TabPane tab="Manage Teachers" key="2">
          <div style={{ marginBottom: 20 }}>
            <h4 style={{ margin: 0, marginBottom: 10 }}>
              {editingTeacher ? `Edit Teacher: ${editingTeacher.name}` : 'Add New Teacher'}
            </h4>
            <Form form={teacherForm} layout="vertical" onFinish={addTeacher}>
              <Form.Item name="name" rules={[{ required: true, message: 'Required' }]} style={{ marginBottom: 12 }}>
                <Input placeholder="Teacher Name" />
              </Form.Item>
              <Form.Item name="email" rules={[{ required: true, message: 'Username is required' }]} style={{ marginBottom: 12 }}>
                <Input placeholder="Teacher Username / Email" />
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
          
          <h4>Existing Teachers</h4>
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
                      teacherForm.setFieldsValue({ name: t.name, email: t.email, password: '' });
                    }}
                  >
                    Edit
                  </Button>,
                  <Popconfirm
                    title="Are you sure you want to delete this teacher?"
                    onConfirm={() => deleteTeacher(t.teacher_id)}
                    okText="Yes"
                    cancelText="No"
                  >
                    <Button type="link" danger size="small">Delete</Button>
                  </Popconfirm>
                ]}
              >
                <List.Item.Meta
                  title={t.name}
                  description={t.email}
                />
              </List.Item>
            )}
          />
        </Tabs.TabPane>
      </Tabs>
    </Modal>
  );
}
