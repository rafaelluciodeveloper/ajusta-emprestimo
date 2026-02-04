import requests

url = 'http://127.0.0.1:8000/ajusta'
files = {'file': ('test.csv', 'numeroInscricaoEmpregador;numeroInscricaoEstabelecimento;Outro\n123;123456789012;abc\n;;\n')}

try:
    response = requests.post(url, files=files)
    print(f"Status Code: {response.status_code}")
    print(f"Headers: {response.headers}")
    if response.status_code == 200:
        print("Content (first 100 chars):")
        print(response.content[:100])
    else:
        print("Error Content:")
        print(response.text)
except Exception as e:
    print(e)
