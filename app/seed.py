import uuid

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.auth import hash_token
from app.config import settings
from app.database import engine
from app.models import DeveloperConfig, Project, PropertyOffering, Role, User, utc_now


def seed_foundation() -> None:
    if settings.environment not in {"local", "test"}:
        raise RuntimeError("Fixture seeding is only allowed in local and test environments")
    if not settings.development_auth_token or not settings.development_advisor_token:
        raise RuntimeError("Both local development authentication tokens are required to seed users")

    with Session(engine) as db:
        if db.scalar(select(DeveloperConfig).where(DeveloperConfig.slug == settings.tenant_slug)):
            return
        developer_id = uuid.uuid4()
        developer = DeveloperConfig(
            id=developer_id,
            slug=settings.tenant_slug,
            display_name="Aster Living",
            timezone="Asia/Kolkata",
        )
        admin_role = Role(name="DEVELOPER_ADMIN", developer_id=developer_id)
        advisor_role = Role(name="SALES_ADVISOR", developer_id=developer_id)
        admin = User(
            developer_id=developer_id,
            email="admin@aster-living.test",
            display_name="Kavya Rao",
            token_hash=hash_token(settings.development_auth_token),
            roles=[admin_role],
        )
        advisor = User(
            developer_id=developer_id,
            email="advisor@aster-living.test",
            display_name="Arjun Nair",
            token_hash=hash_token(settings.development_advisor_token),
            roles=[advisor_role],
        )
        project_id = uuid.uuid4()
        project = Project(
            id=project_id,
            developer_id=developer_id,
            name="Aster Heights",
            location="Powai, Mumbai",
            publish_status="PUBLISHED",
            effective_at=utc_now(),
        )
        offering = PropertyOffering(
            project_id=project_id,
            configuration="2 BHK",
            carpet_area_sqft=780,
            price_min_inr=18_200_000,
            possession="December 2027",
            is_displayed=True,
            source_label="Approved Aster Heights price list v3",
        )
        db.add_all(
            [developer, admin_role, advisor_role, admin, advisor, project, offering]
        )
        db.commit()

