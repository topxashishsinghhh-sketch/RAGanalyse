"""Schemas package."""
from app.schemas.user import (
    UserCreate,
    UserUpdate,
    UserResponse,
    UserLogin,
    Token,
    TokenData,
)
from app.schemas.college_structure import (
    ProgramCreate,
    ProgramUpdate,
    ProgramResponse,
    BranchCreate,
    BranchUpdate,
    BranchResponse,
    SubBranchCreate,
    SubBranchUpdate,
    SubBranchResponse,
    AdmissionYearCreate,
    AdmissionYearUpdate,
    AdmissionYearResponse,
    SemesterCreate,
    SemesterUpdate,
    SemesterResponse,
    SectionCreate,
    SectionUpdate,
    SectionResponse,
    AcademicGroupCreate,
    AcademicGroupUpdate,
    AcademicGroupResponse,
    AcademicGroupTreeResponse,
)
from app.schemas.notice import (
    NoticeCreate,
    NoticeUpdate,
    NoticeResponse,
    NoticeListResponse,
    NoticeAudienceCreate,
    NoticeAudienceResponse,
    NoticeHistoryResponse,
    NoticePublishRequest,
    NoticeExtendRequest,
    NoticeReplaceRequest,
    NoticeCancelRequest,
    NoticeSearchRequest,
    NoticeSearchResult,
    NoticeCitedAnswer,
    NoticeCitation,
)
from app.schemas.student_profile import (
    StudentProfileCreate,
    StudentProfileUpdate,
    StudentProfileResponse,
    StudentProfileApprovalRequest,
)
from app.schemas.staff_assignment import (
    StaffAssignmentCreate,
    StaffAssignmentUpdate,
    StaffAssignmentResponse,
)
from app.schemas.bookmark import (
    BookmarkCreate,
    BookmarkResponse,
)
from app.schemas.folder import (
    FolderCreate,
    FolderUpdate,
    FolderResponse,
    FolderNoticeCreate,
)
from app.schemas.tag import (
    TagCreate,
    TagUpdate,
    TagResponse,
    NoticeTagCreate,
)
from app.schemas.common import (
    PaginatedResponse,
    ErrorResponse,
    SuccessResponse,
    MessageResponse,
)

__all__ = [
    # User
    "UserCreate",
    "UserUpdate",
    "UserResponse",
    "UserLogin",
    "Token",
    "TokenData",
    # College Structure
    "ProgramCreate",
    "ProgramUpdate",
    "ProgramResponse",
    "BranchCreate",
    "BranchUpdate",
    "BranchResponse",
    "SubBranchCreate",
    "SubBranchUpdate",
    "SubBranchResponse",
    "AdmissionYearCreate",
    "AdmissionYearUpdate",
    "AdmissionYearResponse",
    "SemesterCreate",
    "SemesterUpdate",
    "SemesterResponse",
    "SectionCreate",
    "SectionUpdate",
    "SectionResponse",
    "AcademicGroupCreate",
    "AcademicGroupUpdate",
    "AcademicGroupResponse",
    "AcademicGroupTreeResponse",
    # Notice
    "NoticeCreate",
    "NoticeUpdate",
    "NoticeResponse",
    "NoticeListResponse",
    "NoticeAudienceCreate",
    "NoticeAudienceResponse",
    "NoticeHistoryResponse",
    "NoticePublishRequest",
    "NoticeExtendRequest",
    "NoticeReplaceRequest",
    "NoticeCancelRequest",
    "NoticeSearchRequest",
    "NoticeSearchResult",
    "NoticeCitedAnswer",
    "NoticeCitation",
    # Student Profile
    "StudentProfileCreate",
    "StudentProfileUpdate",
    "StudentProfileResponse",
    "StudentProfileApprovalRequest",
    # Staff Assignment
    "StaffAssignmentCreate",
    "StaffAssignmentUpdate",
    "StaffAssignmentResponse",
    # Bookmark
    "BookmarkCreate",
    "BookmarkResponse",
    # Folder
    "FolderCreate",
    "FolderUpdate",
    "FolderResponse",
    "FolderNoticeCreate",
    # Tag
    "TagCreate",
    "TagUpdate",
    "TagResponse",
    "NoticeTagCreate",
    # Common
    "PaginatedResponse",
    "ErrorResponse",
    "SuccessResponse",
    "MessageResponse",
]