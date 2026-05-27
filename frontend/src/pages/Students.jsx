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
    const [fileList, setFileList] = useState([])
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

    const handleUpload = async () => {
        if (fileList.length === 0) return
        
        const formData = new FormData()
        fileList.forEach(file => {
            // Antd Upload wraps the File object in originFileObj
            formData.append('files', file.originFileObj || file)
        })
        
        setUploading(true)
        try {
            const res = await API.post('/api/students/upload', formData)
            if (res.data.success) {
                message.success(res.data.message)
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
                    <div><b>Upload Excel files</b> with columns: usn, name, sem, branch</div>
                    <Upload {...uploadProps}>
                        <Button icon={<UploadOutlined />}>Select Excel Files</Button>
                    </Upload>
                    <Button
                        type="primary"
                        onClick={handleUpload}
                        disabled={fileList.length === 0}
                        loading={uploading}
                        style={{ marginTop: 8 }}
                    >
                        {uploading ? 'Uploading...' : 'Upload Selected Files'}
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