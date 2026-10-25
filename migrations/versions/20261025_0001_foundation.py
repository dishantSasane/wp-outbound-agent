"""Create M1 identity, catalog and audit foundation."""

from alembic import op
import sqlalchemy as sa

revision = "20261025_0001"
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table(
        "developer_config",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("slug", sa.String(80), nullable=False),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("timezone", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("updated_at", sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint("id", name="pk_developer_config"),
    )
    op.create_index("ix_developer_config_slug", "developer_config", ["slug"], unique=True)
    op.create_table(
        "roles",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(64), nullable=False),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE", name="fk_roles_developer_id_developer_config"),
        sa.PrimaryKeyConstraint("id", name="pk_roles"),
        sa.UniqueConstraint("developer_id", "name", name="uq_roles_developer_id"),
    )
    op.create_index("ix_roles_developer_id", "roles", ["developer_id"])
    op.create_table(
        "users",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("email", sa.String(320), nullable=False),
        sa.Column("display_name", sa.String(160), nullable=False),
        sa.Column("token_hash", sa.String(64), nullable=False),
        sa.Column("status", sa.String(32), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE", name="fk_users_developer_id_developer_config"),
        sa.PrimaryKeyConstraint("id", name="pk_users"),
        sa.UniqueConstraint("developer_id", "email", name="uq_users_developer_id"),
        sa.UniqueConstraint("token_hash", name="uq_users_token_hash"),
    )
    op.create_index("ix_users_developer_id", "users", ["developer_id"])
    op.create_index("ix_users_status", "users", ["status"])
    op.create_table(
        "user_roles",
        sa.Column("user_id", sa.Uuid(), nullable=False),
        sa.Column("role_id", sa.Uuid(), nullable=False),
        sa.ForeignKeyConstraint(["role_id"], ["roles.id"], ondelete="CASCADE", name="fk_user_roles_role_id_roles"),
        sa.ForeignKeyConstraint(["user_id"], ["users.id"], ondelete="CASCADE", name="fk_user_roles_user_id_users"),
        sa.PrimaryKeyConstraint("user_id", "role_id", name="pk_user_roles"),
    )
    op.create_table(
        "projects",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("name", sa.String(160), nullable=False),
        sa.Column("location", sa.String(240), nullable=False),
        sa.Column("publish_status", sa.String(32), nullable=False),
        sa.Column("effective_at", sa.DateTime(timezone=True), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE", name="fk_projects_developer_id_developer_config"),
        sa.PrimaryKeyConstraint("id", name="pk_projects"),
        sa.UniqueConstraint("developer_id", "name", name="uq_projects_developer_id"),
    )
    op.create_index("ix_projects_developer_id", "projects", ["developer_id"])
    op.create_index("ix_projects_location", "projects", ["location"])
    op.create_index("ix_projects_publish_status", "projects", ["publish_status"])
    op.create_table(
        "property_offerings",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("project_id", sa.Uuid(), nullable=False),
        sa.Column("configuration", sa.String(64), nullable=False),
        sa.Column("carpet_area_sqft", sa.Integer(), nullable=False),
        sa.Column("price_min_inr", sa.Integer(), nullable=False),
        sa.Column("possession", sa.String(120), nullable=False),
        sa.Column("is_displayed", sa.Boolean(), nullable=False),
        sa.Column("source_label", sa.String(200), nullable=False),
        sa.ForeignKeyConstraint(["project_id"], ["projects.id"], ondelete="CASCADE", name="fk_property_offerings_project_id_projects"),
        sa.PrimaryKeyConstraint("id", name="pk_property_offerings"),
        sa.UniqueConstraint("project_id", "configuration", name="uq_property_offerings_project_id"),
    )
    op.create_index("ix_property_offerings_project_id", "property_offerings", ["project_id"])
    op.create_index("ix_property_offerings_configuration", "property_offerings", ["configuration"])
    op.create_index("ix_property_offerings_is_displayed", "property_offerings", ["is_displayed"])
    op.create_table(
        "audit_events",
        sa.Column("id", sa.Uuid(), nullable=False),
        sa.Column("developer_id", sa.Uuid(), nullable=False),
        sa.Column("actor_user_id", sa.Uuid(), nullable=True),
        sa.Column("action", sa.String(120), nullable=False),
        sa.Column("subject_type", sa.String(80), nullable=False),
        sa.Column("subject_id", sa.String(80), nullable=True),
        sa.Column("request_id", sa.String(80), nullable=False),
        sa.Column("created_at", sa.DateTime(timezone=True), nullable=False),
        sa.ForeignKeyConstraint(["actor_user_id"], ["users.id"], ondelete="SET NULL", name="fk_audit_events_actor_user_id_users"),
        sa.ForeignKeyConstraint(["developer_id"], ["developer_config.id"], ondelete="CASCADE", name="fk_audit_events_developer_id_developer_config"),
        sa.PrimaryKeyConstraint("id", name="pk_audit_events"),
    )
    op.create_index("ix_audit_events_developer_id", "audit_events", ["developer_id"])
    op.create_index("ix_audit_events_actor_user_id", "audit_events", ["actor_user_id"])
    op.create_index("ix_audit_events_action", "audit_events", ["action"])
    op.create_index("ix_audit_events_request_id", "audit_events", ["request_id"])


def downgrade() -> None:
    op.drop_table("audit_events")
    op.drop_table("property_offerings")
    op.drop_table("projects")
    op.drop_table("user_roles")
    op.drop_table("users")
    op.drop_table("roles")
    op.drop_table("developer_config")

