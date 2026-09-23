import re

file_path = r'src\pages\Allocation.jsx'
with open(file_path, 'r', encoding='utf-8') as f:
    content = f.read()

# 1. Update imports
content = content.replace(
    "from 'antd';",
    ", Typography } from 'antd';"
)
content = content.replace(
    "from '@ant-design/icons';",
    ", WarningOutlined } from '@ant-design/icons';"
)

# 2. Add state variables
content = content.replace(
    'const [isErrorModalVisible, setIsErrorModalVisible] = useState(false);',
    'const [isErrorModalVisible, setIsErrorModalVisible] = useState(false);\n  const [extraSeatsModalVisible, setExtraSeatsModalVisible] = useState(false);\n  const [extraSeatsCount, setExtraSeatsCount] = useState(0);'
)

# 3. Update handleGenerationError
old_err_fn = '''  const handleGenerationError = (errorMsg) => {
    const match = errorMsg.match(/Students:\\s*(\\d+),\\s*Available:\\s*(\\d+)/i);
    if (match) {
      const x = parseInt(match[1], 10);
      const y = parseInt(match[2], 10);
      setErrorModalContent({ students: x, available: y });
      setIsErrorModalVisible(true);
    } else {
      setOtherError(errorMsg);
    }
  };'''

new_err_fn = '''  const handleGenerationError = (errorMsg, extraSeats) => {
    const match = errorMsg.match(/Students:\\s*(\\d+),\\s*Available:\\s*(\\d+)/i);
    if (match) {
      const x = parseInt(match[1], 10);
      const y = parseInt(match[2], 10);
      setErrorModalContent({ students: x, available: y });
      setIsErrorModalVisible(true);
    } else if (extraSeats !== undefined && extraSeats > 0) {
      setExtraSeatsCount(extraSeats);
      setExtraSeatsModalVisible(true);
    } else {
      setOtherError(errorMsg);
    }
  };'''

content = content.replace(old_err_fn, new_err_fn)

# 4. Update handleGenerate calls
content = re.sub(r'handleGenerationError\(res\.data\.error\);', r'handleGenerationError(res.data.error, res.data.extra_seats);', content)

old_catch = '''    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed';
      handleGenerationError(errorMsg);
    }'''

new_catch = '''    } catch (err) {
      const errorMsg = err.response?.data?.error || 'Generation failed';
      const extraSeats = err.response?.data?.extra_seats;
      handleGenerationError(errorMsg, extraSeats);
    }'''

content = content.replace(old_catch, new_catch)

# 5. Remove the old inline button we added before
old_alert = '''        {otherError && (
          <Alert
            message={otherError}
            type="error"
            showIcon
            style={{ marginTop: 16 }}
            action={
              <Button size="small" type="primary" danger onClick={() => navigate('/classrooms')}>
                Go to Classrooms
              </Button>
            }
          />
        )}'''

new_alert = '''        {otherError && (
          <Alert
            message={otherError}
            type="error"
            showIcon
            style={{ marginTop: 16 }}
          />
        )}'''
content = content.replace(old_alert, new_alert)

# 5.5 Make sure the alert doesn't show at all for this error! 
# Actually, if we hit this error, we don't set otherError, we set extraSeatsModalVisible. 
# So otherError won't be shown anyway! The above code works.

# 6. Add the Modal JSX at the end of the return statement before </Spin>
modal_jsx = '''      <Modal
        centered
        footer={null}
        width={480}
        open={extraSeatsModalVisible}
        onCancel={() => setExtraSeatsModalVisible(false)}
      >
        <div style={{ textAlign: 'center', padding: '20px 0' }}>
          <div style={{ 
            width: 64, height: 64, borderRadius: '50%', background: '#fff1f0', 
            display: 'flex', alignItems: 'center', justifyContent: 'center', 
            margin: '0 auto 16px' 
          }}>
            <WarningOutlined style={{ fontSize: 32, color: '#ff4d4f' }} />
          </div>
          <Typography.Title level={4} style={{ fontWeight: 600, marginTop: 0 }}>
            Not Enough Seats Available
          </Typography.Title>
          <div style={{ fontSize: 15, color: '#595959', lineHeight: 1.6, marginBottom: 24 }}>
            All remaining students have the same exam, so middle seats would be left empty.{' '}
            <strong style={{ color: '#ff4d4f' }}>{extraSeatsCount}</strong> extra seats are required. Add more rooms/benches or mix exams.
          </div>
          <div style={{ display: 'flex', justifyContent: 'center', gap: 12 }}>
            <Button size="large" onClick={() => setExtraSeatsModalVisible(false)}>
              Close
            </Button>
            <Button size="large" type="primary" danger onClick={() => {
              setExtraSeatsModalVisible(false);
              navigate('/classrooms');
            }}>
              Go to Classrooms
            </Button>
          </div>
        </div>
      </Modal>

      <Modal'''

content = content.replace('      <Modal', modal_jsx, 1)

with open(file_path, 'w', encoding='utf-8') as f:
    f.write(content)

print('Updated Allocation.jsx successfully.')
