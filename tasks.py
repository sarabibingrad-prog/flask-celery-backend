import os
import dal
import logging
from celery import Celery
import refresh_def
from db import CreationStatus
from errors import IfaasServiceError, ProjectNotExist,QueryNotExist,TransactionError


logger = logging.getLogger(__name__)

DEFAULT_RETRY_DELAY=10
MAX_RETRIES=8

app = Celery(
    "critical_question",
    broker= os.environ.get("BROKER_URL","redis://localhost:6379/0"),
    backend= os.environ.get("BACKEND_URL","redis://localhost:6379/0"),
)

        

@app.task(bind=True , max_retries=MAX_RETRIES, default_retry_delay=DEFAULT_RETRY_DELAY)
def check_creation_status(self,project_name,if_name):
    try:
        query = refresh_def.refresh_creation_status(project_name,if_name)
        needs_retry = query["creation_status"] == "PENDING"
    except IfaasServiceError:
        logger.warning("service unavailable for %s/%s, will retry", project_name, if_name)
        needs_retry = True
    except (ProjectNotExist, QueryNotExist):
        logger.info("query %s/%s no longer exists, stopping", project_name, if_name)
        return
    except TransactionError:
        logger.error("transaction not found for %s/%s", project_name, if_name)
        dal.update_creation_status(project_name, if_name, CreationStatus.FAILED, None)
        return

    if not needs_retry:
        logger.info("query %s in project %s finished with status %s", if_name,project_name, query["creation_status"])
        return

    try:
        self.retry()
    except self.MaxRetriesExceededError:
        logger.error("giving up on query %s in project %s after %s retries", if_name,project_name, self.max_retries)
        dal.update_creation_status(project_name,if_name,CreationStatus.FAILED,None)

    