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
  PlusOutlined, FilePdfOutlined, FileExcelOutlined, ThunderboltOutlined,
  SearchOutlined
} from '@ant-design/icons'

// Axios base configuration
const API = axios.create({
  baseURL: 'http://localhost:5000'
})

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
// 2. STUDENTS PAGE
// =====================================================================
function Students() {
  const [students, setStudents] = useState([])
  const [loading, setLoading] = useState(false)
  const [fileList, setFileList] = useState([])
  const [uploading, setUploading] = useState(false)
  const [selectedBranch, setSelectedBranch] = useState(null)
  const [selectedSem, setSelectedSem] = useState(null)

  const fetchStudents = async () => {
    setLoading(true)
    try {
      const res = await API.get('/api/students')
      setStudents(res.data.data || [])
    } catch {
      message.error('Failed to fetch students')
    } finally {
      setLoading(false)
    }
  }

  useEffect(() => { fetchStudents() }, [])

  const handleUpload = async () => {
    if (fileList.length === 0) { message.warning('Please select a file first'); return }
    if (!selectedBranch) { message.warning('Please select a branch first'); return }
    if (!selectedSem) { message.warning('Please select a semester first'); return }

    const formData = new FormData()
    const actualFile = fileList[0].originFileObj || fileList[0]
    formData.append('file', actualFile)   // backend expects key 'file'
    formData.append('branch', selectedBranch)
    formData.append('sem', String(selectedSem))

    setUploading(true)
    try {
      const res = await API.post('/api/students/upload', formData)
      if (res.data.success) {
        message.success(`Uploaded: ${res.data.inserted} students added, ${res.data.skipped} skipped`)
        setFileList([])
        fetchStudents()
      } else {
        message.error(res.data.error)
      }
    } catch (error) {
      message.error(error.response?.data?.error || error.message || 'Upload failed')
    } finally {
      setUploading(false)
    }
  }

  const uploadProps = {
    onRemove: (file) => {
      setFileList(prev => prev.filter(item => item.uid !== file.uid))
    },
    beforeUpload: (file) => {
      setFileList(prev => [...prev, file])
      return false // Prevent automatic upload
    },
    fileList,
    multiple: true,
    accept: ".xlsx"
  }

  const handleDelete = async (usn) => {
    try {
      await API.delete(`/api/students/${usn}`)
      message.success('Student deleted')
      fetchStudents()
    } catch {
      message.error('Delete failed')
    }
  }

  const columns = [
    { title: 'USN', dataIndex: 'usn', key: 'usn', width: 150 },
    { title: 'Name', dataIndex: 'name', key: 'name' },
    {
      title: 'Branch', dataIndex: 'branch', key: 'branch',
      render: b => <Tag color="blue">{b}</Tag>
    },
    {
      title: 'Sem', dataIndex: 'sem', key: 'sem', width: 80,
      render: s => <Tag color="green">Sem {s}</Tag>
    },
    {
      title: 'Action', key: 'action', width: 100,
      render: (_, record) => (
        <Popconfirm
          title="Delete this student?"
          onConfirm={() => handleDelete(record.usn)}
          okText="Yes" cancelText="No"
        >
          <Button danger icon={<DeleteOutlined />} size="small" />
        </Popconfirm>
      )
    }
  ]

  return (
    <div>
      <Title level={3}>Students</Title>
      <Card style={{ marginBottom: 16 }}>
        <Space direction="vertical" style={{ width: '100%' }}>
          <div><b>Upload Excel file</b> — columns required: <code>usn</code>, <code>name</code></div>
          <Space wrap>
            <Select
              placeholder="Select Branch"
              style={{ width: 180 }}
              value={selectedBranch}
              onChange={setSelectedBranch}
              options={['AIML','CSBS','CSDS','CSE','ISE','ECE','ME','CV'].map(b => ({ label: b, value: b }))}
            />
            <Select
              placeholder="Select Semester"
              style={{ width: 160 }}
              value={selectedSem}
              onChange={setSelectedSem}
              options={[1,2,3,4,5,6,7,8].map(s => ({ label: `Sem ${s}`, value: s }))}
            />
          </Space>
          <Upload {...uploadProps}>
            <Button icon={<UploadOutlined />}>Select Excel File (.xlsx)</Button>
          </Upload>
          <Button
            type="primary"
            onClick={handleUpload}
            disabled={fileList.length === 0 || !selectedBranch || !selectedSem}
            loading={uploading}
            style={{ marginTop: 4 }}
          >
            {uploading ? 'Uploading...' : 'Upload'}
          </Button>
        </Space>
      </Card>

      <Card title={`Total Students: ${students.length}`}>
        <Table
          columns={columns}
          dataSource={students}
          rowKey="usn"
          loading={loading}
          pagination={{ pageSize: 10 }}
        />
      </Card>
    </div>
  )
}

// =====================================================================
// 3. CLASSROOMS PAGE
// =====================================================================
function Classrooms() {
  const [classrooms, setClassrooms] = useState([])
  const [loading, setLoading] = useState(false)
  const [submitting, setSubmitting] = useState(false)
  const [form] = Form.useForm()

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
        <Popconfirm
          title="Delete this classroom?"
          onConfirm={() => handleDelete(record.room_id)}
          okText="Yes" cancelText="No"
        >
          <Button danger icon={<DeleteOutlined />} size="small" />
        </Popconfirm>
      )
    }
  ]

  return (
    <div>
      <Title level={3}>Classrooms</Title>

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

      <Card title={`Total Classrooms: ${classrooms.length}`}>
        <Table
          columns={columns}
          dataSource={classrooms}
          rowKey="room_id"
          loading={loading}
          pagination={{ pageSize: 10 }}
          scroll={{ x: true }}
        />
      </Card>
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

  const columns = [
    { title: 'ID', dataIndex: 'id', key: 'id', width: 60 },
    { title: 'Subject', dataIndex: 'subject', key: 'subject' },
    {
      title: 'Session', dataIndex: 'session', key: 'session', width: 80,
      render: s => {
        const sess = s || 'MN'
        return <Tag color={sess === 'MN' ? 'cyan' : 'orange'}>{sess}</Tag>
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
                  <Select.Option value="MN">MN (Morning)</Select.Option>
                  <Select.Option value="AN">AN (Afternoon)</Select.Option>
                </Select>
              </Form.Item>
            </Col>
            <Col span={3}>
              <Form.Item name="sem" label="Semester" rules={[{ required: true, message: 'Select sem' }]}>
                <Select placeholder="Sem">
                  {[1,2,3,4,5,6,7,8].map(s => <Select.Option key={s} value={s}>Sem {s}</Select.Option>)}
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
              { label: 'MN (Morning)', value: 'MN' },
              { label: 'AN (Afternoon)', value: 'AN' }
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
        </Space>
        
        {sortedDates.length === 0 ? (
          <Empty description="No exams found matching filters" />
        ) : (
          sortedDates.map(date => {
            const dayExams = groupedExams[date].sort((a,b) => (a.session || 'MN').localeCompare(b.session || 'MN')).reverse()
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
// 5. ALLOCATION PAGE
// =====================================================================
function Allocation() {
  const navigate = useNavigate()

  const [exams, setExams] = useState([])
  const [classrooms, setClassrooms] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [mixSems, setMixSems] = useState(true)
  const [allocations, setAllocations] = useState([])
  const [roomSeats, setRoomSeats] = useState([])
  const [loading, setLoading] = useState(false)
  const [generating, setGenerating] = useState(false)
  const [searchUsn, setSearchUsn] = useState('')

  const [isErrorModalVisible, setIsErrorModalVisible] = useState(false)
  const [errorModalContent, setErrorModalContent] = useState({ students: 0, available: 0 })

  const fetchExams = async () => {
    try {
      const res = await API.get('/api/exams')
      setExams(res.data.data || [])
    } catch {
      message.error('Failed to fetch exams')
    }
  }

  useEffect(() => {
    fetchExams()
    API.get('/api/classrooms').then(res => setClassrooms(res.data.data || []))
  }, [])

  const fetchAllocations = async (sessionKey) => {
    if (!sessionKey) return
    const [date, session] = sessionKey.split('_')
    setLoading(true)
    try {
      const res = await API.get('/api/allocation/session', { params: { date, session } })
      if (res.data.success) {
        setAllocations(res.data.data || [])
        setRoomSeats(res.data.seats || [])
      } else {
        setAllocations([])
        setRoomSeats([])
      }
    } catch {
      setAllocations([])
      setRoomSeats([])
    } finally {
      setLoading(false)
    }
  }

  const handleSessionChange = (val) => {
    setSelectedSession(val)
    fetchAllocations(val)
  }

  const handleGenerate = async () => {
    if (!selectedSession) return message.warning('Select a session first')
    const [date, session] = selectedSession.split('_')
    setGenerating(true)
    try {
      const res = await API.post('/api/allocation/generate', { date, session, mix_sems: mixSems })
      if (res.data.success) {
        message.success(res.data.message)
        fetchAllocations(selectedSession)
      } else {
        handleGenerationError(res.data.error)
      }
    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed'
      handleGenerationError(errorMsg)
    } finally {
      setGenerating(false)
    }
  }

  const handleGenerationError = (errorMsg) => {
    const match = errorMsg.match(/Students:\s*(\d+),\s*Available:\s*(\d+)/i)
    if (match) {
      const x = parseInt(match[1])
      const y = parseInt(match[2])
      setErrorModalContent({ students: x, available: y })
      setIsErrorModalVisible(true)
    } else {
      message.error(errorMsg)
    }
  }

  const handleDragStart = (e, allocationId) => {
    e.dataTransfer.setData('text/plain', String(allocationId))
  }

  const handleDrop = async (e, targetSeatId) => {
    e.preventDefault()
    const allocationIdStr = e.dataTransfer.getData('text/plain')
    if (!allocationIdStr) return
    const allocationId = parseInt(allocationIdStr)

    try {
      const res = await API.put('/api/allocation/move', {
        allocation_id: allocationId,
        target_seat_id: targetSeatId
      })
      if (res.data.success) {
        message.success('Seat swapped successfully')
        fetchAllocations(selectedSession)
      } else {
        message.error(res.data.error)
      }
    } catch (err) {
      message.error(err.response?.data?.error || 'Failed to move seat')
    }
  }

  const handleDelete = async () => {
    if (!selectedSession) return
    const [date, session] = selectedSession.split('_')
    try {
      const res = await API.delete('/api/allocation/session', { params: { date, session } })
      if (res.data.success) {
        message.success(res.data.message)
        setAllocations([])
        setRoomSeats([])
      }
    } catch {
      message.error('Delete failed')
    }
  }

  const handleDownloadPdf = async () => {
    if (!selectedSession) return
    const [date, session] = selectedSession.split('_')
    try {
      message.loading('Generating PDF...', 1.5)
      const res = await API.get('/api/reports/session/pdf', {
        params: { date, session },
        responseType: 'blob'
      })
      const blob = new Blob([res.data], { type: 'application/pdf' })
      const link = document.createElement('a')
      link.href = window.URL.createObjectURL(blob)
      link.download = `seating_chart_${date}_${session}.pdf`
      link.click()
    } catch {
      message.error('Failed to download PDF')
    }
  }

  // Generate unique sessions lists from exams list
  const uniqueSessions = []
  const seenSessions = new Set()
  exams.forEach(e => {
    const key = `${e.date}_${e.session || 'MN'}`
    if (!seenSessions.has(key)) {
      seenSessions.add(key)
      uniqueSessions.push({
        key,
        date: e.date,
        session: e.session || 'MN',
        label: `${e.date} (${e.session || 'MN'})`
      })
    }
  })
  uniqueSessions.sort((a, b) => {
    if (a.date !== b.date) return b.date.localeCompare(a.date)
    return b.session.localeCompare(a.session)
  })

  // Exams in currently selected session
  const selectedSessionExams = selectedSession
    ? exams.filter(e => {
        const [date, session] = selectedSession.split('_')
        return e.date === date && (e.session || 'MN') === session
      })
    : []

  const hasExamsWithoutSem = selectedSessionExams.some(e => e.sem === null || e.sem === undefined)

  // Unique branches for branch colors
  const uniqueBranches = Array.from(new Set(allocations.map(a => a.branch).filter(Boolean)))
  const colorsList = ['#1890ff', '#52c41a', '#fa8c16', '#722ed1', '#eb2f96']
  const getBranchColor = (branch) => {
    if (!branch) return '#d9d9d9'
    const idx = uniqueBranches.indexOf(branch)
    if (idx !== -1) {
      return colorsList[idx % colorsList.length]
    }
    return '#d9d9d9'
  }

  const roomsUsed = Array.from(new Set(allocations.map(a => a.room_id).filter(Boolean))).length
  const uniqueRooms = Array.from(
    new Map(
      allocations
        .filter(a => a.room_id)
        .map(a => [a.room_id, a.room_number || `Room ${a.room_id}`])
    )
  )

  const renderColumnGroup = (roomConfig, type, startBench, count) => {
    const benches = []
    const spb = roomConfig.seats_per_bench || 2

    for (let i = 0; i < count; i++) {
      const benchNum = startBench + i
      benches.push(
        <div key={benchNum} style={{ display: 'flex', alignItems: 'center', gap: 12, marginBottom: 12 }}>
          <div style={{ width: 35, fontWeight: 'bold', fontSize: 12, color: '#8c8c8c', textAlign: 'right' }}>
            B{benchNum}
          </div>
          <div style={{ display: 'flex', gap: 8 }}>
            {Array.from({ length: spb }).map((_, idx) => {
              const seatPos = idx + 1
              const seatAlloc = allocations.find(
                a => a.room_id === roomConfig.room_id &&
                  a.bench_number === benchNum &&
                  a.seat_position === seatPos
              )
              const usn = seatAlloc?.usn || ''
              const branch = seatAlloc?.branch || ''
              const subject = seatAlloc?.subject || ''
              const displayName = usn ? usn.slice(-6) : '—'
              const isHighlighted = searchUsn && usn && usn.toUpperCase().includes(searchUsn)
              const bgColor = usn ? getBranchColor(branch) : '#f5f5f5'

              const seatObj = roomSeats.find(
                s => s.room_id === roomConfig.room_id &&
                  s.bench_number === benchNum &&
                  s.seat_position === seatPos
              )
              const seatId = seatObj?.seat_id

              return (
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
                  title={usn ? `${seatAlloc.student_name} (${branch})` : 'Empty Seat'}
                >
                  {usn ? (
                    <div style={{ display: 'flex', flexDirection: 'column', alignItems: 'center', lineHeight: '1.2' }}>
                      <span style={{ fontSize: '11px', fontWeight: 'bold' }}>{displayName}</span>
                      <span style={{ fontSize: '9px', opacity: 0.85, marginTop: 2 }}>{subject}</span>
                    </div>
                  ) : (
                    <span style={{ fontSize: '12px' }}>—</span>
                  )}
                </div>
              )
            })}
          </div>
        </div>
      )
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
    )
  }

  const renderRoomGrid = (roomId) => {
    const roomConfig = classrooms.find(c => c.room_id === parseInt(roomId))
    if (!roomConfig) return null

    const L = roomConfig.left_benches || 0
    const M = roomConfig.middle_benches || 0
    const R = roomConfig.right_benches || 0

    return (
      <div style={{ display: 'flex', justifyContent: 'center', gap: 40, padding: '24px 16px', overflowX: 'auto', backgroundColor: '#ffffff', borderRadius: 8, border: '1px solid #f0f0f0' }}>
        {renderColumnGroup(roomConfig, 'LEFT', 1, L)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'MIDDLE', L + 1, M)}
        <div style={{ width: 1, backgroundColor: '#f0f0f0', alignSelf: 'stretch', margin: '0 8px' }} />
        {renderColumnGroup(roomConfig, 'RIGHT', L + M + 1, R)}
      </div>
    )
  }

  return (
    <div style={{ padding: 24, background: '#f5f7fa', minHeight: '100vh' }}>
      <Title level={2} style={{ marginBottom: 24 }}>Seating Allocation</Title>

      <Card style={{ marginBottom: 24, boxShadow: '0 2px 8px rgba(0,0,0,0.06)' }}>
        <Row gutter={[16, 16]} align="middle">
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
        </Row>
      </Card>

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
                  onChange={e => setSearchUsn(e.target.value.toUpperCase())}
                  style={{ width: 280, height: 38, borderRadius: 6 }}
                  allowClear
                />
              </div>
            </div>

            {uniqueRooms.length > 1 ? (
              <Tabs defaultActiveKey={uniqueRooms[0][0].toString()} type="card">
                {uniqueRooms.map(([roomId, roomNum]) => (
                  <Tabs.TabPane tab={roomNum} key={roomId.toString()}>
                    {renderRoomGrid(roomId)}
                  </Tabs.TabPane>
                ))}
              </Tabs>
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
        title={<span style={{ color: '#ff4d4f', fontSize: 18, fontWeight: 'bold' }}>Not Enough Seats!</span>}
        visible={isErrorModalVisible}
        onCancel={() => setIsErrorModalVisible(false)}
        footer={[
          <Button key="cancel" size="large" onClick={() => setIsErrorModalVisible(false)}>
            Cancel
          </Button>,
          <Button key="go" type="primary" size="large" onClick={() => {
            setIsErrorModalVisible(false)
            navigate('/classrooms')
          }}>
            Go to Classrooms
          </Button>
        ]}
      >
        <div style={{ padding: '12px 0' }}>
          <p style={{ fontSize: 15, marginBottom: 12 }}>
            <strong>{errorModalContent.students}</strong> students need seats but only <strong>{errorModalContent.available}</strong> seats available.
          </p>
          <p style={{ fontSize: 15, color: '#595959' }}>
            Please add a new classroom with at least <strong>{errorModalContent.students - errorModalContent.available}</strong> more seats.
          </p>
        </div>
      </Modal>
    </div>
  )
}

// =====================================================================
// 6. REPORTS PAGE
// =====================================================================
function Reports() {
  const [exams, setExams] = useState([])
  const [selectedSession, setSelectedSession] = useState(null)
  const [downloading, setDownloading] = useState({ pdf: false, excel: false })

  useEffect(() => {
    API.get('/api/exams').then(res => setExams(res.data.data || []))
  }, [])

  const handleDownload = async (type) => {
    if (!selectedSession) return message.warning('Select a session first')
    const [date, session] = selectedSession.split('_')
    setDownloading(prev => ({ ...prev, [type]: true }))
    try {
      const res = await API.get(
        `/api/reports/session/${type}`,
        {
          params: { date, session },
          responseType: 'blob'
        }
      )
      const ext = type === 'pdf' ? 'pdf' : 'xlsx'
      const url = window.URL.createObjectURL(new Blob([res.data]))
      const link = document.createElement('a')
      link.href = url
      link.setAttribute('download', `seating_${date}_${session}.${ext}`)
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

  // Generate unique sessions lists from exams list
  const uniqueSessions = []
  const seenSessions = new Set()
  exams.forEach(e => {
    const key = `${e.date}_${e.session || 'MN'}`
    if (!seenSessions.has(key)) {
      seenSessions.add(key)
      uniqueSessions.push({
        key,
        date: e.date,
        session: e.session || 'MN',
        label: `${e.date} (${e.session || 'MN'})`
      })
    }
  })
  uniqueSessions.sort((a, b) => {
    if (a.date !== b.date) return b.date.localeCompare(a.date)
    return b.session.localeCompare(a.session)
  })

  return (
    <div>
      <Title level={3}>Reports</Title>

      <Alert
        message="Generate seating allocation first from the Allocation page before downloading reports."
        type="info"
        showIcon
        style={{ marginBottom: 16 }}
      />

      <Card title="Download Seating Report">
        <Space direction="vertical" size="large" style={{ width: '100%' }}>
          <div>
            <div style={{ marginBottom: 8 }}><b>Step 1:</b> Select an exam session</div>
            <Select
              placeholder="Select exam session"
              style={{ width: 400 }}
              onChange={setSelectedSession}
              value={selectedSession}
            >
              {uniqueSessions.map(s => (
                <Select.Option key={s.key} value={s.key}>
                  {s.label}
                </Select.Option>
              ))}
            </Select>
          </div>

          <div>
            <div style={{ marginBottom: 8 }}><b>Step 2:</b> Download report</div>
            <Row gutter={16}>
              <Col>
                <Button
                  type="primary"
                  danger
                  size="large"
                  icon={<FilePdfOutlined />}
                  loading={downloading.pdf}
                  onClick={() => handleDownload('pdf')}
                  disabled={!selectedSession}
                  style={{ background: '#ff4d4f', borderColor: '#ff4d4f' }}
                >
                  Download PDF
                </Button>
              </Col>
              <Col>
                <Button
                  type="primary"
                  size="large"
                  icon={<FileExcelOutlined />}
                  loading={downloading.excel}
                  onClick={() => handleDownload('excel')}
                  disabled={!selectedSession}
                  style={{ background: '#52c41a', borderColor: '#52c41a' }}
                >
                  Download Excel
                </Button>
              </Col>
            </Row>
          </div>
        </Space>
      </Card>
    </div>
  )
}

// =====================================================================
// MAIN ROUTER SHELL
// =====================================================================
const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/students', icon: <TeamOutlined />, label: 'Students' },
  { key: '/classrooms', icon: <HomeOutlined />, label: 'Classrooms' },
  { key: '/exams', icon: <CalendarOutlined />, label: 'Exams' },
  { key: '/allocation', icon: <AppstoreOutlined />, label: 'Allocation' },
  { key: '/reports', icon: <FileTextOutlined />, label: 'Reports' },
]

export default function App() {
  const navigate = useNavigate()
  const location = useLocation()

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
          alignItems: 'center'
        }}>
          <Title level={4} style={{ margin: 0, color: '#001529' }}>
            Automatic Exam Seating Arrangement System
          </Title>
        </Header>

        <Content style={{
          padding: 24,
          background: '#f5f5f5',
          minHeight: 'calc(100vh - 64px)'
        }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/students" element={<Students />} />
            <Route path="/classrooms" element={<Classrooms />} />
            <Route path="/exams" element={<Exams />} />
            <Route path="/allocation" element={<Allocation />} />
            <Route path="/reports" element={<Reports />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}