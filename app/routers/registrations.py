from fastapi import APIRouter,Depends,HTTPException,status
from sqlalchemy.orm import Session
from ..database import get_db
from .auth import get_current_user
from ..models import User,Event,Registration
from sqlalchemy.exc import IntegrityError
from datetime import timezone,datetime
from ..schemas import RegistrationResponse
from typing import List

router=APIRouter(
    prefix="/registrations",
    tags=["registrations"]
)

@router.post("/{event_id}", status_code=status.HTTP_201_CREATED)
def register_for_event(event_id: int,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    event = db.query(Event).filter(Event.id == event_id).with_for_update().first()

    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    if event.date < datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Cannot register for a past event")

    if (current_user.role == "organizer"and event.organizer_id == current_user.id):
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Organizers cannot register for their own events")


    registration = db.query(Registration).filter(Registration.event_id == event_id,Registration.user_id == current_user.id).first()

    if registration and registration.status=="registered":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="You have already registered for this event")

    if registration and registration.status=="cancelled":
        event_capacity=db.query(Event).filter(Event.id==event_id,registration.status=="registered").count()
        if event_capacity>=event.capacity:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="event is full")
        registration.status="registered"
        db.commit()
        return {"message": "Successfully registered again for the event"}

    if event.status=="cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Cannot register for a cancelled event")

    event_capacity = db.query(Registration).filter(Registration.event_id == event_id,Registration.status=="registered").count()

    if event_capacity >= event.capacity:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Event is full")

    new_registration = Registration(event_id=event_id,user_id=current_user.id)

    db.add(new_registration)

    try:
        db.commit()
    except IntegrityError as e:
        db.rollback()

        constraint_name = getattr(getattr(e.orig, "diag", None),"constraint_name",None)

        if constraint_name == "unique_user_event":
            raise HTTPException(
                status_code=status.HTTP_409_CONFLICT,
                detail="You have already registered for this event"
            )

       

    db.refresh(new_registration)

    return {"message": "Successfully registered for the event"}


@router.get("/my",response_model=List[RegistrationResponse], status_code=status.HTTP_200_OK)
def get_user_registrations(db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    registrations=db.query(Registration).filter(Registration.user_id==current_user.id).all()
    return registrations

@router.delete("/{event_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_registration(event_id:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    registration=db.query(Registration).filter(Registration.event_id==event_id,Registration.user_id==current_user.id).first()
    if not registration:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Registration not found")
    
    event=db.query(Event).filter(Event.id==event_id).first()

    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    if registration.status=="cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Registration is already cancelled")
    
    if event.status in ["cancelled","completed"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Cannot cancel for this event")

    if event.date<=datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Cannot cancel registration after the event has started")



    registration.status="cancelled"
    
    db.commit()


