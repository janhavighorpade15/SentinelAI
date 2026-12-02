"""Domain models for SentinelAI."""

from app.models.ai_worker import AIWorker, AIWorkerStatus
from app.models.alert import Alert, AlertSeverity, AlertStatus
from app.models.association import user_roles
from app.models.camera import Camera, CameraStatus
from app.models.detection import Detection
from app.models.event import Event, EventType
from app.models.notification import Notification, NotificationStatus
from app.models.restricted_zone import RestrictedZone
from app.models.role import Role
from app.models.system_log import SystemLog
from app.models.user import User
