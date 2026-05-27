import { useEffect, useState } from 'react'
import {
    Table, Button, Form, Input, InputNumber,
    Select, Typography, message, Popconfirm,
    Card, Row, Col, Tag, Divider
} from 'antd'
import { PlusOutlined, DeleteOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title, Text } = Typography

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