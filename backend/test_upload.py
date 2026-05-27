import urllib.request
import urllib.parse
import json

# create a dummy excel file? we can just use any bytes and give it .xlsx extension to see if it reaches the pd.read_excel line.
# If it reaches pd.read_excel, the error will be about invalid excel format, which is fine, we just want to know if it's getting the files.
boundary = '----WebKitFormBoundary7MA4YWxkTrZu0gW'
body = (
    f'--{boundary}\r\n'
    f'Content-Disposition: form-data; name="files"; filename="test.xlsx"\r\n'
    f'Content-Type: application/vnd.openxmlformats-officedocument.spreadsheetml.sheet\r\n\r\n'
    f'dummy data\r\n'
    f'--{boundary}--\r\n'
).encode('utf-8')

req = urllib.request.Request('http://localhost:5000/api/students/upload', data=body)
req.add_header('Content-Type', f'multipart/form-data; boundary={boundary}')

try:
    response = urllib.request.urlopen(req)
    print("SUCCESS", response.read().decode())
except urllib.error.HTTPError as e:
    print("HTTP ERROR", e.code, e.read().decode())
except Exception as e:
    print("ERROR", e)
