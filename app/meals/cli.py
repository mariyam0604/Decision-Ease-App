"""Command-line tools:  flask meals seed | validate | suggest | show"""
import click
from flask.cli import AppGroup

from ..extensions import db
from .engine import (ALLERGENS, MEAL_TYPES, MOODS, Filters, Profile, evaluate_recipe, format_amount,
                     render_steps, suggest)
from .coverage import analyse, render
from .library import library
from .models import Recipe
from .seed import load_recipes, parse_ingredients, seed_database, validate

meals_cli = AppGroup("meals", help="Meals data and testing tools.")


def _profile(halal, vegetarian, allergy, avoid, strict):
    return Profile(halal=halal, vegetarian=vegetarian, allergies=frozenset(allergy),
                   dislikes=frozenset(avoid), strict_allergies=strict)


def _print_evaluation(ev, servings_factor=1.0):
    r = ev.recipe
    click.secho(f"\n{r.title}  [{r.cuisine}]  {r.total_minutes} min", bold=True)
    if ev.status == "fine":
        click.secho("  Fine as written", fg="green")
    for c in ev.changes:
        if c.action == "swap":
            click.secho(f"  CHANGE: {c.reasons[0]}. Use {c.replacement.name} instead."
                        + (" (bigger change)" if c.big else ""), fg="yellow")
            if c.note:
                click.echo(f"          {c.note}")
        else:
            click.secho(f"  CHANGE: {c.reasons[0]}. Leave it out.", fg="yellow")
    for n in ev.notices:
        click.secho(f"  CHECK THE LABEL: {n.ingredient}. {n.text}", fg="cyan")


@meals_cli.command("seed")
def seed_cmd():
    """Create or update ingredients and recipes in the database."""
    result = seed_database()
    click.echo(f"{result['recipes']} recipes and {result['ingredients']} ingredients "
               f"checked. {result['added']} recipes added, {result['updated']} updated.")


@meals_cli.command("validate")
def validate_cmd():
    """Check the recipe data for mistakes without touching the database."""
    problems = validate(parse_ingredients(), load_recipes())
    if problems:
        for p in problems:
            click.secho(f"- {p}", fg="red")
        raise SystemExit(1)
    click.secho("Recipe data is clean.", fg="green")


@meals_cli.command("suggest")
@click.option("--halal", is_flag=True)
@click.option("--vegetarian", is_flag=True)
@click.option("--allergy", multiple=True, type=click.Choice(ALLERGENS))
@click.option("--avoid", multiple=True, help="Ingredient slug to avoid.")
@click.option("--strict", is_flag=True, help="Hide recipes that need an allergy change.")
@click.option("--meal", type=click.Choice(MEAL_TYPES))
@click.option("--minutes", type=int)
@click.option("--cuisine")
@click.option("--mood", type=click.Choice(MOODS))
@click.option("--have", multiple=True, help="Ingredient slug you have (pantry mode).")
def suggest_cmd(halal, vegetarian, allergy, avoid, strict, meal, minutes, cuisine, mood, have):
    """Try the suggestion engine from the terminal."""
    profile = _profile(halal, vegetarian, allergy, avoid, strict)
    filters = Filters(meal, minutes, cuisine, mood)
    picks = suggest(Recipe.query.all(), profile, filters, pantry=set(have) if have else None)
    if not picks:
        click.echo("Nothing matched. Try loosening a filter.")
        return
    for i, s in enumerate(picks):
        click.secho("\nMAIN PICK" if i == 0 else "\nALTERNATIVE", fg="magenta")
        _print_evaluation(s.evaluation)
        if s.missing:
            click.echo(f"  You would need: {', '.join(s.missing)}")


@meals_cli.command("show")
@click.argument("slug")
@click.option("--halal", is_flag=True)
@click.option("--vegetarian", is_flag=True)
@click.option("--allergy", multiple=True, type=click.Choice(ALLERGENS))
@click.option("--strict", is_flag=True)
def show_cmd(slug, halal, vegetarian, allergy, strict):
    """Print one recipe as a person with this profile would see it."""
    recipe = Recipe.query.filter_by(slug=slug).first()
    if recipe is None:
        raise click.ClickException(f"No recipe called '{slug}'.")
    ev = evaluate_recipe(recipe, _profile(halal, vegetarian, allergy, (), strict))
    if not ev.usable:
        click.secho(f"{recipe.title} is hidden for this profile: {ev.blocked_reason}.", fg="red")
        return
    _print_evaluation(ev)
    click.echo(f"\nServes {recipe.servings}. Prep {recipe.prep_minutes} min, cook {recipe.cook_minutes} min"
               + (f", wait {recipe.wait_minutes} min." if recipe.wait_minutes else "."))
    click.echo("\nIngredients:")
    for ln in ev.lines:
        extra = f", {ln.prep}" if ln.prep else ""
        opt = " (optional)" if ln.role == "optional" else ""
        click.echo(f"  - {format_amount(ln.quantity, ln.unit)} {ln.name}{extra}{opt}")
    click.echo("\nMethod:")
    for n, step in enumerate(render_steps(recipe, ev), 1):
        click.echo(f"  {n}. {step['text']}")


@meals_cli.command("coverage")
def coverage_cmd():
    """Show where the recipe library is thin, compared with a plan for 1,000 recipes."""
    click.echo(render(analyse(library().recipes())))
