import os
import re
import requests

API_URL = os.environ.get('SENTINEL_API_URL', 'http://localhost:8000').rstrip('/')
UI_URL = os.environ.get('SENTINEL_UI_URL', 'http://localhost:8000').rstrip('/')


class ApiError(Exception):
    def __init__(self, message, status=0):
        super().__init__(message)
        self.status = status


class Client:
    def __init__(self, cookie=None):
        self.session = requests.Session()
        if isinstance(cookie, str) and re.fullmatch(r'[A-Za-z0-9_-]{32,128}', cookie):
            self.session.cookies.set('sentinel_session', cookie)

    def request(self, method, path, data=None, binary=False):
        try:
            response = self.session.request(method, API_URL + '/api' + path, json=data, timeout=(5, 180 if binary else 40))
        except requests.RequestException:
            raise ApiError('No se pudo conectar con FastAPI. Revisa el servicio Sentinel e intenta nuevamente.')
        if not response.ok:
            try:
                detail = response.json().get('detail', 'No se pudo completar la operación.')
                if isinstance(detail, list):
                    detail = '; '.join(str(item.get('msg', item)) for item in detail)
            except ValueError:
                detail = 'El servicio no devolvió una respuesta válida.'
            raise ApiError(str(detail), response.status_code)
        return response.content if binary else response.json()

    def get(self, path):
        return self.request('GET', path)

    def post(self, path, data=None):
        return self.request('POST', path, data)

    def download(self, path):
        return self.request('GET', path, binary=True)
