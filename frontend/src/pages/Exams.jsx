import { useEffect, useState } from 'react'
import {
    Table, Upload, Button, Form, Input,
    InputNumber, DatePicker, Typography,
    message, Popconfirm, Tag, Card, Row, Col, Space
} from 'antd'
import { UploadOutlined, PlusOutlined, DeleteOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Exams() {
    const [exams, setExams] = useState([])
    const [loading, setLoading] = useState(false)
    const [uploading, setUploading] = useState(false)
    const [submitting, setSubmitting] = useState(false)
    const [form] = Form.useForm()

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
        } catch {
            message.error('Upload failed')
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
            title: 'Date', dataIndex: 'date', key: 'date',
            render: d => <Tag color="blue">{d}</Tag>
        },
        {
            title: 'Sem', dataIndex: 'sem', key: 'sem',
            render: s => <Tag color="green">Sem {s}</Tag>
        },
        {
            title: 'Branch', dataIndex: 'branch', key: 'branch',
            render: b => <Tag color="orange">{b}</Tag>
        },
        {
            title: 'Action', key: 'action',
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

    return (
        <div>
            <Title level={3}>Exams / Timetable</Title>

            <Card title="Upload Timetable Excel" style={{ marginBottom: 16 }}>
                <Space direction="vertical">
                    <div><b>Excel columns required:</b> subject, date, sem, branch</div>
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
                        <Col span={6}>
                            <Form.Item name="subject" label="Subject"
                                rules={[{ required: true, message: 'Enter subject' }]}>
                                <Input placeholder="e.g. DBMS" />
                            </Form.Item>
                        </Col>
                        <Col span={6}>
                            <Form.Item name="date" label="Exam Date"
                                rules={[{ required: true, message: 'Select date' }]}>
                                <DatePicker style={{ width: '100%' }} />
                            </Form.Item>
                        </Col>
                        <Col span={4}>
                            <Form.Item name="sem" label="Semester"
                                rules={[{ required: true, message: 'Enter sem' }]}>
                                <InputNumber min={1} max={8} style={{ width: '100%' }} />
                            </Form.Item>
                        </Col>
                        <Col span={4}>
                            <Form.Item name="branch" label="Branch"
                                rules={[{ required: true, message: 'Enter branch' }]}>
                                <Input placeholder="e.g. CSE" />
                            </Form.Item>
                        </Col>
                        <Col span={4} style={{ display: 'flex', alignItems: 'flex-end', paddingBottom: 24 }}>
                            <Button type="primary" htmlType="submit"
                                icon={<PlusOutlined />} loading={submitting} style={{ width: '100%' }}>
                                Add Exam
                            </Button>
                        </Col>
                    </Row>
                </Form>
            </Card>

            <Card title={`Total Exams: ${exams.length}`}>
                <Table
                    columns={columns}
                    dataSource={exams}
                    rowKey="id"
                    loading={loading}
                    pagination={{ pageSize: 10 }}
                />
            </Card>
        </div>
    )
}