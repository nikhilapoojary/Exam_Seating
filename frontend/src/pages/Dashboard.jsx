import { useEffect, useState } from 'react'
import { Card, Col, Row, Statistic, Typography, Alert } from 'antd'
import {
    TeamOutlined,
    HomeOutlined,
    CalendarOutlined,
    AppstoreOutlined
} from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Dashboard() {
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

    const cards = [
        { title: 'Total Students', value: stats.students, icon: <TeamOutlined style={{ fontSize: 32, color: '#1890ff' }} />, color: '#e6f7ff' },
        { title: 'Classrooms', value: stats.classrooms, icon: <HomeOutlined style={{ fontSize: 32, color: '#52c41a' }} />, color: '#f6ffed' },
        { title: 'Exams Scheduled', value: stats.exams, icon: <CalendarOutlined style={{ fontSize: 32, color: '#fa8c16' }} />, color: '#fff7e6' },
        { title: 'System Status', value: 'Active', icon: <AppstoreOutlined style={{ fontSize: 32, color: '#722ed1' }} />, color: '#f9f0ff' },
    ]

    return (
        <div>
            <Title level={3}>Dashboard</Title>
            <Alert
                message="System Ready — Upload students and exams, then generate seating allocation."
                type="info"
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
                                <Statistic title={card.title} value={card.value} />
                                {card.icon}
                            </div>
                        </Card>
                    </Col>
                ))}
            </Row>
        </div>
    )
}