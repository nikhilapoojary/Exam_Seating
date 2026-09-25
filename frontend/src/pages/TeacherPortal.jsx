import { useState } from 'react'
import { Card, Input, Button, Typography, message, Table, Tag, Empty, Space, Alert } from 'antd'
import { SearchOutlined, IdcardOutlined, CalendarOutlined, EnvironmentOutlined, ClockCircleOutlined } from '@ant-design/icons'
import axios from 'axios'

const { Title, Text } = Typography

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000'
});
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default function TeacherPortal() {
  const [initials, setInitials] = useState('')
  const [loading, setLoading] = useState(false)
  const [duties, setDuties] = useState(null)
  const [teacherName, setTeacherName] = useState('')
  const [searched, setSearched] = useState(false)
  const [infoMessage, setInfoMessage] = useState('')

  const handleSearch = async () => {
    const trimmed = initials.trim().toUpperCase()
    if (!trimmed) {
      message.warning('Please enter your initials')
      return
    }

    setLoading(true)
    setSearched(true)
    setDuties(null)
    setTeacherName('')
    setInfoMessage('')

    try {
      const res = await API.get(`/api/teacher/duties/${trimmed}`)
      if (res.data.success) {
        setTeacherName(res.data.teacher_name || '')
        if (res.data.data && res.data.data.length > 0) {
          setDuties(res.data.data)
          message.success('Invigilation duties found!')
        } else {
          setInfoMessage(res.data.message || 'No duties assigned yet.')
        }
      }
    } catch (err) {
      if (err.response && err.response.status === 404) {
        message.error(err.response.data.message || 'No teacher found with these initials')
      } else {
        message.error('Failed to fetch duties. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  const columns = [
    {
      title: 'Date',
      dataIndex: 'date',
      key: 'date',
      render: text => (
        <Space>
          <CalendarOutlined style={{ color: '#1890ff' }} />
          <Text strong>{text}</Text>
        </Space>
      )
    },
    {
      title: 'Session',
      dataIndex: 'session',
      key: 'session',
      render: text => (
        <Tag
          icon={<ClockCircleOutlined />}
          color={text === 'Morning' ? 'cyan' : 'orange'}
          style={{ fontSize: 13, padding: '2px 10px' }}
        >
          {text}
        </Tag>
      )
    },
    {
      title: 'Classroom',
      dataIndex: 'room_number',
      key: 'room_number',
      render: r => (
        <Tag color="purple" style={{ fontSize: 14, padding: '2px 12px' }}>
          <EnvironmentOutlined /> {r}
        </Tag>
      )
    }
  ]

  return (
    <div style={{
      minHeight: '100vh',
      background: '#f0f2f5',
      display: 'flex',
      flexDirection: 'column',
      alignItems: 'center',
      paddingTop: '8vh'
    }}>
      <div style={{ textAlign: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ color: '#001529', margin: 0 }}>🎓 Teacher Invigilation Portal</Title>
        <Text type="secondary" style={{ fontSize: 16 }}>Enter your initials to view your allocated classrooms</Text>
      </div>

      <Card
        style={{
          width: '100%',
          maxWidth: duties ? 700 : 500,
          borderRadius: 12,
          boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
          transition: 'all 0.3s'
        }}
      >
        <div style={{ display: 'flex', gap: 8, marginBottom: (duties || infoMessage) ? 24 : 0 }}>
          <Input
            size="large"
            placeholder="Enter Your Initials (e.g. ABC)"
            prefix={<IdcardOutlined style={{ color: '#bfbfbf' }} />}
            value={initials}
            onChange={e => setInitials(e.target.value.toUpperCase())}
            onPressEnter={handleSearch}
            autoFocus
          />
          <Button
            type="primary"
            size="large"
            icon={<SearchOutlined />}
            onClick={handleSearch}
            loading={loading}
          >
            Search
          </Button>
        </div>

        {teacherName && duties && (
          <div style={{ marginBottom: 16, padding: '12px 16px', background: '#f6ffed', borderRadius: 8, border: '1px solid #b7eb8f' }}>
            <Text strong style={{ fontSize: 16, color: '#389e0d' }}>
              <IdcardOutlined /> Teacher: {teacherName}
            </Text>
          </div>
        )}

        {duties && (
          <Table
            columns={columns}
            dataSource={duties}
            rowKey={(record, index) => `${record.session_key}_${index}`}
            pagination={false}
            bordered
          />
        )}

        {infoMessage && teacherName && (
          <Alert
            message={`Teacher: ${teacherName}`}
            description={infoMessage}
            type="info"
            showIcon
            style={{ marginTop: 8 }}
          />
        )}

        {searched && !loading && !duties && !infoMessage && (
          <Empty
            description="No teacher found with these initials"
            style={{ marginTop: 24, marginBottom: 24 }}
          />
        )}
      </Card>
    </div>
  )
}
