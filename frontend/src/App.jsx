import { Layout, Menu, Typography } from 'antd'
import { Routes, Route, useNavigate, useLocation } from 'react-router-dom'
import {
  DashboardOutlined,
  TeamOutlined,
  HomeOutlined,
  CalendarOutlined,
  AppstoreOutlined,
  FileTextOutlined
} from '@ant-design/icons'

import Dashboard from './pages/Dashboard'
import Students from './pages/Students'
import Classrooms from './pages/Classrooms'
import Exams from './pages/Exams'
import Allocation from './pages/Allocation'
import Reports from './pages/Reports'

const { Sider, Content, Header } = Layout
const { Title } = Typography

const menuItems = [
  { key: '/', icon: <DashboardOutlined />, label: 'Dashboard' },
  { key: '/students', icon: <TeamOutlined />, label: 'Students' },
  { key: '/classrooms', icon: <HomeOutlined />, label: 'Classrooms' },
  { key: '/exams', icon: <CalendarOutlined />, label: 'Exams' },
  { key: '/allocation', icon: <AppstoreOutlined />, label: 'Allocation' },
  { key: '/reports', icon: <FileTextOutlined />, label: 'Reports' },
]

export default function App() {
  const navigate = useNavigate()
  const location = useLocation()

  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={220} style={{ background: '#001529' }}>
        <div style={{
          color: 'white',
          padding: '16px',
          fontWeight: 'bold',
          fontSize: '14px',
          borderBottom: '1px solid #112240',
          textAlign: 'center'
        }}>
          🎓 Exam Seating System
        </div>
        <Menu
          theme="dark"
          mode="inline"
          selectedKeys={[location.pathname]}
          items={menuItems}
          onClick={({ key }) => navigate(key)}
        />
      </Sider>

      <Layout>
        <Header style={{
          background: '#fff',
          padding: '0 24px',
          borderBottom: '1px solid #f0f0f0',
          display: 'flex',
          alignItems: 'center'
        }}>
          <Title level={4} style={{ margin: 0, color: '#001529' }}>
            Automatic Exam Seating Arrangement System
          </Title>
        </Header>

        <Content style={{
          padding: 24,
          background: '#f5f5f5',
          minHeight: 'calc(100vh - 64px)'
        }}>
          <Routes>
            <Route path="/" element={<Dashboard />} />
            <Route path="/students" element={<Students />} />
            <Route path="/classrooms" element={<Classrooms />} />
            <Route path="/exams" element={<Exams />} />
            <Route path="/allocation" element={<Allocation />} />
            <Route path="/reports" element={<Reports />} />
          </Routes>
        </Content>
      </Layout>
    </Layout>
  )
}