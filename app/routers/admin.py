from fastapi import APIRouter,Depends,status
from sqlalchemy.orm import Session
from ..models import User,Event,Registration
from ..database import get_db
from .auth import require_role

router=APIRouter(
    prefix="/admin",
    tags=["Admin"]
)

@router.get("/stats",status_code=status.HTTP_200_OK)
def get_admin_statistics(db:Session=Depends(get_db),current_user:User=Depends(require_role("admin"))):
    total_users=db.query(User).count()
    total_events=db.query(Event).count()
    upcoming_events=db.query(Event).filter(Event.status=="upcoming").count()
    cancelled_events=db.query(Event).filter(Event.status=="cancelled").count()
    completed_events=db.query(Event).filter(Event.status=="completed").count()
    active_registrations=db.query(Registration).filter(Registration.status=="registered").count()

    return{
        "total_users":total_users,
        "total_events":total_events,
        "upcoming_events":upcoming_events,
        "cancelled_events":cancelled_events,
        "completed_events":completed_events,
        "active_registrations":active_registrations

    }