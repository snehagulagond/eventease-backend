from fastapi import APIRouter,Depends,HTTPException,status,Query
from sqlalchemy.orm import Session
from ..database import get_db
from ..schemas import EventCreate,EventResponse
from ..models import Event,User,Category,Registration
from .auth import get_current_user,require_role
from typing import List
from datetime import timezone,datetime


router=APIRouter(
    prefix="/events",
    tags=["events"]

)
@router.post("/",response_model=EventResponse,status_code=status.HTTP_201_CREATED)
def create_event(event:EventCreate,db:Session=Depends(get_db),current_user:User=Depends(require_role("admin","organizer"))):
    existing_category=db.query(Category).filter(Category.id==event.category_id).first()
    if not existing_category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Category not found")
    #Create a new event instance
    new_event=Event(
        organizer_id=current_user.id,
        title=event.title,
        description=event.description,
        date=event.date,
        location=event.location,
        capacity=event.capacity,
        category_id=event.category_id

    )
    db.add(new_event)
    db.commit()
    db.refresh(new_event)
    return new_event

@router.get("/",response_model=List[EventResponse],status_code=status.HTTP_200_OK)
def get_all_events(search:str=None,location:str=None,category_id:int=None,status:str=None, skip:int=Query(0,ge=0),limit:int=Query(10,ge=1,le=100), db:Session=Depends(get_db)):
    query=db.query(Event)
    if search:
        query=query.filter(Event.title.ilike(f"%{search}%"))
    if location:
        query=query.filter(Event.location.ilike(f"%{location}%"))

    if category_id is not None:
        query=query.filter(Event.category_id==category_id)
    if status:
        query=query.filter(Event.status==status.lower())

    events=query.offset(skip).limit(limit).all()
    
   
    return events


@router.get("/my", response_model=List[EventResponse], status_code=status.HTTP_200_OK)
def get_organizers_event(search: str = None,location: str = None,category_id: int = None,
    status: str = None,
    skip: int = Query(0, ge=0),
    limit: int = Query(10, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(require_role("organizer"))):
    query = db.query(Event).filter(Event.organizer_id == current_user.id)

    if search:
        query = query.filter(Event.title.ilike(f"%{search}%"))

    if location:
        query = query.filter(Event.location.ilike(f"%{location}%"))

    if category_id is not None:
        query = query.filter(Event.category_id == category_id)

    if status:
        query = query.filter(Event.status == status.lower())

    events = query.offset(skip).limit(limit).all()

    return events


@router.get("/{event_id}",response_model=EventResponse,status_code=status.HTTP_200_OK)
def get_event(event_id:int,db:Session=Depends(get_db)):
    event=db.query(Event).filter(Event.id==event_id).with_for_update().first()
    if not event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    return event

@router.put("/{event_id}",response_model=EventResponse,status_code=status.HTTP_200_OK)
def update_event(event_id:int,event:EventCreate,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    if current_user.role!="admin" and existing_event.organizer_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not the organizer of this event")

    active_registrations=db.query(Registration).filter(Registration.event_id==event_id,Registration.status=="registered").count()
    if event.capacity<active_registrations:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Capacity cannot be less than active registrations")

    if existing_event.status in ["cancelled", "completed"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Cannot update a cancelled or completed event")
    if event.date < datetime.now(timezone.utc):
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Cannot update the event after the event has started")
    category = db.query(Category).filter(Category.id == event.category_id).first()

    if not category:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Category not found ")

    existing_event.title=event.title
    existing_event.description=event.description
    existing_event.date=event.date
    existing_event.location=event.location
    existing_event.capacity=event.capacity
    existing_event.category_id=event.category_id
    db.commit()
    db.refresh(existing_event)
    return existing_event
            
@router.delete("/{event_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_event(event_id:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    if current_user.role!="admin" and existing_event.organizer_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not allowed to delete this event")
    db.delete(existing_event)
    db.commit()

@router.patch("/{event_id}/cancel",status_code=status.HTTP_204_NO_CONTENT)
def cancle_event(event_id:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    if current_user.role!="admin" and existing_event.organizer_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not allowed to cancel this event")

    if existing_event.status=="cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Event already cancelled")
    existing_event.status="cancelled"
    db.commit()
        
@router.patch("/{event_id}/complete",status_code=status.HTTP_200_OK)
def completed_event(event_id:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    if current_user.role!="admin" and existing_event.organizer_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not allowed to make  this event completed")
    if existing_event.status=="cancelled":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="cannot complete a cancelled event")
    if existing_event.date>datetime.now():
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST,detail="Cannot complete an event before its scheduled date ")

    if existing_event.status=="completed":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Event already completed")
    existing_event.status="completed"
    db.commit()

@router.get("/{event_id}/registrations",status_code=status.HTTP_200_OK)
def event_registrations(event_id:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    if current_user.role!="admin" and existing_event.organizer_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not allowed to see the registrations")

    registrations = db.query(Registration).filter(Registration.event_id == event_id).all()

    return registrations

@router.get("/my/stats", status_code=status.HTTP_200_OK)
def get_event_statistics(db: Session = Depends(get_db),current_user: User = Depends(require_role("organizer"))):

    query = db.query(Event).filter(Event.organizer_id == current_user.id)

    total_events = query.count()
    upcoming_events = query.filter( Event.status == "upcoming").count()
    cancelled_events = query.filter(Event.status == "cancelled").count()
    completed_events = query.filter(Event.status == "completed").count()

    total_registrations = db.query(Registration).join(Event).filter(Event.organizer_id == current_user.id,Registration.status == "registered").count()

    return {
        "total_events": total_events,
        "upcoming_events": upcoming_events,
        "cancelled_events": cancelled_events,
        "completed_events": completed_events,
        "total_registrations": total_registrations
    }


@router.patch("/{event_id}/registrations/{registration_id}/check-in",status_code=status.HTTP_200_OK)
def check_in_attendee(event_id: int,registration_id: int,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    existing_event = db.query(Event).filter(Event.id == event_id).first()

    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    if current_user.role != "admin" and existing_event.organizer_id != current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You are not allowed to check in attendees" )

    if existing_event.status in ["cancelled", "completed"]:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Cannot check in attendees for this event" )

    registration = db.query(Registration).filter(Registration.id == registration_id, Registration.event_id == event_id).first()

    if not registration:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Registration not found" )

    if registration.status != "registered":
        raise HTTPException(status_code=status.HTTP_409_CONFLICT,detail="Registration is not active" )

    if registration.is_checked_in:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Attendee already checked in" )

    registration.is_checked_in = True
    registration.checked_in_at = datetime.now(timezone.utc)

    db.commit()

    return {"message": "Attendee checked in successfully"}


@router.get("/{event_id}/attendance-stats", status_code=status.HTTP_200_OK)
def attendance_stats(event_id: int,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):
    existing_event = db.query(Event).filter(Event.id == event_id).first()

    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    if current_user.role != "admin" and existing_event.organizer_id != current_user.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You are not allowed to view attendance statistics"
        )

    active_registrations = db.query(Registration).filter(Registration.event_id == event_id,Registration.status == "registered").count()

    checked_in_attendees = db.query(Registration).filter(
        Registration.event_id == event_id,
        Registration.status == "registered",
        Registration.is_checked_in == True
    ).count()

    not_checked_in = active_registrations - checked_in_attendees

    attendance_percentage = (
        (checked_in_attendees / active_registrations) * 100
        if active_registrations > 0 else 0.0
    )

    return {
        "event_id": event_id,
        "total_registrations": active_registrations,
        "checked_in": checked_in_attendees,
        "not_checked_in": not_checked_in,
        "attendance_percentage": round(attendance_percentage, 2)
    }
