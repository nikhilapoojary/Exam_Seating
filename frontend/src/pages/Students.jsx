import { useEffect, useState } from 'react'
import {
    Table, Upload, Button, Typography,
    message, Popconfirm, Tag, Space, Card
} from 'antd'
import { UploadOutlined, DeleteOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Students() {
    const [students, setStudents] = useState([])
    const [loading, setLoading] = useState(false)
    const [uploading, setUploading] = useState(false)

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

    const handleUpload = async ({ file }) => {
        const formData = new FormData()
        formData.append('file', file)
        setUploading(true)
        try {
            const res = await API.post('/api/students/upload', formData)
            if (res.data.success) {
                message.success(res.data.message)
                fetchStudents()
            } else {
                message.error(res.data.error)
            }
        } catch {
            message.error('Upload failed')
        } finally {
            setUploading(false)
        }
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
                <Space direction="vertical">
                    <div><b>Upload Excel file</b> with columns: usn, name, sem, branch</div>
                    <Upload
                        accept=".xlsx"
                        showUploadList={false}
                        customRequest={handleUpload}
                    >
                        <Button
                            icon={<UploadOutlined />}
                            loading={uploading}
                            type="primary"
                        >
                            {uploading ? 'Uploading...' : 'Upload Students Excel'}
                        </Button>
                    </Upload>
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