"""Models package - imports all models for SQLAlchemy registration."""
from app.models.user import User, Role
from app.models.college_structure import (
    Program,
    Branch,
    SubBranch,
    AdmissionYear,
    Semester,
    Section,
    AcademicGroup,
)
from app.models.notice import (
    Notice,
    NoticeType,
    NoticeStatus,
    NoticeAudience,
    NoticeHistory,
)
from app.models.notice_delivery import (
    NoticeDelivery,
    DeliveryStatus,
    NoticeForward,
    NoticeApproval,
    ReviewRequest,
)
from app.models.student_profile import StudentProfile, ProfileStatus
from app.models.staff_assignment import StaffAssignment
from app.models.embedding import NoticeEmbedding
from app.models.bookmark import Bookmark
from app.models.folder import Folder
from app.models.tag import Tag, NoticeTag

__all__ = [
    "User",
    "Role",
    "Program",
    "Branch",
    "SubBranch",
    "AdmissionYear",
    "Semester",
    "Section",
    "AcademicGroup",
    "Notice",
    "NoticeType",
    "NoticeStatus",
    "NoticeAudience",
    "NoticeHistory",
    "NoticeDelivery",
    "DeliveryStatus",
    "NoticeForward",
    "NoticeApproval",
    "ReviewRequest",
    "StudentProfile",
    "ProfileStatus",
    "StaffAssignment",
    "NoticeEmbedding",
    "Bookmark",
    "Folder",
    "Tag",
    "NoticeTag",
]