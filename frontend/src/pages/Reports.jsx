import { useEffect, useState } from 'react'
import {
    Select, Button, Typography, Card,
    Row, Col, message, Space, Alert
} from 'antd'
import { FilePdfOutlined, FileExcelOutlined } from '@ant-design/icons'
import API from '../api/axios'

const { Title } = Typography

export default function Reports() {
    const [exams, setExams] = useState([])
    const [selectedExam, setSelectedExam] = useState(null)
    const [downloading, setDownloading] = useState({ pdf: false, excel: false })

    useEffect(() => {
        API.get('/api/exams').then(res => setExams(res.data.data || []))
    }, [])

    const handleDownload = async (type) => {
        if (!selectedExam) return message.warning('Select an exam first')
        setDownloading(prev => ({ ...prev, [type]: true }))
        try {
            const res = await API.get(
                `/api/reports/${selectedExam}/${type}`,
                { responseType: 'blob' }
            )
            const exam = exams.find(e => e.id === selectedExam)
            const ext = type === 'pdf' ? 'pdf' : 'xlsx'
            const url = window.URL.createObjectURL(new Blob([res.data]))
            const link = document.createElement('a')
            link.href = url
            link.setAttribute('download', `seating_${exam?.subject}_${exam?.date}.${ext}`)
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
                        <div style={{ marginBottom: 8 }}><b>Step 1:</b> Select an exam</div>
                        <Select
                            placeholder="Select exam"
                            style={{ width: 400 }}
                            onChange={setSelectedExam}
                            value={selectedExam}
                        >
                            {exams.map(e => (
                                <Select.Option key={e.id} value={e.id}>
                                    {e.subject} — Sem {e.sem} {e.branch} ({e.date})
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
                                    disabled={!selectedExam}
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
                                    disabled={!selectedExam}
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