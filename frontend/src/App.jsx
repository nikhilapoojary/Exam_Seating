import { Layout, Menu } from 'antd'
import 'antd/dist/reset.css'

const { Sider, Content, Header } = Layout

const menuItems = [
  { key: '1', label: 'Dashboard' },
  { key: '2', label: 'Students' },
  { key: '3', label: 'Classrooms' },
  { key: '4', label: 'Timetable' },
  { key: '5', label: 'Allocation' },
  { key: '6', label: 'Reports' },
]

export default function App() {
  return (
    <Layout style={{ minHeight: '100vh' }}>
      <Sider width={220} style={{ background: '#001529' }}>
        <div style={{
          color: 'white',
          padding: '16px',
          fontWeight: 'bold',
          fontSize: '15px',
          borderBottom: '1px solid #112240'
        }}>
          Exam Seating System
        </div>
        <Menu
          theme="dark"
          mode="inline"
          defaultSelectedKeys={['1']}
          items={menuItems}
        />
      </Sider>
      <Layout>
        <Header style={{ background: '#fff', padding: '0 24px', fontSize: '18px', fontWeight: 600 }}>
          Admin Dashboard
        </Header>
        <Content style={{ padding: 24, background: '#f5f5f5' }}>
          <h2>Welcome! Phase 1 complete ✅</h2>
          <p>Sidebar is working. Pages will be added in Phase 6.</p>
        </Content>
      </Layout>
    </Layout>
  )
}