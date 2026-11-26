import { useState } from 'react'
import { Card, Input, Button, Typography, message, Table, Tag, Empty, Space, Modal, Spin } from 'antd'
import { SearchOutlined, UserOutlined, BookOutlined, CalendarOutlined, EnvironmentOutlined, EyeOutlined } from '@ant-design/icons'
import axios from 'axios'
import AllocationViewer from '../components/AllocationViewer'

const { Title, Text } = Typography

const API = axios.create({
  baseURL: import.meta.env.VITE_API_URL || 'http://localhost:5000'
});
API.interceptors.request.use((config) => {
  const token = sessionStorage.getItem('authToken');
  if (token) config.headers.Authorization = `Bearer ${token}`;
  return config;
});

export default function StudentPortal() {
  const [usn, setUsn] = useState('')
  const [loading, setLoading] = useState(false)
  const [allocations, setAllocations] = useState(null)
  const [searched, setSearched] = useState(false)

  // Preview Modal States
  const [previewVisible, setPreviewVisible] = useState(false)
  const [previewData, setPreviewData] = useState({ allocations: [], roomSeats: [], classrooms: [] })
  const [loadingPreview, setLoadingPreview] = useState(false)
  const [previewTitle, setPreviewTitle] = useState('')
  const [previewTargetUsn, setPreviewTargetUsn] = useState('')

  const handleSearch = async () => {
    const trimmedUsn = usn.trim().toUpperCase()
    if (!trimmedUsn) {
      message.warning('Please enter your USN')
      return
    }

    setLoading(true)
    setSearched(true)
    setAllocations(null)

    try {
      const res = await API.get(`/api/student/seating/${trimmedUsn}`)
      if (res.data && res.data.length > 0) {
        setAllocations(res.data)
        message.success('Seating allocation found!')
      }
    } catch (err) {
      if (err.response && err.response.status === 404) {
        message.error(err.response.data.message || 'No seating allocation found for this USN')
      } else {
        message.error('Failed to fetch seating allocation. Please try again.')
      }
    } finally {
      setLoading(false)
    }
  }

  const handlePreview = async (record) => {
    const targetUsn = allocations?.[0]?.usn || usn.trim().toUpperCase();
    setPreviewTargetUsn(targetUsn);

    const title = record?.subject_name
      ? `Seating Preview - ${record.subject_name} (${record.exam_date} ${record.session})`
      : `Seating Allocation Preview - ${targetUsn}`;
    setPreviewTitle(title);
    setPreviewVisible(true);
    setLoadingPreview(true);

    try {
      const classRes = await API.get('/api/classrooms');
      const classrooms = classRes.data?.data || [];

      let allocRes = null;
      if (record?.raw_date && record?.raw_session) {
        try {
          const res = await API.get('/api/allocation/session', {
            params: { date: record.raw_date, session: record.raw_session }
          });
          if (res.data?.success && res.data.data && res.data.data.length > 0) {
            allocRes = res;
          }
        } catch (e) {
          console.warn('Session allocation fetch error, trying fallback', e);
        }
      }

      // If session-specific didn't return data, try global pattern
      if (!allocRes) {
        try {
          const globalRes = await API.get('/api/allocation/global_pattern');
          if (globalRes.data?.success && globalRes.data.data && globalRes.data.data.length > 0) {
            allocRes = globalRes;
          }
        } catch (e) {
          console.warn('Global pattern fetch error', e);
        }
      }

      if (allocRes?.data?.success) {
        setPreviewData({
          allocations: allocRes.data.data || [],
          roomSeats: allocRes.data.seats || [],
          classrooms
        });
      } else {
        setPreviewData({ allocations: [], roomSeats: [], classrooms });
        message.warning('No seating arrangement grid available for this exam');
      }
    } catch {
      message.error('Failed to load seating preview');
      setPreviewData({ allocations: [], roomSeats: [], classrooms: [] });
    } finally {
      setLoadingPreview(false);
    }
  };

  const columns = [
    {
      title: 'Subject',
      dataIndex: 'subject_name',
      key: 'subject_name',
      render: text => <b>{text}</b>
    },
    {
      title: 'Date & Session',
      key: 'date_session',
      render: (_, record) => (
        <Space direction="vertical" size={0}>
          <Text><CalendarOutlined /> {record.exam_date}</Text>
          <Tag color={record.session === 'Morning' ? 'cyan' : 'orange'}>{record.session}</Tag>
        </Space>
      )
    },
    {
      title: 'Room No.',
      dataIndex: 'room_number',
      key: 'room_number',
      render: r => <Tag color="purple" style={{ fontSize: 14 }}><EnvironmentOutlined /> {r}</Tag>
    },
    {
      title: 'Bench Section',
      dataIndex: 'bench_column',
      key: 'bench_column',
      render: text => <Tag color="blue">{text}</Tag>
    },
    {
      title: 'Seat Position',
      key: 'seat_position',
      render: (_, record) => (
        <div style={{ textAlign: 'center' }}>
          <div style={{ color: '#52c41a', fontSize: 18, fontWeight: 'bold' }}>{record.seat_label}</div>
          <div style={{ color: '#8c8c8c', fontSize: 12, marginTop: 2 }}>{record.pos_label}</div>
        </div>
      )
    },
    {
      title: 'Action',
      key: 'action',
      align: 'center',
      render: (_, record) => (
        <Button
          type="primary"
          ghost
          icon={<EyeOutlined />}
          onClick={() => handlePreview(record)}
        >
          Preview
        </Button>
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
      paddingTop: '8vh',
      paddingBottom: 40
    }}>
      <div style={{ textAlign: 'center', marginBottom: 24 }}>
        <Title level={2} style={{ color: '#001529', margin: 0 }}>🎓 Exam Seating Portal</Title>
        <Text type="secondary" style={{ fontSize: 16 }}>Find your allotted exam seat instantly</Text>
      </div>

      <Card 
        style={{ 
          width: '100%', 
          maxWidth: allocations ? 920 : 500, 
          borderRadius: 12,
          boxShadow: '0 4px 12px rgba(0,0,0,0.08)',
          transition: 'all 0.3s'
        }}
      >
        <div style={{ display: 'flex', gap: 8, marginBottom: allocations ? 24 : 0 }}>
          <Input 
            size="large"
            placeholder="Enter Your USN (e.g. 1RV26CS001)"
            prefix={<UserOutlined style={{ color: '#bfbfbf' }} />}
            value={usn}
            onChange={e => setUsn(e.target.value.toUpperCase())}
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

        {allocations && (
          <div>
            <div style={{ marginBottom: 16, padding: '12px 16px', background: '#e6f7ff', borderRadius: 8, border: '1px solid #91d5ff' }}>
              <Text strong style={{ fontSize: 16, color: '#0050b3' }}>
                <UserOutlined /> Student: {allocations[0].student_name} ({allocations[0].usn})
              </Text>
            </div>
            
            <Table 
              columns={columns} 
              dataSource={allocations} 
              rowKey={(record) => `${record.subject_name}_${record.exam_date}_${record.session}`}
              pagination={false}
              bordered
            />
          </div>
        )}

        {searched && !loading && !allocations && (
          <Empty 
            description="No seating allocations found for this USN" 
            style={{ marginTop: 24, marginBottom: 24 }}
          />
        )}
      </Card>

      <Modal
        title={
          <Space>
            <EyeOutlined style={{ color: '#1890ff' }} />
            <span>{previewTitle}</span>
          </Space>
        }
        open={previewVisible}
        onCancel={() => setPreviewVisible(false)}
        footer={null}
        width={1050}
        destroyOnClose
      >
        <div style={{ marginBottom: 16, display: 'flex', alignItems: 'center', gap: 12, flexWrap: 'wrap' }}>
          <Tag color="gold" style={{ fontSize: 13, padding: '4px 10px', borderRadius: 4 }}>
            Highlighted in Yellow: Your Allocated Seat ({previewTargetUsn})
          </Tag>
          <Text type="secondary" style={{ fontSize: 12 }}>
            Switch room tabs if your exam is in a different classroom.
          </Text>
        </div>
        <Spin spinning={loadingPreview} tip="Loading seating layout...">
          <AllocationViewer
            classrooms={previewData.classrooms}
            roomSeats={previewData.roomSeats}
            allocations={previewData.allocations}
            searchUsn={previewTargetUsn}
          />
        </Spin>
      </Modal>
    </div>
  )
}
