from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
from ..database import get_db
from ..models import User, Event, Registration, Review
from ..schemas import ReviewCreate, ReviewResponse
from .auth import get_current_user
from sqlalchemy import func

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

@router.get("/{event_id}/summary", status_code=status.HTTP_200_OK)
def get_review_summary(event_id:int,db:Session=Depends(get_db)):
    existing_event=db.query(Event).filter(Event.id==event_id).first()
    if not existing_event:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Event not found")
    
    total_reviews=db.query(func.count(Review.id)).filter(Review.event_id==event_id).scalar()
    avg_rating=db.query(func.avg(Review.rating)).filter(Review.event_id==event_id).scalar()
    five_star_reviews=db.query(Review).filter(Review.event_id==event_id,Review.rating==5).count()
    four_star_reviews=db.query(Review).filter(Review.event_id==event_id,Review.rating==4).count()
    three_star_reviews=db.query(Review).filter(Review.event_id==event_id,Review.rating==3).count()
    two_star_reviews=db.query(Review).filter(Review.event_id==event_id,Review.rating==2).count()
    one_star_reviews=db.query(Review).filter(Review.event_id==event_id,Review.rating==1).count()

    return{
        "event_id":event_id,
        "total_reviews":total_reviews,
        "average_rating":round(foalt(avg_rating),2) if avg_rating is not None else 0.0,
        "rating_breakdown":{
            "5":five_star_reviews,
            "4":four_star_reviews,
            "3":three_star_reviews,
            "2":two_star_reviews,
            "1":one_star_reviews
        }
    }

@router.put("/{review_id}",response_model=ReviewResponse,status_code=status.HTTP_200_OK)
def update_review(review_id:int,review=ReviewCreate,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_review=db.query(Review).filter(Review.id==review_id).first()
    if not existing_review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Review not found")

    if existing_review.user_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You can only update your own reviews")

    existing_review.rating=review.rating
    existing_review.comment=review.comment

    db.commit()
    db.refresh(existing_review)

    return existing_review
@router.delete("/{review_id}",status_code=status.HTTP_204_NO_CONTENT)
def delete_review(review:int,db:Session=Depends(get_db),current_user:User=Depends(get_current_user)):
    existing_review=db.query(Review).filter(Review.id==review_id).first()

    if not existing_review:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND,detail="Review not found")

    if existing_review.user_id!=current_user.id:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN,detail="You can only delete your own review")
    
    db.delete(existing_review)
    db.commit()
    return