import os
import requests
from errors import IfaasServiceError , IfaasBadRequestError , TransactionError , IfError


class IfaasClient:
    def __init__(self, base_url=None):
        url = base_url or os.environ.get("IFAAS_URL", "http://127.0.0.1:5001")
        self.base_url = url.rstrip("/")
        self.session = requests.Session()
        self.session.headers.update({"X-Deployment-Type": "IFAAS"})

    def create_if (self,name, properties):
        response = self._request( "POST" , "/if", json = {"name" : name , "properties" : properties})
        if response.status_code == 400 :
            raise IfaasBadRequestError()
        data = response.json()
        return data["transactionId"]


    def get_transaction(self, transaction_id):
        response = self._request( "GET" , f"/transactions/{transaction_id}")
        if response.status_code == 404 :
            raise TransactionError()
        return response.json()

    def execute_if(self, parameters , box_id):
        response = self._request("POST" , f"/if/{box_id}/execute",json = parameters )
        if response.status_code == 404: 
            raise IfError()
        if response.status_code == 400 :
            raise IfaasBadRequestError()
        data = response.json()
        return data["result"]


    def _request(self, method, path, **kwargs):
        try:
            response = self.session.request(
                method, self.base_url + path, timeout=5, **kwargs
            )
        except requests.RequestException as err:
            raise IfaasServiceError("service unavailable") from err

        if response.status_code >= 500:
            raise IfaasServiceError(f"service error {response.status_code}")

        return response