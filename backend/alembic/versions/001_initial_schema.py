"""Initial schema migration.

Revision ID: 001
Revises: 
Create Date: 2024-12-23 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
import uuid

# revision identifiers, used by Alembic.
revision = '001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Create pgvector extension
    op.execute('CREATE EXTENSION IF NOT EXISTS vector')

    # Users table
    op.create_table(
        'users',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('email', sa.String(255), unique=True, nullable=False, index=True),
        sa.Column('hashed_password', sa.String(255), nullable=False),
        sa.Column('full_name', sa.String(255), nullable=False),
        sa.Column('role', sa.String(20), nullable=False, default='student', index=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('is_verified', sa.Boolean(), default=False, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('last_login_at', sa.DateTime(timezone=True), nullable=True),
    )
    op.create_index('ix_users_email_active', 'users', ['email', 'is_active'])

    # Programs table
    op.create_table(
        'programs',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('code', sa.String(20), unique=True, nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('has_branches', sa.Boolean(), default=True, nullable=False),
        sa.Column('has_sub_branches', sa.Boolean(), default=True, nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('display_order', sa.Integer(), default=0, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )

    # Branches table
    op.create_table(
        'branches',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('program_id', UUID(as_uuid=True), sa.ForeignKey('programs.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('code', sa.String(20), nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('has_sub_branches', sa.Boolean(), default=True, nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('display_order', sa.Integer(), default=0, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_branch_program_code', 'branches', ['program_id', 'code'])
    op.create_unique_constraint('uq_branch_program_name', 'branches', ['program_id', 'name'])
    op.create_index('ix_branch_program_active', 'branches', ['program_id', 'is_active'])

    # Sub-branches table
    op.create_table(
        'sub_branches',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('branch_id', UUID(as_uuid=True), sa.ForeignKey('branches.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('code', sa.String(20), nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('display_order', sa.Integer(), default=0, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_sub_branch_branch_code', 'sub_branches', ['branch_id', 'code'])
    op.create_unique_constraint('uq_sub_branch_branch_name', 'sub_branches', ['branch_id', 'name'])
    op.create_index('ix_sub_branch_branch_active', 'sub_branches', ['branch_id', 'is_active'])

    # Admission years table
    op.create_table(
        'admission_years',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('program_id', UUID(as_uuid=True), sa.ForeignKey('programs.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('branch_id', UUID(as_uuid=True), sa.ForeignKey('branches.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('sub_branch_id', UUID(as_uuid=True), sa.ForeignKey('sub_branches.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('year', sa.Integer(), nullable=False, index=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_admission_year_unique', 'admission_years', ['program_id', 'branch_id', 'sub_branch_id', 'year'])
    op.create_index('ix_admission_year_program_branch_year', 'admission_years', ['program_id', 'branch_id', 'year'])

    # Semesters table
    op.create_table(
        'semesters',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('admission_year_id', UUID(as_uuid=True), sa.ForeignKey('admission_years.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('number', sa.Integer(), nullable=False),
        sa.Column('name', sa.String(50), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_semester_year_number', 'semesters', ['admission_year_id', 'number'])
    op.create_index('ix_semester_admission_year_active', 'semesters', ['admission_year_id', 'is_active'])

    # Sections table
    op.create_table(
        'sections',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('semester_id', UUID(as_uuid=True), sa.ForeignKey('semesters.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(10), nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_section_semester_name', 'sections', ['semester_id', 'name'])
    op.create_index('ix_section_semester_active', 'sections', ['semester_id', 'is_active'])

    # Academic groups table
    op.create_table(
        'academic_groups',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('program_id', UUID(as_uuid=True), sa.ForeignKey('programs.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('branch_id', UUID(as_uuid=True), sa.ForeignKey('branches.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('sub_branch_id', UUID(as_uuid=True), sa.ForeignKey('sub_branches.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('admission_year_id', UUID(as_uuid=True), sa.ForeignKey('admission_years.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('semester_id', UUID(as_uuid=True), sa.ForeignKey('semesters.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('section_id', UUID(as_uuid=True), sa.ForeignKey('sections.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_academic_group_unique', 'academic_groups', ['program_id', 'branch_id', 'sub_branch_id', 'admission_year_id', 'semester_id', 'section_id'])
    op.create_index('ix_academic_group_lookup', 'academic_groups', ['program_id', 'branch_id', 'sub_branch_id', 'admission_year_id', 'semester_id', 'section_id', 'is_active'])

    # Notices table
    op.create_table(
        'notices',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('title', sa.String(500), nullable=False),
        sa.Column('type', sa.String(20), nullable=False, index=True),
        sa.Column('content', sa.Text(), nullable=False),
        sa.Column('summary', sa.Text(), nullable=True),
        sa.Column('source_file_path', sa.String(500), nullable=True),
        sa.Column('source_file_name', sa.String(255), nullable=True),
        sa.Column('page_count', sa.Integer(), nullable=True),
        sa.Column('is_for_all_students', sa.Boolean(), default=False, nullable=False, index=True),
        sa.Column('posted_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
        sa.Column('valid_from', sa.DateTime(timezone=True), nullable=False, index=True),
        sa.Column('valid_until', sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column('action_deadline', sa.DateTime(timezone=True), nullable=True, index=True),
        sa.Column('is_until_replaced', sa.Boolean(), default=False, nullable=False),
        sa.Column('status', sa.String(20), default='scheduled', nullable=False, index=True),
        sa.Column('replaces_notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('replaced_by_notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='SET NULL'), nullable=True, index=True),
        sa.Column('cancelled_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('cancellation_reason', sa.Text(), nullable=True),
        sa.Column('created_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('updated_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
        sa.Column('published_at', sa.DateTime(timezone=True), nullable=True, index=True),
    )
    op.create_index('ix_notice_type_status', 'notices', ['type', 'status'])
    op.create_index('ix_notice_validity_range', 'notices', ['valid_from', 'valid_until'])
    op.create_index('ix_notice_action_deadline', 'notices', ['action_deadline'])
    op.create_index('ix_notice_posted_type', 'notices', ['posted_at', 'type'])

    # Notice audiences table
    op.create_table(
        'notice_audiences',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_group_id', UUID(as_uuid=True), sa.ForeignKey('academic_groups.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_notice_audience_unique', 'notice_audiences', ['notice_id', 'academic_group_id'])
    op.create_index('ix_notice_audience_notice_group', 'notice_audiences', ['notice_id', 'academic_group_id'])

    # Notice history table
    op.create_table(
        'notice_history',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('changed_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('field_name', sa.String(100), nullable=False),
        sa.Column('old_value', sa.Text(), nullable=True),
        sa.Column('new_value', sa.Text(), nullable=True),
        sa.Column('change_type', sa.String(50), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False, index=True),
    )
    op.create_index('ix_notice_history_notice_created', 'notice_history', ['notice_id', 'created_at'])

    # Student profiles table
    op.create_table(
        'student_profiles',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, unique=True, index=True),
        sa.Column('academic_group_id', UUID(as_uuid=True), sa.ForeignKey('academic_groups.id', ondelete='RESTRICT'), nullable=False, index=True),
        sa.Column('status', sa.String(30), default='pending', nullable=False, index=True),
        sa.Column('roll_number', sa.String(50), nullable=True, index=True),
        sa.Column('registration_number', sa.String(50), nullable=True, index=True),
        sa.Column('approved_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('approved_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_student_profile_status_group', 'student_profiles', ['status', 'academic_group_id'])
    op.create_index('ix_student_profile_roll', 'student_profiles', ['roll_number'])

    # Staff assignments table
    op.create_table(
        'staff_assignments',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('staff_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_group_id', UUID(as_uuid=True), sa.ForeignKey('academic_groups.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('assigned_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='RESTRICT'), nullable=False),
        sa.Column('can_publish', sa.Boolean(), default=True, nullable=False),
        sa.Column('is_active', sa.Boolean(), default=True, nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_staff_assignment_unique', 'staff_assignments', ['staff_id', 'academic_group_id'])
    op.create_index('ix_staff_assignment_staff_active', 'staff_assignments', ['staff_id', 'is_active'])
    op.create_index('ix_staff_assignment_group_active', 'staff_assignments', ['academic_group_id', 'is_active'])

    # Notice embeddings table
    op.create_table(
        'notice_embeddings',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('chunk_index', sa.Integer(), nullable=False),
        sa.Column('chunk_text', sa.Text(), nullable=False),
        sa.Column('chunk_start_char', sa.Integer(), nullable=False),
        sa.Column('chunk_end_char', sa.Integer(), nullable=False),
        sa.Column('page_number', sa.Integer(), nullable=True),
        sa.Column('embedding', sa.ARRAY(sa.Float()), nullable=False),  # Will be vector(384) after pgvector
        sa.Column('model_name', sa.String(255), nullable=False, default='BAAI/bge-small-en-v1.5'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_embedding_notice_chunk', 'notice_embeddings', ['notice_id', 'chunk_index'])
    op.create_index('ix_embedding_notice_chunk', 'notice_embeddings', ['notice_id', 'chunk_index'])

    # Bookmarks table
    op.create_table(
        'bookmarks',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('note', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_bookmark_user_notice', 'bookmarks', ['user_id', 'notice_id'])
    op.create_index('ix_bookmark_user_created', 'bookmarks', ['user_id', 'created_at'])

    # Folders table
    op.create_table(
        'folders',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(255), nullable=False),
        sa.Column('description', sa.Text(), nullable=True),
        sa.Column('color', sa.String(7), default='#3B82F6', nullable=False),
        sa.Column('parent_folder_id', UUID(as_uuid=True), sa.ForeignKey('folders.id', ondelete='CASCADE'), nullable=True, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_folder_user_parent', 'folders', ['user_id', 'parent_folder_id'])

    # Folder notices table
    op.create_table(
        'folder_notices',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('folder_id', UUID(as_uuid=True), sa.ForeignKey('folders.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_folder_notice_unique', 'folder_notices', ['folder_id', 'notice_id'])

    # Tags table
    op.create_table(
        'tags',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('name', sa.String(50), nullable=False),
        sa.Column('color', sa.String(7), default='#6B7280', nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_tag_user_name', 'tags', ['user_id', 'name'])
    op.create_index('ix_tag_user_created', 'tags', ['user_id', 'created_at'])

    # Notice tags table
    op.create_table(
        'notice_tags',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('tag_id', UUID(as_uuid=True), sa.ForeignKey('tags.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_notice_tag_unique', 'notice_tags', ['notice_id', 'tag_id'])

    # Create vector index for embeddings (HNSW)
    op.execute('''
        CREATE INDEX IF NOT EXISTS ix_embedding_vector_hnsw 
        ON notice_embeddings 
        USING hnsw (embedding vector_cosine_ops)
        WITH (m = 16, ef_construction = 64)
    ''')


def downgrade() -> None:
    op.drop_index('ix_embedding_vector_hnsw', table_name='notice_embeddings')
    op.drop_table('notice_tags')
    op.drop_table('tags')
    op.drop_table('folder_notices')
    op.drop_table('folders')
    op.drop_table('bookmarks')
    op.drop_table('notice_embeddings')
    op.drop_table('staff_assignments')
    op.drop_table('student_profiles')
    op.drop_table('notice_history')
    op.drop_table('notice_audiences')
    op.drop_table('notices')
    op.drop_table('academic_groups')
    op.drop_table('sections')
    op.drop_table('semesters')
    op.drop_table('admission_years')
    op.drop_table('sub_branches')
    op.drop_table('branches')
    op.drop_table('programs')
    op.drop_table('users')
    op.execute('DROP EXTENSION IF EXISTS vector')