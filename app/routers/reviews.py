from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models import User, Event, Registration, Review
from ..schemas import ReviewCreate, ReviewResponse
from .auth import get_current_user

router = APIRouter(prefix="/reviews", tags=["Reviews"])


@router.post("/{event_id}",response_model=ReviewResponse,status_code=status.HTTP_201_CREATED)
def create_review(event_id: int,review: ReviewCreate,db: Session = Depends(get_db),current_user: User = Depends(get_current_user)):

    existing_event = db.query(Event).filter( Event.id == event_id).first()

    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

   
    registration = db.query(Registration).filter(Registration.event_id == event_id, Registration.user_id == current_user.id,
        Registration.status == "registered",
        Registration.is_checked_in == True).first()

    if not registration:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="Only checked-in attendees can review this event")

    
    existing_review = db.query(Review).filter(Review.event_id == event_id,Review.user_id == current_user.id).first()

    if existing_review:
        raise HTTPException( status_code=status.HTTP_409_CONFLICT,detail="You have already reviewed this event")

    new_review = Review(
        user_id=current_user.id,
        event_id=event_id,
        rating=review.rating,
        comment=review.comment
    )

    db.add(new_review)

    try:
        db.commit()
        db.refresh(new_review)
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="You have already reviewed this event"
        )

    return new_review


@router.get("/{event_id}",response_model=list[ReviewResponse],status_code=status.HTTP_200_OK)
def get_event_reviews(event_id: int,db: Session = Depends(get_db)):
    existing_event = db.query(Event).filter(Event.id == event_id).first()

    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")

    reviews = db.query(Review).filter( Review.event_id == event_id).all()

    return reviews

