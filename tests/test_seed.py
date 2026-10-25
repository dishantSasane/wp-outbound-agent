from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import engine
from app.models import Project, PropertyOffering


def test_seed_contains_approved_catalog_fixture():
    with Session(engine) as db:
        project = db.scalar(select(Project).where(Project.name == "Aster Heights"))
        offering = db.scalar(
            select(PropertyOffering).where(
                PropertyOffering.project_id == project.id,
                PropertyOffering.configuration == "2 BHK",
            )
        )

    assert project.publish_status == "PUBLISHED"
    assert offering.price_min_inr == 18_200_000
    assert offering.is_displayed is True

