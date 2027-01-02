"""Add delivery tracking, forwarding, approval workflow, and review requests.

Revision ID: 002
Revises: 001
Create Date: 2025-01-02 00:00:00.000000

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID
import uuid

# revision identifiers, used by Alembic.
revision = '002'
down_revision = '001'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # Notice deliveries table - tracks per-recipient delivery status
    op.create_table(
        'notice_deliveries',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('user_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_group_id', UUID(as_uuid=True), sa.ForeignKey('academic_groups.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('status', sa.String(20), default='pending', nullable=False, index=True),
        sa.Column('first_opened_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('last_opened_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('acknowledged_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('done_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('forwarded_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('forwarded_from_delivery_id', UUID(as_uuid=True), sa.ForeignKey('notice_deliveries.id', ondelete='SET NULL'), nullable=True),
        sa.Column('forward_note', sa.Text(), nullable=True),
        sa.Column('task_due_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_unique_constraint('uq_notice_delivery_unique', 'notice_deliveries', ['notice_id', 'user_id'])
    op.create_index('ix_notice_delivery_notice_status', 'notice_deliveries', ['notice_id', 'status'])
    op.create_index('ix_notice_delivery_user_status', 'notice_deliveries', ['user_id', 'status'])
    op.create_index('ix_notice_delivery_group_status', 'notice_deliveries', ['academic_group_id', 'status'])

    # Notice forwards table - tracks when teachers forward notices
    op.create_table(
        'notice_forwards',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('forwarded_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('academic_group_ids', UUID(as_uuid=True), sa.ARRAY(UUID(as_uuid=True)), nullable=False),
        sa.Column('forward_note', sa.Text(), nullable=True),
        sa.Column('task_due_date', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
    )
    op.create_index('ix_notice_forward_notice', 'notice_forwards', ['notice_id'])

    # Notice approvals table - for teacher-created notices pending admin approval
    op.create_table(
        'notice_approvals',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True, unique=True),
        sa.Column('teacher_id', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('status', sa.String(20), default='pending', nullable=False, index=True),
        sa.Column('reviewed_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('reviewed_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('rejection_reason', sa.Text(), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_notice_approval_status', 'notice_approvals', ['status'])

    # Review requests table - for questions/review requests on notices
    op.create_table(
        'review_requests',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, default=uuid.uuid4),
        sa.Column('notice_id', UUID(as_uuid=True), sa.ForeignKey('notices.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('requested_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='CASCADE'), nullable=False, index=True),
        sa.Column('quoted_clause', sa.Text(), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('status', sa.String(20), default='open', nullable=False, index=True),
        sa.Column('admin_reply', sa.Text(), nullable=True),
        sa.Column('replied_by', UUID(as_uuid=True), sa.ForeignKey('users.id', ondelete='SET NULL'), nullable=True),
        sa.Column('replied_at', sa.DateTime(timezone=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    op.create_index('ix_review_request_notice_status', 'review_requests', ['notice_id', 'status'])
    op.create_index('ix_review_request_requester_status', 'review_requests', ['requested_by', 'status'])


def downgrade() -> None:
    op.drop_index('ix_review_request_requester_status', table_name='review_requests')
    op.drop_index('ix_review_request_notice_status', table_name='review_requests')
    op.drop_table('review_requests')
    op.drop_index('ix_notice_approval_status', table_name='notice_approvals')
    op.drop_table('notice_approvals')
    op.drop_index('ix_notice_forward_notice', table_name='notice_forwards')
    op.drop_table('notice_forwards')
    op.drop_index('ix_notice_delivery_group_status', table_name='notice_deliveries')
    op.drop_index('ix_notice_delivery_user_status', table_name='notice_deliveries')
    op.drop_index('ix_notice_delivery_notice_status', table_name='notice_deliveries')
    op.drop_constraint('uq_notice_delivery_unique', 'notice_deliveries', type_='unique')
    op.drop_table('notice_deliveries')