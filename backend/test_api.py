import requests

def test_api():
    res1 = requests.get('http://127.0.0.1:5000/api/reports/all_sessions/pdf')
    print("ALL SESSIONS PDF:", res1.status_code, res1.text)

    res2 = requests.get('http://127.0.0.1:5000/api/reports/session/pdf?date=2026-06-10&session=MN')
    print("SESSION PDF:", res2.status_code, res2.text)

if __name__ == '__main__':
    test_api()
