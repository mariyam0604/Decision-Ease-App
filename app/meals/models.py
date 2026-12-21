from datetime import datetime, timezone

from ..extensions import db


class Ingredient(db.Model):
    """One kind of food. Allergen and halal flags live HERE, never on recipes,
    so a recipe's safety is always worked out from what is really in it."""

    __tablename__ = "ingredients"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(60), unique=True, nullable=False, index=True)
    name = db.Column(db.String(80), nullable=False)
    # plant, dairy, egg, meat, fish, shellfish, other
    kind = db.Column(db.String(20), nullable=False, default="plant")
    # halal, haram, check (check = depends on the brand or source)
    halal_status = db.Column(db.String(10), nullable=False, default="halal")
    note = db.Column(db.Text, nullable=False, default="")
    allergens = db.Column(db.JSON, nullable=False, default=list)
    is_staple = db.Column(db.Boolean, nullable=False, default=False)

    def __repr__(self):
        return f"<Ingredient {self.slug}>"


class Recipe(db.Model):
    __tablename__ = "recipes"

    id = db.Column(db.Integer, primary_key=True)
    slug = db.Column(db.String(80), unique=True, nullable=False, index=True)
    title = db.Column(db.String(120), nullable=False)
    cuisine = db.Column(db.String(30), nullable=False, index=True)
    meal_types = db.Column(db.JSON, nullable=False, default=list)
    description = db.Column(db.Text, nullable=False, default="")
    servings = db.Column(db.Integer, nullable=False, default=2)
    prep_minutes = db.Column(db.Integer, nullable=False, default=0)
    cook_minutes = db.Column(db.Integer, nullable=False, default=0)
    wait_minutes = db.Column(db.Integer, nullable=False, default=0)  # marinating, soaking...
    effort = db.Column(db.Integer, nullable=False, default=1)  # 1 easy .. 3 involved
    spice = db.Column(db.Integer, nullable=False, default=0)  # 0 mild .. 3 hot
    budget = db.Column(db.Integer, nullable=False, default=1)  # 1 cheap .. 3 pricey
    moods = db.Column(db.JSON, nullable=False, default=list)
    steps = db.Column(db.JSON, nullable=False, default=list)
    tips = db.Column(db.Text, nullable=False, default="")
    tested_status = db.Column(db.String(20), nullable=False, default="untested")
    is_active = db.Column(db.Boolean, nullable=False, default=True)
    data_hash = db.Column(db.String(64), nullable=False, default="")

    ingredients = db.relationship(
        "RecipeIngredient",
        back_populates="recipe",
        cascade="all, delete-orphan",
        order_by="RecipeIngredient.position",
    )

    @property
    def total_minutes(self) -> int:
        return (self.prep_minutes or 0) + (self.cook_minutes or 0) + (self.wait_minutes or 0)

    def __repr__(self):
        return f"<Recipe {self.slug}>"


class RecipeIngredient(db.Model):
    __tablename__ = "recipe_ingredients"

    id = db.Column(db.Integer, primary_key=True)
    recipe_id = db.Column(db.Integer, db.ForeignKey("recipes.id", ondelete="CASCADE"), nullable=False, index=True)
    ingredient_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=True)
    unit = db.Column(db.String(20), nullable=False, default="to taste")
    prep = db.Column(db.String(120), nullable=False, default="")
    # core: defines the dish. flexible: can be replaced freely. optional: can be left out.
    role = db.Column(db.String(10), nullable=False, default="core")
    note = db.Column(db.Text, nullable=False, default="")
    position = db.Column(db.Integer, nullable=False, default=0)

    recipe = db.relationship("Recipe", back_populates="ingredients")
    ingredient = db.relationship("Ingredient")
    substitutions = db.relationship(
        "Substitution",
        back_populates="recipe_ingredient",
        cascade="all, delete-orphan",
        order_by="Substitution.position",
    )


class Substitution(db.Model):
    """A swap that works IN THIS RECIPE (written per recipe, never generic)."""

    __tablename__ = "substitutions"

    id = db.Column(db.Integer, primary_key=True)
    recipe_ingredient_id = db.Column(
        db.Integer, db.ForeignKey("recipe_ingredients.id", ondelete="CASCADE"), nullable=False, index=True
    )
    substitute_id = db.Column(db.Integer, db.ForeignKey("ingredients.id"), nullable=False)
    quantity = db.Column(db.Float, nullable=True)  # None = same amount
    unit = db.Column(db.String(20), nullable=True)  # None = same unit
    note = db.Column(db.Text, nullable=False, default="")  # how the dish changes
    minor = db.Column(db.Boolean, nullable=False, default=False)  # barely changes the dish
    position = db.Column(db.Integer, nullable=False, default=0)

    recipe_ingredient = db.relationship("RecipeIngredient", back_populates="substitutions")
    substitute = db.relationship("Ingredient")


class DietProfile(db.Model):
    """One person's dietary needs. Everything sensitive is stored encrypted in `data_enc`."""

    __tablename__ = "diet_profiles"

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), unique=True,
                        nullable=False, index=True)
    data_enc = db.Column(db.Text, nullable=False)
    updated_at = db.Column(db.DateTime(timezone=True), nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref=db.backref("diet_profile", uselist=False,
                                                       cascade="all, delete-orphan"))


class FavoriteRecipe(db.Model):
    """A recipe a person has saved. Stored by slug, so it survives recipe updates."""

    __tablename__ = "favorite_recipes"
    __table_args__ = (db.UniqueConstraint("user_id", "recipe_slug", name="uq_favorite_user_recipe"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recipe_slug = db.Column(db.String(80), nullable=False)
    created_at = db.Column(db.DateTime(timezone=True), nullable=False,
                           default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref=db.backref("favorite_recipes", cascade="all, delete-orphan",
                                                      lazy="dynamic"))


class RecipeView(db.Model):
    """The last time a person opened a recipe. Used for 'recently viewed' and to avoid repeats."""

    __tablename__ = "recipe_views"
    __table_args__ = (db.UniqueConstraint("user_id", "recipe_slug", name="uq_view_user_recipe"),)

    id = db.Column(db.Integer, primary_key=True)
    user_id = db.Column(db.Integer, db.ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    recipe_slug = db.Column(db.String(80), nullable=False)
    viewed_at = db.Column(db.DateTime(timezone=True), nullable=False,
                          default=lambda: datetime.now(timezone.utc))

    user = db.relationship("User", backref=db.backref("recipe_views", cascade="all, delete-orphan",
                                                      lazy="dynamic"))
