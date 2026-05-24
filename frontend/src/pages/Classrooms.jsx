import { useEffect, useState } from 'react'
import {
    Table, Button, Form, Input, InputNumber,
    Select, Typography, message, Popconfirm,
    Card, Row, Col, Tag, Space
} from 'antd'
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Classrooms() {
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
            title: 'Room Number', dataIndex: 'room_number', key: 'room_number',
            render: r => <Tag color="purple">{r}</Tag>
        },
        { title: 'Total Benches', dataIndex: 'total_benches', key: 'total_benches' },
        { title: 'Seats per Bench', dataIndex: 'seats_per_bench', key: 'seats_per_bench' },
        {
            title: 'Total Capacity', dataIndex: 'capacity', key: 'capacity',
            render: c => <Tag color="green">{c} students</Tag>
        },
        {
            title: 'Action', key: 'action',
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
            <Card title="Add New Classroom" style={{ marginBottom: 16 }}>
                <Form form={form} onFinish={handleAdd} layout="vertical">
                    <Row gutter={16}>
                        <Col span={6}>
                            <Form.Item name="room_number" label="Room Number"
                                rules={[{ required: true, message: 'Enter room number' }]}>
                                <Input placeholder="e.g. A101" />
                            </Form.Item>
                        </Col>
                        <Col span={6}>
                            <Form.Item name="total_benches" label="Total Benches"
                                rules={[{ required: true, message: 'Enter bench count' }]}>
                                <InputNumber min={1} max={100} style={{ width: '100%' }} placeholder="e.g. 18" />
                            </Form.Item>
                        </Col>
                        <Col span={6}>
                            <Form.Item name="seats_per_bench" label="Seats per Bench"
                                rules={[{ required: true, message: 'Select seats per bench' }]}>
                                <Select placeholder="Select">
                                    <Select.Option value={2}>2 seats</Select.Option>
                                    <Select.Option value={3}>3 seats</Select.Option>
                                </Select>
                            </Form.Item>
                        </Col>
                        <Col span={6} style={{ display: 'flex', alignItems: 'flex-end', paddingBottom: 24 }}>
                            <Button
                                type="primary"
                                htmlType="submit"
                                icon={<PlusOutlined />}
                                loading={submitting}
                                style={{ width: '100%' }}
                            >
                                Add Classroom
                            </Button>
                        </Col>
                    </Row>
                </Form>
            </Card>

            <Card title={`Total Classrooms: ${classrooms.length}`}>
                <Table
                    columns={columns}
                    dataSource={classrooms}
                    rowKey="room_id"
                    loading={loading}
                    pagination={{ pageSize: 10 }}
                />
            </Card>
        </div>
    )
}