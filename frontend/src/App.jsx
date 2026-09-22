import { useEffect, useState, useRef } from 'react'
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom'
import axios from 'axios'
import {
  Layout, Menu, Typography, Card, Col, Row, Statistic, Alert, Table,
  Upload, Button, message, Popconfirm, Tag, Space, Form, Input,
  InputNumber, Select, Divider, DatePicker, Tabs, Modal, Spin, Empty
} from 'antd'
import {
  DashboardOutlined, TeamOutlined, HomeOutlined, CalendarOutlined,
  AppstoreOutlined, FileTextOutlined, UploadOutlined, DeleteOutlined,
  PlusOutlined, FilePdfOutlined, FileWordOutlined, FileExcelOutlined, ThunderboltOutlined,
  SearchOutlined, LockOutlined, EyeOutlined, EditOutlined, UserOutlined, IdcardOutlined
} from '@ant-design/icons'

import Students from './pages/Students'
import Allocation from './pages/Allocation'
import StudentPortal from './pages/StudentPortal'
import TeacherPortal from './pages/TeacherPortal'
import Teachers from './pages/Teachers'
import AllocationViewer from './components/AllocationViewer'

// Axios base configuration
const API = axios.create({
  baseURL: 'http://localhost:5000'
})

// Attach the JWT token to every outgoing request automatically
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken')
  if (token) {
    config.headers.Authorization = `Bearer ${token}`
  }
  return config
})

// If the backend says the token is invalid/expired, log the user out automatically
API.interceptors.response.use(
  (response) => response,
  (error) => {
    if (error.response && error.response.status === 401) {
      sessionStorage.removeItem('authToken')
      sessionStorage.removeItem('adminAuth')
      sessionStorage.removeItem('teacherAuth')
      window.location.href = '/'
    }
    return Promise.reject(error)
  }
)

const { Sider, Content, Header } = Layout
const { Title, Text } = Typography

// =====================================================================
// 1. DASHBOARD PAGE
// =====================================================================
function Dashboard() {
  const [stats, setStats] = useState({
    students: 0, classrooms: 0, exams: 0
  })
  const [loading, setLoading] = useState(true)

  useEffect(() => {
    async function fetchStats() {
      try {
        const [s, c, e] = await Promise.all([
          API.get('/api/students'),
          API.get('/api/classrooms'),
          API.get('/api/exams')
        ])
        setStats({
          students: s.data.total || s.data.data?.length || 0,
          classrooms: c.data.data?.length || 0,
          exams: e.data.data?.length || 0
        })
      } catch (err) {
        console.error(err)
      } finally {
        setLoading(false)
      }
    }
    fetchStats()
  }, [])

  // Derive system status from actual data
  const allReady = stats.students > 0 && stats.classrooms > 0 && stats.exams > 0
  const noneReady = stats.students === 0 && stats.classrooms === 0 && stats.exams === 0
  const systemStatus = noneReady ? 'Inactive' : allReady ? 'Ready' : 'Partial'
  const statusColor = noneReady ? '#ff4d4f' : allReady ? '#52c41a' : '#fa8c16'
  const statusBg = noneReady ? '#fff1f0' : allReady ? '#f6ffed' : '#fff7e6'
  const alertType = noneReady ? 'warning' : allReady ? 'success' : 'info'
  const alertMsg = noneReady
    ? 'System Inactive — No data found. Please upload students, add classrooms, and schedule exams.'
    : allReady
      ? 'System Ready — All data is set up. You can now generate seating allocations.'
      : 'System Partial — Some data is missing. Add students, classrooms, and exams to proceed.'

  const cards = [
    { title: 'Total Students', value: stats.students, icon: <TeamOutlined style={{ fontSize: 32, color: '#1890ff' }} />, color: '#e6f7ff' },
    { title: 'Classrooms', value: stats.classrooms, icon: <HomeOutlined style={{ fontSize: 32, color: '#52c41a' }} />, color: '#f6ffed' },
    { title: 'Exams Scheduled', value: stats.exams, icon: <CalendarOutlined style={{ fontSize: 32, color: '#fa8c16' }} />, color: '#fff7e6' },
    {
      title: 'System Status',
      value: systemStatus,
      icon: <AppstoreOutlined style={{ fontSize: 32, color: statusColor }} />,
      color: statusBg,
      valueStyle: { color: statusColor, fontWeight: 700 }
    },
  ]

  return (
    <div>
      <Title level={3}>Dashboard</Title>
      <Alert
        message={alertMsg}
        type={alertType}
        showIcon
        style={{ marginBottom: 24 }}
      />
      <Row gutter={[16, 16]}>
        {cards.map((card, i) => (
          <Col xs={24} sm={12} lg={6} key={i}>
            <Card
              loading={loading}
              style={{ background: card.color, borderRadius: 8 }}
            >
              <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
                <Statistic title={card.title} value={card.value} valueStyle={card.valueStyle} />
                {card.icon}
              </div>
            </Card>
          </Col>
        ))}
      </Row>
    </div>
  )
}

// =====================================================================
// 2. STUDENTS PAGE (Moved to src/pages/Students.jsx)
// =====================================================================

// =====================================================================
// 3. CLASSROOMS PAGE
// =====================================================================
function Classrooms() {
  const [classrooms, setClassrooms] = useState([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [form] = Form.useForm()
  const [editForm] = Form.useForm()
  const [editingRoom, setEditingRoom] = useState(null)
  const [editModalVisible, setEditModalVisible] = useState(false)
  const [uploading, setUploading] = useState(false)

  const fetchClassrooms = async () => {
    setLoading(true)
    try {
      const res = await API.get('/api/classrooms')
      setClassrooms(res.data.data || [])
    } catch {
      message.error('Failed to fetch classrooms')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchClassrooms() }, [])
  const handleUpload = async ({ file }) => {
    const formData = new FormData()
    formData.append('file', file)
    setUploading(true)
    try {
      const res = await API.post('/api/classrooms/upload', formData)
      if (res.data.success) {
        message.success(res.data.message)
        fetchClassrooms()
      } else {
        message.error(res.data.error)
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const handleAdd = async (values) => {
    setSubmitting(true)
    try {
      const res = await API.post('/api/classrooms', values)
      if (res.data.success) {
        message.success(res.data.message)
        form.resetFields()
        form.setFieldsValue({
          left_benches: 6,
          middle_benches: 6,
          right_benches: 6
        })
        fetchClassrooms()
      } else {
        message.error(res.data.error)
      }
    } catch {
      message.error('Failed to add classroom')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (room_id) => {
    try {
      await API.delete(`/api/classrooms/${room_id}`)
      message.success('Classroom deleted')
      fetchClassrooms()
    } catch {
      message.error('Delete failed')
    }
  }

  const handleDeleteAllClassrooms = async () => {
    try {
      const res = await API.delete('/api/classrooms/all')
      if (res.data.success) {
        message.success(res.data.message || 'All classrooms deleted successfully')
        fetchClassrooms()
      } else {
        message.error(res.data.error || 'Failed to delete all classrooms')
      }
    } catch {
      message.error('Failed to delete all classrooms')
    }
  }

  const handleEditClick = (record) => {
    setEditingRoom(record)
    editForm.setFieldsValue(record)
    setEditModalVisible(true)
  }

  const handleEditSubmit = async (values) => {
    try {
      const res = await API.put(`/api/classrooms/${editingRoom.room_id}`, values)
      if (res.data.success) {
        message.success('Classroom updated successfully')
        setEditModalVisible(false)
        fetchClassrooms()
      } else {
        message.error(res.data.error)
      }
    } catch (err) {
      message.error('Failed to update classroom')
    }
  }

  const columns = [
    {
      title: 'Room No.',
      dataIndex: 'room_number',
      key: 'room_number',
      render: r => <Tag color="purple" style={{ fontSize: 14 }}>{r}</Tag>
    },
    {
      title: 'Seats/Bench',
      dataIndex: 'seats_per_bench',
      key: 'seats_per_bench',
      render: s => <Tag color="blue">{s}</Tag>
    },
    {
      title: 'Left Benches',
      dataIndex: 'left_benches',
      key: 'left_benches',
      render: v => <Tag color="cyan">{v}</Tag>
    },
    {
      title: 'Middle Benches',
      dataIndex: 'middle_benches',
      key: 'middle_benches',
      render: v => <Tag color="gold">{v}</Tag>
    },
    {
      title: 'Right Benches',
      dataIndex: 'right_benches',
      key: 'right_benches',
      render: v => <Tag color="orange">{v}</Tag>
    },
    {
      title: 'Total Benches',
      dataIndex: 'total_benches',
      key: 'total_benches',
      render: v => <b>{v}</b>
    },
    {
      title: 'Capacity',
      dataIndex: 'capacity',
      key: 'capacity',
      render: c => <Tag color="green">{c} students</Tag>
    },
    {
      title: 'Action',
      key: 'action',
      render: (_, record) => (
        <Space>
          <Button icon={<EditOutlined />} size="small" onClick={() => handleEditClick(record)} />
          <Popconfirm
            title="Delete this classroom?"
            onConfirm={() => handleDelete(record.room_id)}
            okText="Yes" cancelText="No"
          >
            <Button danger icon={<DeleteOutlined />} size="small" />
          </Popconfirm>
        </Space>
      )
    }
  ]

  return (
    <div>
      <Title level={3}>Classrooms</Title>

      <Card title="Upload Classrooms Excel" style={{ marginBottom: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Alert
            message="Excel Format:"
            description={
              <ul style={{ margin: 0, paddingLeft: 16 }}>
                <li><b>room_number</b> — e.g. 3601</li>
                <li><b>left_benches</b>, <b>middle_benches</b>, <b>right_benches</b> — numbers</li>
                <li><b>seats_per_bench</b> — 2 or 3</li>
              </ul>
            }
            type="info"
            showIcon
          />
          <Upload accept=".xlsx" showUploadList={false} customRequest={handleUpload}>
            <Button icon={<UploadOutlined />} loading={uploading} type="primary">
              {uploading ? 'Uploading...' : 'Upload Classrooms Excel'}
            </Button>
          </Upload>
        </Space>
      </Card>

      <Card
        title="Add New Classroom"
        style={{ marginBottom: 16 }}
        extra={<Text type="secondary">Default: 6 benches per section</Text>}
      >
        <Form
          form={form}
          onFinish={handleAdd}
          layout="vertical"
          initialValues={{
            left_benches: 6,
            middle_benches: 6,
            right_benches: 6
          }}
        >
          <Row gutter={16}>
            <Col span={6}>
              <Form.Item name="room_number" label="Room Number"
                rules={[{ required: true, message: 'Enter room number' }]}>
                <Input placeholder="e.g. A101" size="large" />
              </Form.Item>
            </Col>
            <Col span={6}>
              <Form.Item name="seats_per_bench" label="Seats per Bench"
                rules={[{ required: true, message: 'Select seats per bench' }]}>
                <Select size="large" placeholder="Select">
                  <Select.Option value={2}>2 seats per bench</Select.Option>
                  <Select.Option value={3}>3 seats per bench</Select.Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>

          <Divider orientation="left" style={{ color: '#666', fontSize: 13 }}>
            Bench Row Configuration
          </Divider>

          <Row gutter={16}>
            <Col span={5}>
              <Form.Item name="left_benches" label="← Left Side Benches"
                rules={[{ required: true }]}>
                <InputNumber min={0} max={20}
                  style={{ width: '100%' }} size="large" />
              </Form.Item>
            </Col>
            <Col span={5}>
              <Form.Item name="middle_benches" label="↕ Middle Row Benches"
                rules={[{ required: true }]}>
                <InputNumber min={0} max={20}
                  style={{ width: '100%' }} size="large" />
              </Form.Item>
            </Col>
            <Col span={5}>
              <Form.Item name="right_benches" label="→ Right Side Benches"
                rules={[{ required: true }]}>
                <InputNumber min={0} max={20}
                  style={{ width: '100%' }} size="large" />
              </Form.Item>
            </Col>
            <Col span={5} style={{
              display: 'flex',
              alignItems: 'flex-end',
              paddingBottom: 24
            }}>
              <Button type="primary" htmlType="submit"
                icon={<PlusOutlined />} loading={submitting}
                size="large" style={{ width: '100%' }}>
                Add Classroom
              </Button>
            </Col>
          </Row>

          {/* Live preview */}
          <Form.Item noStyle shouldUpdate>
            {({ getFieldValue }) => {
              const l = getFieldValue('left_benches') || 0
              const m = getFieldValue('middle_benches') || 0
              const r = getFieldValue('right_benches') || 0
              const s = getFieldValue('seats_per_bench') || 0
              const total = l + m + r
              return (
                <div style={{
                  background: '#f0f4ff',
                  borderRadius: 8,
                  padding: '12px 20px',
                  display: 'flex',
                  gap: 16,
                  flexWrap: 'wrap',
                  alignItems: 'center'
                }}>
                  <Text type="secondary">Live Preview:</Text>
                  <Tag color="cyan">Left: {l}</Tag>
                  <Tag color="gold">Middle: {m}</Tag>
                  <Tag color="orange">Right: {r}</Tag>
                  <Tag color="purple">Total Benches: {total}</Tag>
                  <Tag color="green" style={{ fontSize: 14 }}>
                    Capacity: {total} × {s} = <b>{total * s} students</b>
                  </Tag>
                </div>
              )
            }}
          </Form.Item>
        </Form>
      </Card>

      <Card 
        title={`Total Classrooms: ${classrooms.length}`}
        extra={
          classrooms.length > 0 && (
            <Popconfirm
              title="Delete ALL classrooms?"
              description="This will also remove associated seating and invigilation allocations. Are you sure?"
              onConfirm={handleDeleteAllClassrooms}
              okText="Yes, Delete All"
              cancelText="No"
              okButtonProps={{ danger: true }}
            >
              <Button danger icon={<DeleteOutlined />}>Delete All Classrooms</Button>
            </Popconfirm>
          )
        }
      >
        <Table
          columns={columns}
          dataSource={classrooms}
          rowKey="room_id"
          loading={loading}
          pagination={{ pageSize: 10 }}
          scroll={{ x: true }}
        />
      </Card>

      <Modal
        title="Edit Classroom"
        open={editModalVisible}
        onCancel={() => setEditModalVisible(false)}
        footer={null}
        destroyOnClose
      >
        <Form form={editForm} onFinish={handleEditSubmit} layout="vertical">
          <Row gutter={16}>
            <Col span={12}>
              <Form.Item name="room_number" label="Room Number" rules={[{ required: true }]}>
                <Input />
              </Form.Item>
            </Col>
            <Col span={12}>
              <Form.Item name="seats_per_bench" label="Seats per Bench" rules={[{ required: true }]}>
                <Select>
                  <Select.Option value={2}>2</Select.Option>
                  <Select.Option value={3}>3</Select.Option>
                </Select>
              </Form.Item>
            </Col>
          </Row>
          <Row gutter={16}>
            <Col span={8}>
              <Form.Item name="left_benches" label="Left Benches" rules={[{ required: true }]}>
                <InputNumber min={0} max={20} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="middle_benches" label="Middle Benches" rules={[{ required: true }]}>
                <InputNumber min={0} max={20} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={8}>
              <Form.Item name="right_benches" label="Right Benches" rules={[{ required: true }]}>
                <InputNumber min={0} max={20} style={{ width: '100%' }} />
              </Form.Item>
            </Col>
          </Row>
          <Alert message="Changing the number of benches will clear previous allocations for this room." type="warning" showIcon style={{ marginBottom: 16 }} />
          <Button type="primary" htmlType="submit" style={{ width: '100%' }}>Update Classroom</Button>
        </Form>
      </Modal>
    </div>
  )
}

// =====================================================================
// 4. EXAMS PAGE
// =====================================================================
function Exams() {
  const [exams, setExams] = useState([])
  const [loading, setLoading] = useState(false)
  const [uploading, setUploading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [form] = Form.useForm()

  // Branch list and custom branch input
  const [branches, setBranches] = useState(['AIML', 'CSBS', 'CSDS', 'CSE', 'ISE', 'ECE', 'ME', 'CV'])
  const [customBranch, setCustomBranch] = useState('')
  const inputRef = useRef(null)

  // Filters
  const [filterBranch, setFilterBranch] = useState('All')
  const [filterSession, setFilterSession] = useState('All')
  const [filterDate, setFilterDate] = useState(null)

  // Bulk delete
  const [deleteSem, setDeleteSem] = useState(null)
  const [deleteBranch, setDeleteBranch] = useState('ALL')

  const fetchExams = async () => {
    setLoading(true)
    try {
      const res = await API.get('/api/exams')
      setExams(res.data.data || [])
    } catch {
      message.error('Failed to fetch exams')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchExams() }, [])

  const handleAddBranch = (e) => {
    e.preventDefault()
    if (customBranch && !branches.includes(customBranch)) {
      setBranches([...branches, customBranch])
      form.setFieldsValue({ branch: customBranch })
      setCustomBranch('')
      setTimeout(() => inputRef.current?.focus(), 0)
    }
  }

  const handleUpload = async ({ file }) => {
    const formData = new FormData()
    formData.append('file', file)
    setUploading(true)
    try {
      const res = await API.post('/api/exams/upload', formData)
      if (res.data.success) {
        message.success(res.data.message)
        fetchExams()
      } else {
        message.error(res.data.error)
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const handleAdd = async (values) => {
    setSubmitting(true)
    try {
      const payload = {
        ...values,
        date: values.date.format('YYYY-MM-DD')
      }
      const res = await API.post('/api/exams', payload)
      if (res.data.success) {
        message.success('Exam added successfully')
        form.resetFields()
        fetchExams()
      } else {
        message.error(res.data.error)
      }
    } catch {
      message.error('Failed to add exam')
    } finally {
      setSubmitting(false)
    }
  }

  const handleDelete = async (id) => {
    try {
      await API.delete(`/api/exams/${id}`)
      message.success('Exam deleted')
      fetchExams()
    } catch {
      message.error('Delete failed')
    }
  }

  const handleDeleteBySem = async () => {
    if (!deleteSem) return;
    try {
      const res = await API.delete(`/api/exams/sem/${deleteSem}?branch=${deleteBranch}`)
      if (res.data.success) {
        message.success(res.data.message)
        setDeleteSem(null)
        setDeleteBranch('ALL')
        fetchExams()
      } else {
        message.error(res.data.error)
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to delete exams by semester')
    }
  }

  const columns = [
    { title: 'ID', key: 'index', width: 60, render: (text, record, index) => index + 1 },
    { title: 'Subject', dataIndex: 'subject', key: 'subject' },
    {
      title: 'Session', dataIndex: 'session', key: 'session', width: 80,
      render: s => {
        const sess = s || 'MN'
        const displaySess = (sess === 'MN' || sess === 'FN') ? 'AM' : (sess === 'AN' ? 'PM' : sess)
        return <Tag color={(sess === 'MN' || sess === 'FN') ? 'cyan' : 'orange'}>{displaySess}</Tag>
      }
    },
    {
      title: 'Sem', dataIndex: 'sem', key: 'sem', width: 130,
      render: (sem, record) => (
        <Select
          value={sem || undefined}
          placeholder="Set Sem"
          style={{ width: 110 }}
          onChange={async (val) => {
            try {
              await API.put(`/api/exams/${record.id}`, { sem: val })
              message.success('Semester updated')
              fetchExams()
            } catch {
              message.error('Failed to update semester')
            }
          }}
        >
          {[1, 2, 3, 4, 5, 6, 7, 8].map(s => (
            <Select.Option key={s} value={s}>Sem {s}</Select.Option>
          ))}
        </Select>
      )
    },
    {
      title: 'Branch', dataIndex: 'branch', key: 'branch', width: 160,
      render: (branch, record) => (
        <Select
          value={branch}
          style={{ width: 120 }}
          onChange={async (val) => {
            try {
              await API.put(`/api/exams/${record.id}`, { branch: val })
              message.success('Branch updated')
              fetchExams()
            } catch {
              message.error('Failed to update branch')
            }
          }}
        >
          {branches.map(b => (
            <Select.Option key={b} value={b}>{b}</Select.Option>
          ))}
        </Select>
      )
    },
    {
      title: 'Action', key: 'action', width: 80,
      render: (_, record) => (
        <Popconfirm
          title="Delete this exam?"
          onConfirm={() => handleDelete(record.id)}
          okText="Yes" cancelText="No"
        >
          <Button danger icon={<DeleteOutlined />} size="small" />
        </Popconfirm>
      )
    }
  ]

  // Filtering
  const filteredExams = exams.filter(e => {
    const branchMatch = filterBranch === 'All' || e.branch === filterBranch
    const sessionMatch = filterSession === 'All' || (e.session || 'MN') === filterSession
    const dateMatch = !filterDate || e.date === filterDate.format('YYYY-MM-DD')
    return branchMatch && sessionMatch && dateMatch
  })

  // Grouping
  const groupedExams = {}
  filteredExams.forEach(e => {
    if (!groupedExams[e.date]) groupedExams[e.date] = []
    groupedExams[e.date].push(e)
  })
  const sortedDates = Object.keys(groupedExams).sort()

  return (
    <div>
      <Title level={3}>Exams / Timetable</Title>

      <Card title="Upload Timetable Excel" style={{ marginBottom: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <Alert
            message="Timetable Excel Format:"
            description={
              <ul style={{ margin: 0, paddingLeft: 16 }}>
                <li><b>Column A:</b> Date & Day (e.g. 08-06-2026 Monday)</li>
                <li><b>Column B:</b> 9:00-11:00 AM subjects (e.g. DBMS(AIML,CSDS))</li>
                <li><b>Column C:</b> 2:30-4:00 PM subjects (e.g. OS(AIML,CSBS))</li>
                <li>Each subject with branches in brackets, comma separated</li>
              </ul>
            }
            type="info"
            showIcon
          />
          <Upload accept=".xlsx" showUploadList={false} customRequest={handleUpload}>
            <Button icon={<UploadOutlined />} loading={uploading} type="primary">
              {uploading ? 'Uploading...' : 'Upload Timetable Excel'}
            </Button>
          </Upload>
        </Space>
      </Card>

      <Card title="Add Exam Manually" style={{ marginBottom: 16 }}>
        <Form form={form} onFinish={handleAdd} layout="vertical">
          <Row gutter={16}>
            <Col span={4}>
              <Form.Item name="subject" label="Subject" rules={[{ required: true, message: 'Enter subject' }]}>
                <Input placeholder="e.g. DBMS" />
              </Form.Item>
            </Col>
            <Col span={4}>
              <Form.Item name="date" label="Exam Date" rules={[{ required: true, message: 'Select date' }]}>
                <DatePicker style={{ width: '100%' }} />
              </Form.Item>
            </Col>
            <Col span={4}>
              <Form.Item name="session" label="Session" rules={[{ required: true, message: 'Select session' }]}>
                <Select placeholder="Session">
                  <Select.Option value="MN">AM (Morning)</Select.Option>
                  <Select.Option value="AN">PM (Afternoon)</Select.Option>
                </Select>
              </Form.Item>
            </Col>
            <Col span={3}>
              <Form.Item name="sem" label="Semester" rules={[{ required: true, message: 'Select sem' }]}>
                <Select placeholder="Sem">
                  {[1, 2, 3, 4, 5, 6, 7, 8].map(s => <Select.Option key={s} value={s}>Sem {s}</Select.Option>)}
                </Select>
              </Form.Item>
            </Col>
            <Col span={5}>
              <Form.Item name="branch" label="Branch" rules={[{ required: true, message: 'Select branch' }]}>
                <Select
                  placeholder="Select Branch"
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
                        <Button type="text" icon={<PlusOutlined />} onClick={handleAddBranch}>Add</Button>
                      </Space>
                    </>
                  )}
                  options={branches.map(b => ({ label: b, value: b }))}
                />
              </Form.Item>
            </Col>
            <Col span={4} style={{ display: 'flex', alignItems: 'flex-end', paddingBottom: 24 }}>
              <Button type="primary" htmlType="submit" icon={<PlusOutlined />} loading={submitting} style={{ width: '100%' }}>
                Add Exam
              </Button>
            </Col>
          </Row>
        </Form>
      </Card>

      <Card title={`Total Exams: ${filteredExams.length} of ${exams.length}`}>
        <Space style={{ marginBottom: 16 }} wrap>
          <Select
            value={filterBranch}
            onChange={setFilterBranch}
            style={{ width: 150 }}
            options={[{ label: 'All Branches', value: 'All' }, ...branches.map(b => ({ label: b, value: b }))]}
          />
          <Select
            value={filterSession}
            onChange={setFilterSession}
            style={{ width: 120 }}
            options={[
              { label: 'All Sessions', value: 'All' },
              { label: 'AM (Morning)', value: 'MN' },
              { label: 'PM (Afternoon)', value: 'AN' }
            ]}
          />
          <DatePicker
            placeholder="Filter by Date"
            value={filterDate}
            onChange={setFilterDate}
            style={{ width: 150 }}
            allowClear
          />
          <Button onClick={() => { setFilterBranch('All'); setFilterSession('All'); setFilterDate(null); }}>
            Clear Filters
          </Button>
          <Divider type="vertical" />
          <Space>
            <Select
              placeholder="Select Sem"
              style={{ width: 120 }}
              value={deleteSem}
              onChange={setDeleteSem}
              allowClear
            >
              {[1, 2, 3, 4, 5, 6, 7, 8].map(s => <Select.Option key={s} value={s}>Sem {s}</Select.Option>)}
            </Select>
            <Select
              placeholder="Select Branch"
              style={{ width: 140 }}
              value={deleteBranch}
              onChange={setDeleteBranch}
            >
              <Select.Option value="ALL">All Branches</Select.Option>
              {branches.map(b => <Select.Option key={b} value={b}>{b}</Select.Option>)}
            </Select>
            <Popconfirm
              title={`Delete exams for Sem ${deleteSem}${deleteBranch !== 'ALL' ? ' and Branch ' + deleteBranch : ''}?`}
              onConfirm={handleDeleteBySem}
              okText="Yes"
              cancelText="No"
              disabled={!deleteSem}
            >
              <Button danger disabled={!deleteSem} icon={<DeleteOutlined />}>Delete</Button>
            </Popconfirm>
          </Space>
        </Space>

        {sortedDates.length === 0 ? (
          <Empty description="No exams found matching filters" />
        ) : (
          sortedDates.map(date => {
            const dayExams = groupedExams[date].sort((a, b) => {
              const s1 = a.session || 'MN';
              const s2 = b.session || 'MN';
              if (s1 === 'MN' && s2 !== 'MN') return -1;
              if (s1 !== 'MN' && s2 === 'MN') return 1;
              return s1.localeCompare(s2);
            });
            return (
              <div key={date} style={{ marginBottom: 24 }}>
                <Title level={5} style={{ background: '#fafafa', padding: '12px 16px', margin: 0, borderTop: '1px solid #f0f0f0', borderLeft: '4px solid #1890ff' }}>
                  {date}
                </Title>
                <Table
                  columns={columns}
                  dataSource={dayExams}
                  rowKey="id"
                  pagination={false}
                  size="small"
                />
              </div>
            )
          })
        )}
      </Card>
    </div>
  )
}

// =====================================================================
// 5. ALLOCATION PAGE (Moved to src/pages/Allocation.jsx)
// =====================================================================

// =====================================================================
// 6. REPORTS PAGE
// =====================================================================
function Reports() {
  const navigate = useNavigate()
  const [sessionsStatus, setSessionsStatus] = useState(null)
  const [downloading, setDownloading] = useState({ pdf: false, word: false, excel: false })

  // Modal Preview States
  const [previewVisible, setPreviewVisible] = useState(false)
  const [previewData, setPreviewData] = useState({ allocations: [], roomSeats: [], classrooms: [] })
  const [loadingPreview, setLoadingPreview] = useState(false)
  const [previewTitle, setPreviewTitle] = useState('')

  const fetchStatus = () => {
    API.get('/api/reports/sessions_status').then(res => {
      if (res.data.success) {
        setSessionsStatus(res.data.data)
      }
    })
  }

  useEffect(() => {
    fetchStatus()
  }, [])

  const handleDownload = async (type, sessionKey = null, isGlobal = false) => {
    setDownloading(prev => ({ ...prev, [type]: true }))
    try {
      let res;
      let ext = type === 'pdf' ? 'pdf' : type === 'word' ? 'docx' : 'xlsx'
      let filename = '';

      if (isGlobal) {
        if (type === 'excel') {
          res = await API.get('/api/reports/all_sessions/excel', { responseType: 'blob' })
          filename = 'global_seating_arrangement.xlsx'
        } else if (type === 'word') {
          res = await API.get('/api/reports/all_sessions/word', { responseType: 'blob' })
          filename = 'global_seating_arrangement.docx'
        } else {
          res = await API.get('/api/reports/all_sessions/pdf', { responseType: 'blob' })
          filename = 'global_seating_arrangement.pdf'
        }
      } else {
        const [date, session] = sessionKey.split('_')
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
  }

  const handlePreview = async (sessionKey, isGlobal = false) => {
    setPreviewTitle(isGlobal ? 'Global Seating Preview' : `Seating Preview - ${sessionKey.replace('_', ' ')}`);
    setPreviewVisible(true);
    setLoadingPreview(true);
    try {
      const classRes = await API.get('/api/classrooms');
      const classrooms = classRes.data.data || [];

      let allocRes;
      if (isGlobal) {
        allocRes = await API.get('/api/allocation/global_pattern');
      } else {
        const [date, session] = sessionKey.split('_');
        allocRes = await API.get('/api/allocation/session', { params: { date, session } });
      }

      if (allocRes.data.success) {
        setPreviewData({
          allocations: allocRes.data.data || [],
          roomSeats: allocRes.data.seats || [],
          classrooms
        });
      } else {
        setPreviewData({ allocations: [], roomSeats: [], classrooms });
      }
    } catch {
      message.error('Failed to load preview');
      setPreviewData({ allocations: [], roomSeats: [], classrooms: [] });
    } finally {
      setLoadingPreview(false);
    }
  };

  const handleClear = async (sessionKey, isGlobal = false) => {
    try {
      if (isGlobal) {
        await Promise.all(sessionsStatus.global_sessions.map(sess => {
          const [date, session] = sess.key.split('_');
          return API.delete('/api/allocation/session', { params: { date, session } });
        }));
        message.success('Global allocations cleared');
      } else {
        const [date, session] = sessionKey.split('_');
        await API.delete('/api/allocation/session', { params: { date, session } });
        message.success('Session allocation cleared');
      }
      fetchStatus();
    } catch {
      message.error('Failed to clear allocation');
    }
  };

  if (!sessionsStatus) {
    return (
      <div>
        <Title level={3}>Reports</Title>
        <Spin tip="Loading sessions status..." size="large">
          <div style={{ padding: 50 }} />
        </Spin>
      </div>
    )
  }

  const { global_sessions, custom_sessions, unallocated_sessions } = sessionsStatus

  return (
    <div>
      <Title level={3}>Reports</Title>

      <Card
        title="Session Allocations"
        style={{ marginBottom: 24, boxShadow: '0 2px 6px rgba(0,0,0,0.04)' }}
      >
        <div style={{ overflowX: 'auto' }}>
          <table style={{ width: '100%', borderCollapse: 'collapse', textAlign: 'left' }}>
            <thead>
              <tr>
                <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Arrangement Type / Date</th>
                <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Status</th>
                <th style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', background: '#fafafa' }}>Actions</th>
              </tr>
            </thead>
            <tbody>
              {global_sessions.length > 0 && (
                <tr>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                    <strong>Same for All Exams (Global)</strong>
                    <div style={{ fontSize: '12px', color: '#8c8c8c', marginTop: 4 }}>
                      Applies to: {global_sessions.map(s => `${s.date} (${(s.session === 'MN' || s.session === 'FN') ? 'AM' : 'PM'})`).join(', ')}
                    </div>
                  </td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}><Tag color="green">Allocated (Global)</Tag></td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                    <Space>
                      <Button type="default" icon={<EyeOutlined />} onClick={() => handlePreview(null, true)}>Preview</Button>
                      <Button type="primary" danger icon={<FilePdfOutlined />} onClick={() => handleDownload('pdf', null, true)} loading={downloading.pdf}>PDF</Button>
                      <Button type="primary" style={{ background: '#1890ff', borderColor: '#1890ff' }} icon={<FileWordOutlined />} onClick={() => handleDownload('word', null, true)} loading={downloading.word}>Word</Button>
                      <Button type="primary" icon={<FileExcelOutlined />} style={{ background: '#52c41a', borderColor: '#52c41a' }} onClick={() => handleDownload('excel', null, true)} loading={downloading.excel}>Excel</Button>
                      <Popconfirm title="Clear global allocation?" onConfirm={() => handleClear(null, true)}>
                        <Button danger icon={<DeleteOutlined />}>Clear</Button>
                      </Popconfirm>
                    </Space>
                  </td>
                </tr>
              )}

              {custom_sessions.map(sess => (
                <tr key={sess.key}>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                    <strong>{sess.date}</strong> ({(sess.session === 'MN' || sess.session === 'FN') ? 'AM' : 'PM'})
                  </td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}><Tag color="blue">Allocated (Custom)</Tag></td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                    <Space>
                      <Button type="default" icon={<EyeOutlined />} onClick={() => handlePreview(sess.key, false)}>Preview</Button>
                      <Button type="primary" danger icon={<FilePdfOutlined />} onClick={() => handleDownload('pdf', sess.key, false)} loading={downloading.pdf}>PDF</Button>
                      <Button type="primary" style={{ background: '#1890ff', borderColor: '#1890ff' }} icon={<FileWordOutlined />} onClick={() => handleDownload('word', sess.key, false)} loading={downloading.word}>Word</Button>
                      <Button type="primary" icon={<FileExcelOutlined />} style={{ background: '#52c41a', borderColor: '#52c41a' }} onClick={() => handleDownload('excel', sess.key, false)} loading={downloading.excel}>Excel</Button>
                      <Popconfirm title="Clear this allocation?" onConfirm={() => handleClear(sess.key, false)}>
                        <Button danger icon={<DeleteOutlined />}>Clear</Button>
                      </Popconfirm>
                    </Space>
                  </td>
                </tr>
              ))}

              {unallocated_sessions.map(sess => (
                <tr key={sess.key}>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0', color: '#bfbfbf' }}>
                    <strong>{sess.date}</strong> ({(sess.session === 'MN' || sess.session === 'FN') ? 'AM' : 'PM'})
                  </td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}><Tag color="default">Not Allocated</Tag></td>
                  <td style={{ padding: '12px 16px', borderBottom: '1px solid #f0f0f0' }}>
                    <Space>
                      <Button
                        type="primary"
                        icon={<AppstoreOutlined />}
                        onClick={() => {
                          localStorage.setItem('allocationMode', 'single');
                          navigate('/allocation', { state: { sessionKey: sess.key } });
                        }}
                      >
                        Allocate Now
                      </Button>
                    </Space>
                  </td>
                </tr>
              ))}

              {global_sessions.length === 0 && custom_sessions.length === 0 && unallocated_sessions.length === 0 && (
                <tr>
                  <td colSpan={3} style={{ textAlign: 'center', padding: 24, color: '#8c8c8c' }}>
                    No exam sessions found.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </Card>

      <Modal
        title={previewTitle}
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={null}
        width={1000}
        destroyOnClose
      >
        <Spin spinning={loadingPreview}>
          <AllocationViewer
            classrooms={previewData.classrooms}
            roomSeats={previewData.roomSeats}
            allocations={previewData.allocations}
          />
        </Spin>
      </Modal>
    </div>
  )
}

// =====================================================================
// MAIN ROUTER SHELL
// =====================================================================
const menuItems = [
  { key: '/admin', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/students', icon: <TeamOutlined />, label: 'Students' },
  { key: '/classrooms', icon: <HomeOutlined />, label: 'Classrooms' },
  { key: '/exams', icon: <CalendarOutlined />, label: 'Exams' },
  { key: '/allocation', icon: <AppstoreOutlined />, label: 'Allocation' },
  { key: '/reports', icon: <FileTextOutlined />, label: 'Reports' },
  { key: '/teachers', icon: <IdcardOutlined />, label: 'Teachers' },
]

function LandingPage() {
  const navigate = useNavigate()
  const [authModal, setAuthModal] = useState({ visible: false, role: null })
  const [isSignUp, setIsSignUp] = useState(false)
  const [fullname, setFullname] = useState('')
  const [email, setEmail] = useState('')
  const [username, setUsername] = useState('')
  const [password, setPassword] = useState('')

  const handleAuth = async () => {
    try {
      if (isSignUp) {
        const res = await API.post('/api/auth/register', {
          fullname, email, username, password
        })
        if (res.data.success) {
          sessionStorage.setItem('authToken', res.data.token)
          sessionStorage.setItem('adminAuth', 'true')
          message.success('Registered and Signed in successfully!')
          setAuthModal({ visible: false, role: null })
          setIsSignUp(false)
          navigate('/admin')
        }
      } else {
        const res = await API.post('/api/auth/login', {
          username,
          password,
          role: authModal.role
        })

        if (res.data.success) {
          sessionStorage.setItem('authToken', res.data.token)

          if (authModal.role === 'admin') {
            sessionStorage.setItem('adminAuth', 'true')
            message.success('Admin Login Successful')
            setAuthModal({ visible: false, role: null })
            navigate('/admin')
          } else {
            sessionStorage.setItem('teacherAuth', 'true')
            message.success('Teacher Login Successful')
            setAuthModal({ visible: false, role: null })
            navigate('/teacher-portal')
          }
        }
      }
    } catch (err) {
      message.error(err.response?.data?.error || (isSignUp ? 'Registration failed' : 'Login failed'))
    }
  }

  const showModal = (role) => {
    setUsername('')
    setPassword('')
    setFullname('')
    setEmail('')
    setIsSignUp(false)
    setAuthModal({ visible: true, role })
  }

  return (
    <div style={{ display: 'flex', flexDirection: 'column', height: '100vh', justifyContent: 'center', alignItems: 'center', background: '#f0f2f5' }}>
      <Title level={2} style={{ marginBottom: 48 }}>🎓 Automatic Exam Seating System</Title>
      <Space size="large" wrap style={{ justifyContent: 'center' }}>
        <Card
          hoverable
          onClick={() => showModal('admin')}
          style={{ width: 320, height: 250, textAlign: 'center', borderRadius: 12, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}
        >
          <DashboardOutlined style={{ fontSize: 64, color: '#1890ff' }} />
          <Title level={3} style={{ marginTop: 16 }}>Admin Portal</Title>
          <Text type="secondary">Manage students, classrooms, exams and generate seating arrangements.</Text>
        </Card>
        <Card
          hoverable
          onClick={() => navigate('/student-portal')}
          style={{ width: 320, height: 250, textAlign: 'center', borderRadius: 12, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}
        >
          <UserOutlined style={{ fontSize: 64, color: '#52c41a' }} />
          <Title level={3} style={{ marginTop: 16 }}>Student Portal</Title>
          <Text type="secondary">View your exam seating allocation using your USN.</Text>
        </Card>
        <Card
          hoverable
          onClick={() => showModal('teacher')}
          style={{ width: 320, height: 250, textAlign: 'center', borderRadius: 12, display: 'flex', flexDirection: 'column', justifyContent: 'center' }}
        >
          <IdcardOutlined style={{ fontSize: 64, color: '#fa8c16' }} />
          <Title level={3} style={{ marginTop: 16 }}>Teacher Portal</Title>
          <Text type="secondary">View your invigilation duty and allocated classroom.</Text>
        </Card>
      </Space>

      <Modal
        title={authModal.role === 'admin' ? (isSignUp ? 'Admin Sign Up' : 'Admin Login') : 'Teacher Login'}
        open={authModal.visible}
        onOk={handleAuth}
        onCancel={() => setAuthModal({ visible: false, role: null })}
        okText={isSignUp ? "Sign Up" : "Login"}
        destroyOnClose
      >
        <Space direction="vertical" style={{ width: '100%', marginTop: 16 }}>
          {authModal.role === 'admin' && isSignUp && (
            <>
              <Input
                size="large"
                placeholder="Full Name"
                value={fullname}
                onChange={(e) => setFullname(e.target.value)}
              />
              <Input
                size="large"
                placeholder="Email"
                type="email"
                value={email}
                onChange={(e) => setEmail(e.target.value)}
              />
            </>
          )}
          <Input
            size="large"
            placeholder="Username"
            prefix={<UserOutlined />}
            value={username}
            onChange={(e) => setUsername(e.target.value)}
          />
          <Input.Password
            size="large"
            placeholder="Password"
            prefix={<LockOutlined />}
            value={password}
            onChange={(e) => setPassword(e.target.value)}
            onPressEnter={handleAuth}
          />
          {authModal.role === 'admin' && (
            <div style={{ textAlign: 'center', marginTop: 8 }}>
              {isSignUp ? (
                <Text type="secondary">
                  Already have an account? <a onClick={() => setIsSignUp(false)}>Log In</a>
                </Text>
              ) : (
                <Text type="secondary">
                  New Admin? <a onClick={() => setIsSignUp(true)}>Sign Up</a>
                </Text>
              )}
            </div>
          )}
        </Space>
      </Modal>
    </div>
  )
}

export default function App() {
  const navigate = useNavigate()
  const location = useLocation()
  const [changePwModal, setChangePwModal] = useState(false)
  const [oldPassword, setOldPassword] = useState('')
  const [newPassword, setNewPassword] = useState('')
  const [confirmPassword, setConfirmPassword] = useState('')
  const [changingPw, setChangingPw] = useState(false)

  const handleChangePassword = async () => {
    if (newPassword !== confirmPassword) {
      message.error('New passwords do not match')
      return
    }
    if (newPassword.length < 8) {
      message.error('New password must be at least 8 characters')
      return
    }
    setChangingPw(true)
    try {
      const res = await API.put('/api/auth/change-password', {
        old_password: oldPassword,
        new_password: newPassword
      })
      if (res.data.success) {
        message.success('Password changed successfully')
        setChangePwModal(false)
        setOldPassword('')
        setNewPassword('')
        setConfirmPassword('')
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to change password')
    } finally {
      setChangingPw(false)
    }
  }

  const isPublicPage = location.pathname === '/' || location.pathname === '/student-portal'

  // Teacher portal authentication check
  if (location.pathname === '/teacher-portal') {
    if (sessionStorage.getItem('teacherAuth') !== 'true') {
      return (
        <div style={{ textAlign: 'center', marginTop: '20vh' }}>
          <Alert message="Unauthorized" description="Please login from the home page." type="error" showIcon style={{ display: 'inline-block', textAlign: 'left' }} />
          <br /><br />
          <Button type="primary" onClick={() => navigate('/')}>Go to Home</Button>
        </div>
      )
    }
    return <TeacherPortal />
  }

  // Admin authentication check
  if (!isPublicPage && sessionStorage.getItem('adminAuth') !== 'true') {
    return (
      <div style={{ textAlign: 'center', marginTop: '20vh' }}>
        <Alert message="Unauthorized" description="Please login from the home page." type="error" showIcon style={{ display: 'inline-block', textAlign: 'left' }} />
        <br /><br />
        <Button type="primary" onClick={() => navigate('/')}>Go to Home</Button>
      </div>
    )
  }

  if (isPublicPage) {
    return (
      <Routes>
        <Route path="/" element={<LandingPage />} />
        <Route path="/student-portal" element={<StudentPortal />} />
      </Routes>
    )
  }

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={220} style={{ background: '#001529' }}>
        <div style={{
          color: 'white',
          padding: '16px',
          fontWeight: 'bold',
          fontSize: '14px',
          borderBottom: '1px solid #112240',
          textAlign: 'center'
        }}>
          🎓 Exam Seating System
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>

      <Layout>
        <Header style={{
          background: '#fff',
          padding: '0 24px',
          borderBottom: '1px solid #f0f0f0',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'space-between'
        }}>
          <Title level={4} style={{ margin: 0, color: '#001529' }}>
            Automatic Exam Seating Arrangement System
          </Title>
          <Space>
            <Button onClick={() => setChangePwModal(true)}>
              Change Password
            </Button>
            <Button
              type="primary"
              danger
              onClick={() => {
                sessionStorage.removeItem('authToken')
                sessionStorage.removeItem('adminAuth')
                navigate('/')
              }}
            >
              Logout
            </Button>
          </Space>
        </Header>

        <Content style={{
          padding: 24,
          background: '#f5f5f5',
          minHeight: 'calc(100vh - 64px)'
        }}>
          <Routes>
            <Route path="/admin" element={<Dashboard />} />
            <Route path="/students" element={<Students />} />
            <Route path="/classrooms" element={<Classrooms />} />
            <Route path="/exams" element={<Exams />} />
            <Route path="/allocation" element={<Allocation />} />
            <Route path="/reports" element={<Reports />} />
            <Route path="/teachers" element={<Teachers />} />
            {/* Catch-all for unknown admin routes, map to dashboard */}
            <Route path="*" element={<Dashboard />} />
          </Routes>
        </Content>
      </Layout>

      <Modal
        title="Change Password"
        open={changePwModal}
        onCancel={() => {
          setChangePwModal(false)
          setOldPassword('')
          setNewPassword('')
          setConfirmPassword('')
        }}
        footer={null}
        destroyOnClose
      >
        <Space direction="vertical" style={{ width: '100%', marginTop: 16 }}>
          <Input.Password
            placeholder="Current Password"
            value={oldPassword}
            onChange={(e) => setOldPassword(e.target.value)}
          />
          <Input.Password
            placeholder="New Password (min 8 characters)"
            value={newPassword}
            onChange={(e) => setNewPassword(e.target.value)}
          />
          <Input.Password
            placeholder="Confirm New Password"
            value={confirmPassword}
            onChange={(e) => setConfirmPassword(e.target.value)}
            onPressEnter={handleChangePassword}
          />
          <Button
            type="primary"
            block
            loading={changingPw}
            onClick={handleChangePassword}
          >
            Update Password
          </Button>
        </Space>
      </Modal>
    </Layout>
  )
}