"""Favourites and recently viewed recipes."""
from datetime import datetime, timezone

from sqlalchemy.exc import IntegrityError

from ..extensions import db
from .models import FavoriteRecipe, RecipeView

MAX_FAVORITES = 500
MAX_VIEWS = 50


def favorite_slugs(user) -> list:
    rows = (FavoriteRecipe.query.filter_by(user_id=user.id)
            .order_by(FavoriteRecipe.created_at.desc(), FavoriteRecipe.id.desc()).all())
    return [r.recipe_slug for r in rows]


def toggle_favorite(user, slug: str) -> bool:
    """Save or un-save a recipe. Returns True if it is now a favourite."""
    row = FavoriteRecipe.query.filter_by(user_id=user.id, recipe_slug=slug).first()
    if row:
        db.session.delete(row)
        db.session.commit()
        return False
    if FavoriteRecipe.query.filter_by(user_id=user.id).count() >= MAX_FAVORITES:
        return False
    db.session.add(FavoriteRecipe(user_id=user.id, recipe_slug=slug))
    try:
        db.session.commit()
    except IntegrityError:  # a double tap: it is already saved
        db.session.rollback()
    return True


def recent_slugs(user, limit: int = 30) -> list:
    rows = (RecipeView.query.filter_by(user_id=user.id)
            .order_by(RecipeView.viewed_at.desc(), RecipeView.id.desc()).limit(limit).all())
    return [r.recipe_slug for r in rows]


def record_view(user, slug: str) -> None:
    now = datetime.now(timezone.utc)
    row = RecipeView.query.filter_by(user_id=user.id, recipe_slug=slug).first()
    if row:
        row.viewed_at = now
    else:
        db.session.add(RecipeView(user_id=user.id, recipe_slug=slug, viewed_at=now))
    try:
        db.session.commit()
    except IntegrityError:
        db.session.rollback()
        return
    # keep only the most recent MAX_VIEWS
    old = (RecipeView.query.filter_by(user_id=user.id)
           .order_by(RecipeView.viewed_at.desc(), RecipeView.id.desc()).offset(MAX_VIEWS).all())
    for r in old:
        db.session.delete(r)
    if old:
        db.session.commit()


def clear_views(user) -> None:
    RecipeView.query.filter_by(user_id=user.id).delete()
    db.session.commit()
