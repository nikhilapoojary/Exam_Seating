import { useEffect, useState } from 'react'
import {
    Select, Button, Typography, message,
    Table, Tag, Card, Row, Col,
    Statistic, Alert, Popconfirm
} from 'antd'
import { ThunderboltOutlined, DeleteOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Allocation() {
    const [exams, setExams] = useState([])
    const [selectedExam, setSelectedExam] = useState(null)
    const [allocations, setAllocations] = useState([])
    const [loading, setLoading] = useState(false)
    const [generating, setGenerating] = useState(false)

    useEffect(() => {
        API.get('/api/exams').then(res => setExams(res.data.data || []))
    }, [])

    const fetchAllocations = async (exam_id) => {
        setLoading(true)
        try {
            const res = await API.get(`/api/allocation/${exam_id}`)
            if (res.data.success) {
                setAllocations(res.data.data || [])
            } else {
                setAllocations([])
            }
        } catch {
            setAllocations([])
        } finally {
            setLoading(false)
        }
    }

    const handleExamChange = (val) => {
        setSelectedExam(val)
        fetchAllocations(val)
    }

    const handleGenerate = async () => {
        if (!selectedExam) return message.warning('Select an exam first')
        setGenerating(true)
        try {
            const res = await API.post('/api/allocation/generate', { exam_id: selectedExam })
            if (res.data.success) {
                message.success(res.data.message)
                fetchAllocations(selectedExam)
            } else {
                message.error(res.data.error)
            }
        } catch {
            message.error('Generation failed')
        } finally {
            setGenerating(false)
        }
    }

    const handleDelete = async () => {
        try {
            const res = await API.delete(`/api/allocation/${selectedExam}`)
            if (res.data.success) {
                message.success(res.data.message)
                setAllocations([])
            }
        } catch {
            message.error('Delete failed')
        }
    }

    const columns = [
        { title: '#', dataIndex: 'allocation_id', key: 'allocation_id', width: 60 },
        { title: 'USN', dataIndex: 'usn', key: 'usn' },
        { title: 'Student Name', dataIndex: 'student_name', key: 'student_name' },
        {
            title: 'Branch', dataIndex: 'branch', key: 'branch',
            render: b => <Tag color="blue">{b}</Tag>
        },
        {
            title: 'Room', dataIndex: 'room_id', key: 'room_id',
            render: r => <Tag color="purple">Room {r}</Tag>
        },
        {
            title: 'Bench', dataIndex: 'bench_number', key: 'bench_number',
            render: b => `Bench ${b}`
        },
        {
            title: 'Seat Position', dataIndex: 'seat_position', key: 'seat_position',
            render: s => <Tag color="green">Seat {s}</Tag>
        },
    ]

    const selectedExamData = exams.find(e => e.id === selectedExam)

    return (
        <div>
            <Title level={3}>Seating Allocation</Title>

            <Card style={{ marginBottom: 16 }}>
                <Row gutter={16} align="middle">
                    <Col span={10}>
                        <Select
                            placeholder="Select an exam to allocate"
                            style={{ width: '100%' }}
                            onChange={handleExamChange}
                            value={selectedExam}
                        >
                            {exams.map(e => (
                                <Select.Option key={e.id} value={e.id}>
                                    {e.subject} — Sem {e.sem} {e.branch} ({e.date})
                                </Select.Option>
                            ))}
                        </Select>
                    </Col>
                    <Col>
                        <Button
                            type="primary"
                            icon={<ThunderboltOutlined />}
                            loading={generating}
                            onClick={handleGenerate}
                            disabled={!selectedExam}
                        >
                            Generate Seating
                        </Button>
                    </Col>
                    <Col>
                        <Popconfirm
                            title="Clear all allocations for this exam?"
                            onConfirm={handleDelete}
                            okText="Yes" cancelText="No"
                            disabled={!selectedExam || allocations.length === 0}
                        >
                            <Button
                                danger
                                icon={<DeleteOutlined />}
                                disabled={!selectedExam || allocations.length === 0}
                            >
                                Clear Allocation
                            </Button>
                        </Popconfirm>
                    </Col>
                </Row>
            </Card>

            {selectedExamData && (
                <Row gutter={16} style={{ marginBottom: 16 }}>
                    <Col span={6}>
                        <Card>
                            <Statistic title="Subject" value={selectedExamData.subject} />
                        </Card>
                    </Col>
                    <Col span={6}>
                        <Card>
                            <Statistic title="Date" value={selectedExamData.date} />
                        </Card>
                    </Col>
                    <Col span={6}>
                        <Card>
                            <Statistic title="Semester" value={`Sem ${selectedExamData.sem}`} />
                        </Card>
                    </Col>
                    <Col span={6}>
                        <Card>
                            <Statistic title="Allocated Students" value={allocations.length} />
                        </Card>
                    </Col>
                </Row>
            )}

            {allocations.length > 0 ? (
                <Card title={`Seating Chart — ${allocations.length} students allocated`}>
                    <Table
                        columns={columns}
                        dataSource={allocations}
                        rowKey="allocation_id"
                        loading={loading}
                        pagination={{ pageSize: 15 }}
                    />
                </Card>
            ) : (
                selectedExam && !loading && (
                    <Alert
                        message="No allocation found for this exam. Click Generate Seating to create one."
                        type="warning"
                        showIcon
                    />
                )
            )}
        </div>
    )
}