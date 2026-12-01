import pytest 
import dal
from app import app

@pytest.fixture
def client():
    dal.clear_projects()
    yield app.test_client()
    dal.clear_projects()
    