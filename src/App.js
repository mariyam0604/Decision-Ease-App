import React, { useState } from 'react';
import { X, Plus, Trash2, Edit2 } from 'lucide-react';

// ============================================================================
// EXPANDED RECIPE DATABASE WITH INTERNATIONAL CUISINES
// ============================================================================

const RECIPES_DB = [
  // Pakistani
  { id: 1, name: "Chicken Biryani", mealType: "lunch", prepTime: 45, cookTime: 60, difficulty: 4, cuisineType: "pakistani", ingredients: ["basmati rice", "chicken", "yogurt", "biryani masala", "saffron"], dietaryTags: [], nutritionScore: 7 },
  { id: 2, name: "Nihari", mealType: "dinner", prepTime: 30, cookTime: 180, difficulty: 4, cuisineType: "pakistani", ingredients: ["beef", "wheat flour", "garam masala", "ginger", "garlic"], dietaryTags: [], nutritionScore: 6 },
  { id: 3, name: "Aloo Paratha", mealType: "breakfast", prepTime: 20, cookTime: 15, difficulty: 2, cuisineType: "pakistani", ingredients: ["wheat flour", "potatoes", "onions", "spices"], dietaryTags: ["vegetarian"], nutritionScore: 6 },
  
  // Indian
  { id: 4, name: "Paneer Tikka Masala", mealType: "dinner", prepTime: 20, cookTime: 25, difficulty: 3, cuisineType: "indian", ingredients: ["paneer", "tomatoes", "cream", "spices"], dietaryTags: ["vegetarian"], nutritionScore: 7 },
  { id: 5, name: "Masala Dosa", mealType: "breakfast", prepTime: 30, cookTime: 15, difficulty: 3, cuisineType: "indian", ingredients: ["rice", "lentils", "potatoes", "spices"], dietaryTags: ["vegetarian", "vegan"], nutritionScore: 8 },
  { id: 6, name: "Chole Bhature", mealType: "lunch", prepTime: 25, cookTime: 30, difficulty: 3, cuisineType: "indian", ingredients: ["chickpeas", "flour", "tomatoes", "spices"], dietaryTags: ["vegetarian"], nutritionScore: 6 },
  
  // Korean
  { id: 7, name: "Bibimbap", mealType: "lunch", prepTime: 30, cookTime: 15, difficulty: 2, cuisineType: "korean", ingredients: ["rice", "vegetables", "egg", "gochujang", "sesame oil"], dietaryTags: ["vegetarian"], nutritionScore: 9 },
  { id: 8, name: "Korean Fried Chicken", mealType: "dinner", prepTime: 30, cookTime: 25, difficulty: 3, cuisineType: "korean", ingredients: ["chicken", "soy sauce", "gochugaru", "garlic", "ginger"], dietaryTags: [], nutritionScore: 5 },
  { id: 9, name: "Kimchi Jjigae", mealType: "dinner", prepTime: 15, cookTime: 30, difficulty: 2, cuisineType: "korean", ingredients: ["kimchi", "tofu", "pork", "gochugaru"], dietaryTags: [], nutritionScore: 8 },
  
  // Thai
  { id: 10, name: "Pad Thai", mealType: "lunch", prepTime: 20, cookTime: 15, difficulty: 2, cuisineType: "thai", ingredients: ["rice noodles", "shrimp", "peanuts", "tamarind", "eggs"], dietaryTags: [], nutritionScore: 7 },
  { id: 11, name: "Green Curry", mealType: "dinner", prepTime: 20, cookTime: 25, difficulty: 3, cuisineType: "thai", ingredients: ["coconut milk", "green curry paste", "chicken", "vegetables"], dietaryTags: [], nutritionScore: 8 },
  { id: 12, name: "Tom Yum Soup", mealType: "lunch", prepTime: 15, cookTime: 20, difficulty: 2, cuisineType: "thai", ingredients: ["shrimp", "lemongrass", "galangal", "lime", "chili"], dietaryTags: [], nutritionScore: 9 },
  
  // Japanese
  { id: 13, name: "Ramen", mealType: "dinner", prepTime: 30, cookTime: 60, difficulty: 4, cuisineType: "japanese", ingredients: ["noodles", "pork", "eggs", "broth", "nori"], dietaryTags: [], nutritionScore: 7 },
  { id: 14, name: "Onigiri", mealType: "snack", prepTime: 15, cookTime: 0, difficulty: 1, cuisineType: "japanese", ingredients: ["rice", "nori", "salmon", "sesame"], dietaryTags: [], nutritionScore: 8 },
  { id: 15, name: "Teriyaki Chicken", mealType: "dinner", prepTime: 15, cookTime: 20, difficulty: 2, cuisineType: "japanese", ingredients: ["chicken", "soy sauce", "mirin", "sugar", "ginger"], dietaryTags: [], nutritionScore: 7 },
  
  // Chinese
  { id: 16, name: "Kung Pao Chicken", mealType: "dinner", prepTime: 20, cookTime: 15, difficulty: 2, cuisineType: "chinese", ingredients: ["chicken", "peanuts", "chili", "soy sauce", "vegetables"], dietaryTags: [], nutritionScore: 7 },
  { id: 17, name: "Mapo Tofu", mealType: "dinner", prepTime: 15, cookTime: 20, difficulty: 2, cuisineType: "chinese", ingredients: ["tofu", "ground pork", "doubanjiang", "garlic", "scallions"], dietaryTags: [], nutritionScore: 8 },
  { id: 18, name: "Dumplings", mealType: "lunch", prepTime: 45, cookTime: 15, difficulty: 3, cuisineType: "chinese", ingredients: ["flour", "pork", "cabbage", "ginger", "soy sauce"], dietaryTags: [], nutritionScore: 7 },
  
  // Italian
  { id: 19, name: "Margherita Pizza", mealType: "dinner", prepTime: 30, cookTime: 15, difficulty: 3, cuisineType: "italian", ingredients: ["flour", "tomatoes", "mozzarella", "basil", "olive oil"], dietaryTags: ["vegetarian"], nutritionScore: 6 },
  { id: 20, name: "Carbonara", mealType: "dinner", prepTime: 10, cookTime: 15, difficulty: 2, cuisineType: "italian", ingredients: ["pasta", "eggs", "pancetta", "parmesan", "black pepper"], dietaryTags: [], nutritionScore: 6 },
  { id: 21, name: "Caprese Salad", mealType: "lunch", prepTime: 10, cookTime: 0, difficulty: 1, cuisineType: "italian", ingredients: ["tomatoes", "mozzarella", "basil", "olive oil", "balsamic"], dietaryTags: ["vegetarian"], nutritionScore: 9 },
  
  // French
  { id: 22, name: "Ratatouille", mealType: "dinner", prepTime: 20, cookTime: 45, difficulty: 3, cuisineType: "french", ingredients: ["eggplant", "zucchini", "tomatoes", "bell peppers", "herbs"], dietaryTags: ["vegetarian", "vegan"], nutritionScore: 9 },
  { id: 23, name: "Croissant", mealType: "breakfast", prepTime: 60, cookTime: 20, difficulty: 5, cuisineType: "french", ingredients: ["flour", "butter", "yeast", "sugar", "salt"], dietaryTags: ["vegetarian"], nutritionScore: 5 },
  { id: 24, name: "Quiche Lorraine", mealType: "lunch", prepTime: 20, cookTime: 40, difficulty: 3, cuisineType: "french", ingredients: ["eggs", "cream", "bacon", "cheese", "pastry"], dietaryTags: [], nutritionScore: 6 },
  
  // Filipino
  { id: 25, name: "Adobo", mealType: "dinner", prepTime: 15, cookTime: 45, difficulty: 2, cuisineType: "filipino", ingredients: ["chicken", "soy sauce", "vinegar", "garlic", "bay leaves"], dietaryTags: [], nutritionScore: 7 },
  { id: 26, name: "Pancit", mealType: "lunch", prepTime: 20, cookTime: 15, difficulty: 2, cuisineType: "filipino", ingredients: ["noodles", "vegetables", "chicken", "soy sauce"], dietaryTags: [], nutritionScore: 7 },
  { id: 27, name: "Sinigang", mealType: "dinner", prepTime: 15, cookTime: 30, difficulty: 2, cuisineType: "filipino", ingredients: ["pork", "tamarind", "vegetables", "fish sauce"], dietaryTags: [], nutritionScore: 8 },
  
  // Mexican
  { id: 28, name: "Tacos al Pastor", mealType: "dinner", prepTime: 30, cookTime: 20, difficulty: 3, cuisineType: "mexican", ingredients: ["pork", "pineapple", "tortillas", "onions", "cilantro"], dietaryTags: [], nutritionScore: 7 },
  { id: 29, name: "Guacamole", mealType: "snack", prepTime: 10, cookTime: 0, difficulty: 1, cuisineType: "mexican", ingredients: ["avocado", "lime", "tomatoes", "onions", "cilantro"], dietaryTags: ["vegetarian", "vegan"], nutritionScore: 9 },
  
  // American
  { id: 30, name: "Pancakes", mealType: "breakfast", prepTime: 10, cookTime: 15, difficulty: 1, cuisineType: "american", ingredients: ["flour", "eggs", "milk", "butter", "maple syrup"], dietaryTags: ["vegetarian"], nutritionScore: 5 },
  
  // Mediterranean
  { id: 31, name: "Falafel Wrap", mealType: "lunch", prepTime: 30, cookTime: 15, difficulty: 2, cuisineType: "mediterranean", ingredients: ["chickpeas", "herbs", "tahini", "pita", "vegetables"], dietaryTags: ["vegetarian", "vegan"], nutritionScore: 9 },
  { id: 32, name: "Greek Salad", mealType: "lunch", prepTime: 15, cookTime: 0, difficulty: 1, cuisineType: "mediterranean", ingredients: ["cucumbers", "tomatoes", "feta", "olives", "olive oil"], dietaryTags: ["vegetarian"], nutritionScore: 9 },
];

// ============================================================================
// EXPANDED WARDROBE DATABASE WITH STUDENT OPTIONS
// ============================================================================

const CLOTHING_DATABASE = {
  tops: [
    // Professional
    { id: 1, name: "White Button-Down Shirt", color: "white", formality: 4, weather: ["cool", "moderate"], style: ["professional", "casual"], season: "all", category: "professional" },
    { id: 2, name: "Navy Blazer", color: "navy", formality: 5, weather: ["cool", "cold"], style: ["professional", "formal"], season: "fall-winter", category: "professional" },
    { id: 3, name: "Black Turtleneck", color: "black", formality: 3, weather: ["cool", "cold"], style: ["professional", "casual"], season: "fall-winter", category: "professional" },
    // Casual
    { id: 4, name: "Gray T-Shirt", color: "gray", formality: 1, weather: ["moderate", "warm"], style: ["casual", "athletic"], season: "all", category: "casual" },
    { id: 5, name: "Striped Polo", color: "blue", formality: 2, weather: ["moderate", "warm"], style: ["casual"], season: "spring-summer", category: "casual" },
    { id: 6, name: "Cream Sweater", color: "cream", formality: 3, weather: ["cool", "cold"], style: ["casual", "professional"], season: "fall-winter", category: "casual" },
    { id: 7, name: "Denim Jacket", color: "blue", formality: 2, weather: ["cool"], style: ["casual"], season: "spring-fall", category: "casual" },
    // Student specific
    { id: 8, name: "University Hoodie", color: "maroon", formality: 1, weather: ["cool", "cold"], style: ["student", "casual"], season: "fall-winter", category: "student" },
    { id: 9, name: "College T-Shirt", color: "white", formality: 1, weather: ["moderate", "warm"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 10, name: "Flannel Shirt", color: "red", formality: 2, weather: ["cool"], style: ["student", "casual"], season: "fall-winter", category: "student" },
    { id: 11, name: "Graphic Tee", color: "black", formality: 1, weather: ["moderate", "warm"], style: ["student", "casual"], season: "all", category: "student" },
    // Feminine
    { id: 12, name: "Floral Blouse", color: "pink", formality: 3, weather: ["moderate", "warm"], style: ["casual", "feminine"], season: "spring-summer", category: "casual" },
  ],
  bottoms: [
    // Professional
    { id: 13, name: "Black Dress Pants", color: "black", formality: 5, weather: ["cool", "moderate"], style: ["professional", "formal"], season: "all", category: "professional" },
    { id: 14, name: "Khaki Chinos", color: "khaki", formality: 3, weather: ["moderate", "warm"], style: ["casual", "professional"], season: "all", category: "professional" },
    { id: 15, name: "Pencil Skirt", color: "navy", formality: 4, weather: ["moderate", "warm"], style: ["professional"], season: "all", category: "professional" },
    // Casual
    { id: 16, name: "Blue Jeans", color: "blue", formality: 2, weather: ["cool", "moderate"], style: ["casual"], season: "all", category: "casual" },
    { id: 17, name: "Black Jeans", color: "black", formality: 2, weather: ["cool", "moderate"], style: ["casual"], season: "all", category: "casual" },
    { id: 18, name: "Gray Joggers", color: "gray", formality: 1, weather: ["cool", "moderate"], style: ["athletic", "casual"], season: "all", category: "casual" },
    { id: 19, name: "Summer Shorts", color: "beige", formality: 1, weather: ["warm", "hot"], style: ["casual"], season: "summer", category: "casual" },
    // Student specific
    { id: 20, name: "Distressed Jeans", color: "blue", formality: 1, weather: ["cool", "moderate"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 21, name: "Cargo Pants", color: "green", formality: 1, weather: ["moderate"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 22, name: "Track Pants", color: "black", formality: 1, weather: ["cool", "moderate"], style: ["student", "athletic"], season: "all", category: "student" },
  ],
  shoes: [
    { id: 23, name: "Black Oxford Shoes", color: "black", formality: 5, weather: ["all"], style: ["professional", "formal"], season: "all", category: "professional" },
    { id: 24, name: "White Sneakers", color: "white", formality: 1, weather: ["all"], style: ["casual", "athletic", "student"], season: "all", category: "casual" },
    { id: 25, name: "Brown Loafers", color: "brown", formality: 3, weather: ["all"], style: ["casual", "professional"], season: "all", category: "professional" },
    { id: 26, name: "Running Shoes", color: "gray", formality: 1, weather: ["all"], style: ["athletic", "student"], season: "all", category: "casual" },
    { id: 27, name: "Ankle Boots", color: "black", formality: 3, weather: ["cool", "cold"], style: ["casual", "professional"], season: "fall-winter", category: "casual" },
    { id: 28, name: "Canvas Sneakers", color: "blue", formality: 1, weather: ["all"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 29, name: "Slides", color: "black", formality: 1, weather: ["warm", "hot"], style: ["student", "casual"], season: "summer", category: "student" },
  ],
  accessories: [
    { id: 30, name: "Leather Belt", color: "black", formality: 4, weather: ["all"], style: ["professional"], season: "all", category: "professional" },
    { id: 31, name: "Silk Tie", color: "red", formality: 5, weather: ["all"], style: ["professional", "formal"], season: "all", category: "professional" },
    { id: 32, name: "Wool Scarf", color: "gray", formality: 2, weather: ["cool", "cold"], style: ["casual"], season: "fall-winter", category: "casual" },
    { id: 33, name: "Sunglasses", color: "black", formality: 1, weather: ["warm", "hot"], style: ["casual", "student"], season: "spring-summer", category: "casual" },
    { id: 34, name: "Watch", color: "silver", formality: 3, weather: ["all"], style: ["professional", "casual"], season: "all", category: "casual" },
    { id: 35, name: "Backpack", color: "black", formality: 1, weather: ["all"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 36, name: "Baseball Cap", color: "blue", formality: 1, weather: ["all"], style: ["student", "casual"], season: "all", category: "student" },
    { id: 37, name: "Beanie", color: "gray", formality: 1, weather: ["cool", "cold"], style: ["student", "casual"], season: "fall-winter", category: "student" },
  ]
};

// Expanded event types
const EVENT_TYPES = {
  // Work
  work_meeting: { formality: 4, description: "Work Meeting" },
  presentation: { formality: 5, description: "Presentation" },
  office_casual: { formality: 3, description: "Office Day" },
  
  // Student
  class: { formality: 2, description: "Class/Lecture" },
  study_group: { formality: 1, description: "Study Group" },
  campus_event: { formality: 2, description: "Campus Event" },
  exam: { formality: 2, description: "Exam" },
  
  // Social
  date: { formality: 3, description: "Date Night" },
  party: { formality: 2, description: "Party" },
  casual_hangout: { formality: 1, description: "Casual Hangout" },
  dinner: { formality: 3, description: "Dinner Out" },
  wedding: { formality: 5, description: "Wedding" },
  
  // Activities
  gym: { formality: 1, description: "Gym/Workout" },
  shopping: { formality: 1, description: "Shopping" },
  coffee_shop: { formality: 1, description: "Coffee Shop" },
  library: { formality: 2, description: "Library" },
  outdoor_activity: { formality: 1, description: "Outdoor Activity" },
  
  none: { formality: 2, description: "No Special Event" },
};

// ============================================================================
// DECISION ENGINES (Meal, Wardrobe, Task)
// ============================================================================

class MealDecisionEngine {
  constructor(recipes, preferences, history) {
    this.recipes = recipes;
    this.preferences = preferences;
    this.history = history;
  }

  generateDecision(context) {
    let candidates = this.recipes.filter(r => r.mealType === context.mealType.toLowerCase());
    
    // Filter by cuisine preference
    if (this.preferences.preferredCuisines?.length > 0) {
      const preferred = candidates.filter(r => this.preferences.preferredCuisines.includes(r.cuisineType));
      if (preferred.length > 0) candidates = preferred;
    }
    
    // Apply hard constraints
    candidates = this.applyConstraints(candidates, context);
    
    if (candidates.length === 0) return this.fallback(context.mealType);
    
    const scored = candidates.map(recipe => ({
      recipe,
      score: this.scoreRecipe(recipe, context)
    }));
    
    scored.sort((a, b) => b.score - a.score);
    const selected = scored[0];
    
    return {
      suggestion: selected.recipe,
      confidence: selected.score,
      explanation: this.explainChoice(selected.recipe, context),
      alternatives: scored.slice(1, 4).map(s => s.recipe)
    };
  }

  applyConstraints(candidates, context) {
    return candidates.filter(recipe => {
      if (context.timeAvailable && (recipe.prepTime + recipe.cookTime) > context.timeAvailable) return false;
      if (this.preferences.dietaryRestrictions?.some(r => !recipe.dietaryTags.includes(r))) return false;
      if (this.preferences.allergies?.some(a => recipe.ingredients.some(i => i.toLowerCase().includes(a.toLowerCase())))) return false;
      return true;
    });
  }

  scoreRecipe(recipe, context) {
    let score = 0.5;
    
    // Cuisine match
    if (this.preferences.preferredCuisines?.includes(recipe.cuisineType)) score += 0.2;
    
    // Energy match
    if (context.energyLevel === "low" && recipe.difficulty <= 2) score += 0.2;
    if (context.energyLevel === "high" && recipe.difficulty >= 3) score += 0.15;
    
    // Mode match
    if (context.mode === "healthy" && recipe.nutritionScore >= 8) score += 0.2;
    
    // Novelty
    const recent = this.history.slice(0, 10).filter(h => h.suggestion.id === recipe.id);
    if (recent.length === 0) score += 0.15;
    
    return Math.min(1.0, score + Math.random() * 0.1);
  }

  explainChoice(recipe, context) {
    const parts = [];
    if (this.preferences.preferredCuisines?.includes(recipe.cuisineType)) {
      parts.push(`matches your love for ${recipe.cuisineType} cuisine`);
    }
    if (context.energyLevel === "low" && recipe.difficulty <= 2) {
      parts.push("is easy to prepare");
    }
    if (context.mode === "healthy" && recipe.nutritionScore >= 8) {
      parts.push("is nutritious");
    }
    return parts.length > 0 ? `This ${parts.join(" and ")}.` : "This matches your preferences.";
  }

  fallback(mealType) {
    const simple = this.recipes.find(r => r.mealType === mealType && r.difficulty === 1);
    return {
      suggestion: simple || this.recipes[0],
      confidence: 0.5,
      explanation: "A simple option to get started.",
      alternatives: []
    };
  }
}

class WardrobeEngine {
  constructor(wardrobe, preferences, history) {
    this.wardrobe = wardrobe;
    this.preferences = preferences;
    this.history = history;
  }

  generateOutfit(context) {
    const formality = EVENT_TYPES[context.eventType]?.formality || 2;
    const filtered = this.filterByWeather(context.weather);
    const combinations = this.generateCombinations(filtered, formality, context);
    
    if (combinations.length === 0) return this.fallback();
    
    const scored = combinations.map(outfit => ({
      outfit,
      score: this.scoreOutfit(outfit, formality, context)
    }));
    
    scored.sort((a, b) => b.score - a.score);
    const selected = scored[0];
    
    return {
      outfit: selected.outfit,
      confidence: selected.score,
      explanation: this.explainOutfit(selected.outfit, context),
      alternatives: scored.slice(1, 4).map(s => s.outfit)
    };
  }

  filterByWeather(weather) {
    const filtered = {};
    Object.keys(this.wardrobe).forEach(cat => {
      filtered[cat] = this.wardrobe[cat].filter(item => 
        !item.weather || item.weather.includes(weather) || item.weather.includes("all")
      );
    });
    return filtered;
  }

  generateCombinations(items, formality, context) {
    const combos = [];
    items.tops.forEach(top => {
      items.bottoms.forEach(bottom => {
        items.shoes.forEach(shoes => {
          const avg = (top.formality + bottom.formality + shoes.formality) / 3;
          if (Math.abs(avg - formality) <= 1.5 && this.checkColors(top, bottom, shoes)) {
            combos.push({
              top, bottom, shoes,
              accessories: this.selectAccessories(items.accessories, {top, bottom, shoes}, formality)
            });
          }
        });
      });
    });
    return combos.slice(0, 20);
  }

  checkColors(top, bottom, shoes) {
    const avoidedColors = this.preferences.avoidedColors || [];
    if (avoidedColors.includes(top.color.toLowerCase())) return false;
    if (avoidedColors.includes(bottom.color.toLowerCase())) return false;
    
    // Basic color clash rules
    if (top.color === "navy" && bottom.color === "black") return false;
    if (top.color === "brown" && bottom.color === "black") return false;
    
    return true;
  }

  selectAccessories(accessories, outfit, formality) {
    const selected = [];
    if (formality >= 4) {
      const belt = accessories.find(a => a.name.includes("Belt"));
      if (belt) selected.push(belt);
    }
    if (formality >= 5) {
      const tie = accessories.find(a => a.name.includes("Tie"));
      if (tie) selected.push(tie);
    }
    if (formality >= 2) {
      const watch = accessories.find(a => a.name.includes("Watch"));
      if (watch) selected.push(watch);
    }
    // Student accessories
    if (outfit.top.category === "student" || outfit.bottom.category === "student") {
      const backpack = accessories.find(a => a.name.includes("Backpack"));
      if (backpack) selected.push(backpack);
    }
    return selected;
  }

  scoreOutfit(outfit, formality, context) {
    let score = 0.5;
    
    const avg = (outfit.top.formality + outfit.bottom.formality + outfit.shoes.formality) / 3;
    score += 0.4 * (1 - Math.abs(avg - formality) / 5);
    
    // Style match
    const styles = this.preferences.stylePreferences || [];
    const outfitStyles = [...(outfit.top.style || []), ...(outfit.bottom.style || [])];
    const matches = outfitStyles.filter(s => styles.includes(s)).length;
    score += 0.3 * Math.min(1, matches / 2);
    
    // Novelty
    const recent = this.history.slice(0, 7);
    let worn = 0;
    recent.forEach(h => {
      if (h.outfit.top.id === outfit.top.id) worn++;
      if (h.outfit.bottom.id === outfit.bottom.id) worn++;
    });
    score += 0.2 * (worn === 0 ? 1 : worn === 1 ? 0.7 : 0.3);
    
    return Math.min(1.0, score + Math.random() * 0.1);
  }

  explainOutfit(outfit, context) {
    const event = EVENT_TYPES[context.eventType];
    const parts = [];
    if (event) parts.push(`perfect for ${event.description.toLowerCase()}`);
    parts.push(`works well in ${context.weather} weather`);
    return `This outfit ${parts.join(" and ")}.`;
  }

  fallback() {
    return {
      outfit: {
        top: this.wardrobe.tops[0],
        bottom: this.wardrobe.bottoms[0],
        shoes: this.wardrobe.shoes[0],
        accessories: []
      },
      confidence: 0.5,
      explanation: "A simple casual outfit.",
      alternatives: []
    };
  }
}

class TaskEngine {
  constructor(tasks, preferences, context, history) {
    this.tasks = tasks.filter(t => !t.completed);
    this.preferences = preferences;
    this.context = context;
    this.history = history;
  }

  getQuadrant(task) {
    const urgent = task.urgency >= 4 || this.isDeadlineSoon(task.deadline);
    const important = task.importance >= 4;
    
    if (urgent && important) return "Q1";
    if (!urgent && important) return "Q2";
    if (urgent && !important) return "Q3";
    return "Q4";
  }

  isDeadlineSoon(deadline) {
    if (!deadline) return false;
    const deadlineDate = new Date(deadline);
    const today = new Date();
    const daysUntil = Math.ceil((deadlineDate - today) / (1000 * 60 * 60 * 24));
    return daysUntil <= 2;
  }

  categorizeByQuadrant() {
    const quadrants = { Q1: [], Q2: [], Q3: [], Q4: [] };
    this.tasks.forEach(task => {
      const quadrant = this.getQuadrant(task);
      quadrants[quadrant].push(task);
    });
    return quadrants;
  }

  decideNextTask() {
    if (this.tasks.length === 0) {
      return {
        task: null,
        confidence: 1.0,
        explanation: "No pending tasks! Take a break.",
        alternatives: [],
        quadrant: null
      };
    }

    const suitable = this.filterByContext();
    if (suitable.length === 0) {
      return {
        task: null,
        confidence: 0.5,
        explanation: "No suitable tasks for current energy/time.",
        alternatives: this.tasks.slice(0, 3),
        quadrant: null
      };
    }

    const scored = suitable.map(task => ({
      task,
      score: this.scoreTask(task),
      quadrant: this.getQuadrant(task)
    }));

    scored.sort((a, b) => b.score - a.score);
    const selected = scored[0];

    return {
      task: selected.task,
      confidence: selected.score,
      quadrant: selected.quadrant,
      explanation: this.explainTask(selected.task, selected.quadrant),
      alternatives: scored.slice(1, 4).map(s => s.task),
      timeBlock: this.suggestTimeBlock(selected.task)
    };
  }

  filterByContext() {
    const energy = this.context.energyLevel || "medium";
    const time = this.context.timeAvailable || 120;

    return this.tasks.filter(task => {
      if (energy === "low" && task.energyRequired === "high") return false;
      if (task.estimatedDuration > time) return false;
      return true;
    });
  }

  scoreTask(task) {
    let score = 0.3;
    score += 0.3 * (task.urgency / 5);
    score += 0.3 * (task.importance / 5);
    
    if (task.deadline) {
      const days = Math.ceil((new Date(task.deadline) - new Date()) / 86400000);
      if (days <= 1) score += 0.2;
      else if (days <= 3) score += 0.1;
    }

    // Energy match bonus
    const currentHour = this.context.currentTime || new Date().getHours();
    const energyLevel = this.predictEnergyLevel(currentHour);
    if (energyLevel === "high" && task.energyRequired === "high") score += 0.1;
    if (energyLevel === "low" && task.energyRequired === "low") score += 0.1;

    // Q1 tasks get priority
    if (this.getQuadrant(task) === "Q1") score *= 1.3;

    return Math.min(1.0, score);
  }

  predictEnergyLevel(hour) {
    const peakHours = this.preferences.peakEnergyHours || [9, 10, 11, 14, 15];
    const lowHours = this.preferences.lowEnergyHours || [13, 16, 17];
    
    if (peakHours.includes(hour)) return "high";
    if (lowHours.includes(hour)) return "low";
    return "medium";
  }

  suggestTimeBlock(task) {
    const duration = task.estimatedDuration;
    const blockDuration = Math.ceil(duration / 15) * 15;
    const buffer = task.energyRequired === "high" ? 15 : 
                   task.energyRequired === "medium" ? 10 : 5;
    
    return {
      duration: blockDuration,
      withBuffer: blockDuration + buffer,
      breakAfter: this.preferences.breakDuration || 10,
    };
  }

  explainTask(task, quadrant) {
    const parts = [];
    const quadrantNames = {
      Q1: "Urgent & Important (Do First)",
      Q2: "Not Urgent & Important (Schedule)",
      Q3: "Urgent & Not Important (Delegate)",
      Q4: "Not Urgent & Not Important (Eliminate)"
    };
    
    parts.push(`falls in ${quadrantNames[quadrant]}`);
    
    if (task.urgency >= 4) parts.push("is urgent");
    if (task.importance >= 4) parts.push("is important");
    if (task.deadline) {
      const days = Math.ceil((new Date(task.deadline) - new Date()) / 86400000);
      if (days <= 1) parts.push("has a deadline soon");
    }
    return parts.length > 0 ? `This task ${parts.join(", ")}.` : "This is a good task to work on.";
  }
}

// ============================================================================
// MAIN APP COMPONENT
// ============================================================================

export default function DecisionEaseApp() {
  // ========== STATE ==========
  const [activeModule, setActiveModule] = useState("meal"); // meal, wardrobe, task
  const [activeTab, setActiveTab] = useState("dashboard"); // dashboard, preferences, history

  // Meal state
  const [mealPreferences, setMealPreferences] = useState({
    dietaryRestrictions: [],
    allergies: [],
    preferredCuisines: [],
    customAllergy: "",
  });
  const [mealContext, setMealContext] = useState({
    mealType: "breakfast",
    timeAvailable: 30,
    energyLevel: "medium",
    mode: "normal",
  });
  const [mealHistory, setMealHistory] = useState([]);
  const [currentMealDecision, setCurrentMealDecision] = useState(null);

  // Wardrobe state
  const [wardrobePreferences, setWardrobePreferences] = useState({
    stylePreferences: ["casual"],
    avoidedColors: [],
    customColor: "",
    customStyle: "",
  });
  const [wardrobeContext, setWardrobeContext] = useState({
    weather: "moderate",
    temperature: 68,
    eventType: "none",
  });
  const [wardrobeHistory, setWardrobeHistory] = useState([]);
  const [currentOutfit, setCurrentOutfit] = useState(null);
  const [userWardrobe, setUserWardrobe] = useState(CLOTHING_DATABASE);
  const [editingCloset, setEditingCloset] = useState(false);
  const [newClothingItem, setNewClothingItem] = useState({
    name: "",
    color: "",
    formality: 3,
    category: "tops",
    style: [],
  });

  // Task state
  const [taskPreferences, setTaskPreferences] = useState({
    peakEnergyHours: [9, 10, 11, 14, 15],
    lowEnergyHours: [13, 16, 17],
    preferredWorkBlocks: 45,
    breakDuration: 10,
  });
  const [taskContext, setTaskContext] = useState({
    currentTime: new Date().getHours(),
    energyLevel: "medium",
    timeAvailable: 120,
  });
  const [tasks, setTasks] = useState([
    { id: 1, title: "Finish quarterly report", urgency: 5, importance: 5, estimatedDuration: 120, energyRequired: "high", category: "work", completed: false, deadline: "2026-02-06" },
    { id: 2, title: "Reply to client emails", urgency: 4, importance: 3, estimatedDuration: 30, energyRequired: "medium", category: "work", completed: false, deadline: "2026-02-05" },
    { id: 3, title: "Study for exam", urgency: 5, importance: 5, estimatedDuration: 90, energyRequired: "high", category: "study", completed: false, deadline: "2026-02-07" },
    { id: 4, title: "Workout at gym", urgency: 2, importance: 4, estimatedDuration: 60, energyRequired: "high", category: "health", completed: false },
    { id: 5, title: "Call mom", urgency: 2, importance: 4, estimatedDuration: 30, energyRequired: "low", category: "personal", completed: false },
    { id: 6, title: "Organize desk", urgency: 1, importance: 2, estimatedDuration: 45, energyRequired: "low", category: "personal", completed: false },
    { id: 7, title: "Prepare presentation", urgency: 5, importance: 5, estimatedDuration: 150, energyRequired: "high", category: "work", completed: false, deadline: "2026-02-07" },
    { id: 8, title: "Read industry article", urgency: 1, importance: 3, estimatedDuration: 20, energyRequired: "medium", category: "learning", completed: false },
  ]);
  const [taskHistory, setTaskHistory] = useState([]);
  const [currentTask, setCurrentTask] = useState(null);
  const [showNewTask, setShowNewTask] = useState(false);
  const [editingTask, setEditingTask] = useState(null);
  const [newTask, setNewTask] = useState({
    title: "",
    urgency: 3,
    importance: 3,
    estimatedDuration: 30,
    energyRequired: "medium",
    category: "work",
    deadline: ""
  });

  // ========== DECISION ENGINES ==========
  const mealEngine = new MealDecisionEngine(RECIPES_DB, mealPreferences, mealHistory);
  const wardrobeEngine = new WardrobeEngine(userWardrobe, wardrobePreferences, wardrobeHistory);
  const taskEngine = new TaskEngine(tasks, taskPreferences, taskContext, taskHistory);

  // ========== HANDLERS ==========
  const generateMealDecision = () => {
    const decision = mealEngine.generateDecision(mealContext);
    setCurrentMealDecision({ ...decision, id: Date.now(), timestamp: new Date() });
  };

  const handleMealFeedback = (accepted) => {
    if (currentMealDecision) {
      setMealHistory([{ ...currentMealDecision, userAccepted: accepted }, ...mealHistory]);
      setCurrentMealDecision(null);
    }
  };

  const generateOutfit = () => {
    const decision = wardrobeEngine.generateOutfit(wardrobeContext);
    setCurrentOutfit({ ...decision, id: Date.now(), timestamp: new Date() });
  };

  const handleOutfitFeedback = (accepted) => {
    if (currentOutfit) {
      setWardrobeHistory([{ ...currentOutfit, userAccepted: accepted }, ...wardrobeHistory]);
      setCurrentOutfit(null);
    }
  };

  const generateTaskDecision = () => {
    const decision = taskEngine.decideNextTask();
    setCurrentTask({ ...decision, id: Date.now(), timestamp: new Date() });
  };

  const handleTaskComplete = (accepted) => {
    if (currentTask && currentTask.task) {
      setTasks(tasks.map(t => t.id === currentTask.task.id ? { ...t, completed: true } : t));
      setTaskHistory([{ ...currentTask, userAccepted: accepted }, ...taskHistory]);
    }
    setCurrentTask(null);
  };

  const addCustomColor = () => {
    if (wardrobePreferences.customColor.trim()) {
      setWardrobePreferences({
        ...wardrobePreferences,
        avoidedColors: [...wardrobePreferences.avoidedColors, wardrobePreferences.customColor.toLowerCase().trim()],
        customColor: ""
      });
    }
  };

  const addCustomStyle = () => {
    if (wardrobePreferences.customStyle.trim()) {
      setWardrobePreferences({
        ...wardrobePreferences,
        stylePreferences: [...wardrobePreferences.stylePreferences, wardrobePreferences.customStyle.toLowerCase().trim()],
        customStyle: ""
      });
    }
  };

  const addClothingItem = () => {
    if (newClothingItem.name.trim() && newClothingItem.color.trim()) {
      const item = {
        ...newClothingItem,
        id: Date.now(),
        weather: ["all"],
        season: "all",
      };
      setUserWardrobe({
        ...userWardrobe,
        [newClothingItem.category]: [...userWardrobe[newClothingItem.category], item]
      });
      setNewClothingItem({ name: "", color: "", formality: 3, category: "tops", style: [] });
      setEditingCloset(false);
    }
  };

  const removeClothingItem = (category, id) => {
    setUserWardrobe({
      ...userWardrobe,
      [category]: userWardrobe[category].filter(item => item.id !== id)
    });
  };

  const addTask = () => {
    if (newTask.title.trim()) {
      const task = {
        ...newTask,
        id: Date.now(),
        completed: false
      };
      setTasks([...tasks, task]);
      setNewTask({
        title: "",
        urgency: 3,
        importance: 3,
        estimatedDuration: 30,
        energyRequired: "medium",
        category: "work",
        deadline: ""
      });
      setShowNewTask(false);
    }
  };

  const deleteTask = (taskId) => {
    setTasks(tasks.filter(t => t.id !== taskId));
  };

  // const updateTaskQuadrant = (taskId, newUrgency, newImportance) => {
  //   setTasks(tasks.map(t => 
  //     t.id === taskId 
  //       ? { ...t, urgency: newUrgency, importance: newImportance }
  //       : t
  //   ));
  // };

  const startEditingTask = (task) => {
    setEditingTask(task);
  };

  const saveTaskEdit = () => {
    if (editingTask) {
      setTasks(tasks.map(t => t.id === editingTask.id ? editingTask : t));
      setEditingTask(null);
    }
  };

  const categorizeTasksByQuadrant = () => {
    const quadrants = { Q1: [], Q2: [], Q3: [], Q4: [] };
    tasks.filter(t => !t.completed).forEach(task => {
      const quadrant = taskEngine.getQuadrant(task);
      quadrants[quadrant].push(task);
    });
    return quadrants;
  };

  const cuisines = ["pakistani", "indian", "korean", "thai", "japanese", "chinese", "italian", "french", "filipino", "mexican", "american", "mediterranean"];
  const styles = ["casual", "professional", "athletic", "formal", "feminine", "student", "vintage", "minimalist", "streetwear"];

  // ========== RENDER ==========
  return (
    <div className="min-h-screen bg-gradient-to-br from-muted-deep via-muted-wash to-muted-canvas">
      <div className="absolute inset-0 bg-[url('data:image/svg+xml;base64,PHN2ZyB3aWR0aD0iNjAiIGhlaWdodD0iNjAiIHhtbG5zPSJodHRwOi8vd3d3LnczLm9yZy8yMDAwL3N2ZyI+PGRlZnM+PHBhdHRlcm4gaWQ9ImdyaWQiIHdpZHRoPSI2MCIgaGVpZ2h0PSI2MCIgcGF0dGVyblVuaXRzPSJ1c2VyU3BhY2VPblVzZSI+PHBhdGggZD0iTSAxMCAwIEwgMCAwIDAgMTAiIGZpbGw9Im5vbmUiIHN0cm9rZT0iI2ZmZiIgc3Ryb2tlLW9wYWNpdHk9IjAuMDUiIHN0cm9rZS13aWR0aD0iMSIvPjwvcGF0dGVybj48L2RlZnM+PHJlY3Qgd2lkdGg9IjEwMCUiIGhlaWdodD0iMTAwJSIgZmlsbD0idXJsKCNncmlkKSIvPjwvc3ZnPg==')] opacity-40"></div>
      
      <div className="relative max-w-7xl mx-auto p-6">
        {/* Header */}
        <div className="text-center mb-12 pt-8">
          <h1 className="text-6xl font-black text-transparent bg-clip-text bg-gradient-to-r from-violet-300/90 via-purple-300/80 to-violet-400/85 mb-3 tracking-tight" style={{ fontFamily: "'Space Grotesk', sans-serif" }}>
            DecisionEase
          </h1>
          <p className="text-purple-200/85 text-lg font-light tracking-wide">Eliminate decision fatigue • Live intentionally</p>
        </div>

        {/* Module Selector */}
        <div className="flex gap-3 mb-8 bg-white/5 backdrop-blur-xl p-2 rounded-2xl border border-white/10">
          {[
            { id: "meal", icon: "🍽️", label: "Meals" },
            { id: "wardrobe", icon: "👔", label: "Wardrobe" },
            { id: "task", icon: "🎯", label: "Tasks" }
          ].map(module => (
            <button
              key={module.id}
              onClick={() => { setActiveModule(module.id); setActiveTab("dashboard"); }}
              className={`flex-1 py-4 px-6 rounded-xl font-bold text-lg transition-all duration-300 ${
                activeModule === module.id
                  ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white shadow-2xl scale-105'
                  : 'text-zinc-400 hover:text-white hover:bg-white/5'
              }`}
            >
              <span className="mr-2">{module.icon}</span>
              {module.label}
            </button>
          ))}
        </div>

        {/* Tab Navigation */}
        <div className="flex gap-2 mb-6">
          {["dashboard", "preferences", "history"].map(tab => (
            <button
              key={tab}
              onClick={() => setActiveTab(tab)}
              className={`flex-1 py-3 px-4 rounded-xl font-semibold capitalize transition-all ${
                activeTab === tab
                  ? 'bg-white/10 text-white border-2 border-violet-400/50'
                  : 'bg-white/5 text-zinc-400 hover:bg-white/10 border-2 border-transparent'
              }`}
            >
              {tab}
            </button>
          ))}
        </div>

        {/* ========== MEAL MODULE ========== */}
        {activeModule === "meal" && activeTab === "dashboard" && (
          <div className="space-y-6">
            {/* Context */}
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
              <h3 className="text-2xl font-bold text-white mb-4">Meal Context</h3>
              <div className="space-y-4">
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Meal Type</label>
                  <div className="grid grid-cols-3 gap-2">
                    {["Breakfast", "Lunch", "Dinner"].map(type => (
                      <button
                        key={type}
                        onClick={() => setMealContext({...mealContext, mealType: type.toLowerCase()})}
                        className={`py-2 px-4 rounded-lg font-semibold transition ${
                          mealContext.mealType === type.toLowerCase()
                            ? 'bg-gradient-to-r from-purple-600 to-violet-700 text-white'
                            : 'bg-white/10 text-gray-300 hover:bg-white/20'
                        }`}
                      >
                        {type}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Time Available: {mealContext.timeAvailable} min</label>
                  <input
                    type="range"
                    min="10"
                    max="120"
                    value={mealContext.timeAvailable}
                    onChange={(e) => setMealContext({...mealContext, timeAvailable: parseInt(e.target.value)})}
                    className="w-full accent-purple-500"
                  />
                </div>
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Energy Level</label>
                  <div className="grid grid-cols-3 gap-2">
                    {["low", "medium", "high"].map(level => (
                      <button
                        key={level}
                        onClick={() => setMealContext({...mealContext, energyLevel: level})}
                        className={`py-2 px-4 rounded-lg font-semibold capitalize transition ${
                          mealContext.energyLevel === level
                            ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white'
                            : 'bg-white/10 text-gray-300 hover:bg-white/20'
                        }`}
                      >
                        {level}
                      </button>
                    ))}
                  </div>
                </div>
              </div>
            </div>

            {/* Decision Display */}
            {currentMealDecision ? (
              <div className="bg-gradient-to-br from-violet-800 via-purple-900 to-violet-900 rounded-2xl p-8 shadow-2xl border border-violet-500/35">
                <h2 className="text-3xl font-black text-white mb-4">{currentMealDecision.suggestion.name}</h2>
                <div className="bg-white/20 backdrop-blur rounded-xl p-4 mb-4">
                  <div className="grid grid-cols-3 gap-4 text-white text-sm">
                    <div><span className="opacity-75">Cuisine:</span> <strong>{currentMealDecision.suggestion.cuisineType}</strong></div>
                    <div><span className="opacity-75">Prep:</span> <strong>{currentMealDecision.suggestion.prepTime}m</strong></div>
                    <div><span className="opacity-75">Cook:</span> <strong>{currentMealDecision.suggestion.cookTime}m</strong></div>
                  </div>
                </div>
                <div className="bg-white/20 backdrop-blur rounded-xl p-4 mb-6 text-white">
                  <p className="mb-2"><strong>Why?</strong> {currentMealDecision.explanation}</p>
                  <p className="text-sm opacity-75">Confidence: {(currentMealDecision.confidence * 100).toFixed(0)}%</p>
                </div>
                <div className="flex gap-3">
                  <button
                    onClick={() => handleMealFeedback(false)}
                    className="flex-1 bg-white/20 hover:bg-white/30 py-3 rounded-xl font-bold text-white transition"
                  >
                    👎 Skip
                  </button>
                  <button
                    onClick={() => handleMealFeedback(true)}
                    className="flex-1 bg-white hover:bg-zinc-100 py-3 rounded-xl font-bold text-violet-700 transition"
                  >
                    ✅ Cook This
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center py-20">
                <button
                  onClick={generateMealDecision}
                  className="bg-gradient-to-r from-violet-600 via-purple-700 to-violet-800 text-white text-2xl font-black py-6 px-16 rounded-2xl shadow-2xl hover:scale-105 transition-transform"
                >
                  ✨ Decide My Meal
                </button>
              </div>
            )}
          </div>
        )}

        {activeModule === "meal" && activeTab === "preferences" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20 space-y-6">
            <h3 className="text-2xl font-bold text-white">Meal Preferences</h3>
            
            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Preferred Cuisines</label>
              <div className="flex flex-wrap gap-2">
                {cuisines.map(cuisine => (
                  <button
                    key={cuisine}
                    onClick={() => {
                      const updated = mealPreferences.preferredCuisines?.includes(cuisine)
                        ? mealPreferences.preferredCuisines.filter(c => c !== cuisine)
                        : [...(mealPreferences.preferredCuisines || []), cuisine];
                      setMealPreferences({...mealPreferences, preferredCuisines: updated});
                    }}
                    className={`px-4 py-2 rounded-lg font-semibold capitalize transition ${
                      mealPreferences.preferredCuisines?.includes(cuisine)
                        ? 'bg-gradient-to-r from-purple-600 to-violet-700 text-white'
                        : 'bg-white/10 text-gray-300 hover:bg-white/20'
                    }`}
                  >
                    {cuisine}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Dietary Restrictions</label>
              <div className="flex flex-wrap gap-2">
                {["vegetarian", "vegan", "gluten-free", "dairy-free"].map(diet => (
                  <button
                    key={diet}
                    onClick={() => {
                      const updated = mealPreferences.dietaryRestrictions?.includes(diet)
                        ? mealPreferences.dietaryRestrictions.filter(d => d !== diet)
                        : [...(mealPreferences.dietaryRestrictions || []), diet];
                      setMealPreferences({...mealPreferences, dietaryRestrictions: updated});
                    }}
                    className={`px-4 py-2 rounded-lg font-semibold capitalize transition ${
                      mealPreferences.dietaryRestrictions?.includes(diet)
                        ? 'bg-violet-600 text-white'
                        : 'bg-white/10 text-gray-300 hover:bg-white/20'
                    }`}
                  >
                    {diet}
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Allergies</label>
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  placeholder="Type allergy (e.g., peanuts)"
                  value={mealPreferences.customAllergy}
                  onChange={(e) => setMealPreferences({...mealPreferences, customAllergy: e.target.value})}
                  className="flex-1 px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                  onKeyPress={(e) => {
                    if (e.key === 'Enter' && mealPreferences.customAllergy.trim()) {
                      setMealPreferences({
                        ...mealPreferences,
                        allergies: [...(mealPreferences.allergies || []), mealPreferences.customAllergy.toLowerCase().trim()],
                        customAllergy: ""
                      });
                    }
                  }}
                />
                <button
                  onClick={() => {
                    if (mealPreferences.customAllergy.trim()) {
                      setMealPreferences({
                        ...mealPreferences,
                        allergies: [...(mealPreferences.allergies || []), mealPreferences.customAllergy.toLowerCase().trim()],
                        customAllergy: ""
                      });
                    }
                  }}
                  className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg font-semibold"
                >
                  Add
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {mealPreferences.allergies?.map(allergy => (
                  <span key={allergy} className="bg-rose-900/70 text-rose-100 px-3 py-1 rounded-lg flex items-center gap-2 border border-rose-400/25">
                    {allergy}
                    <button
                      onClick={() => setMealPreferences({
                        ...mealPreferences,
                        allergies: mealPreferences.allergies.filter(a => a !== allergy)
                      })}
                      className="hover:bg-rose-800/70 rounded"
                    >
                      <X size={14} />
                    </button>
                  </span>
                ))}
              </div>
            </div>
          </div>
        )}

        {activeModule === "meal" && activeTab === "history" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
            <h3 className="text-2xl font-bold text-white mb-4">Meal History</h3>
            {mealHistory.length === 0 ? (
              <p className="text-zinc-400 text-center py-8">No meal decisions yet</p>
            ) : (
              <div className="space-y-3">
                {mealHistory.slice(0, 10).map((item, idx) => (
                  <div key={idx} className={`p-4 rounded-xl border-2 ${
                    item.userAccepted ? 'bg-violet-500/15 border-violet-400/35' : 'bg-rose-900/30 border-rose-400/30'
                  }`}>
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="text-white font-semibold">{item.suggestion.name}</div>
                        <div className="text-sm text-gray-300">{item.suggestion.cuisineType} • {new Date(item.timestamp).toLocaleString()}</div>
                      </div>
                      <div className="text-2xl">{item.userAccepted ? '✅' : '👎'}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ========== WARDROBE MODULE ========== */}
        {activeModule === "wardrobe" && activeTab === "dashboard" && (
          <div className="space-y-6">
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
              <h3 className="text-2xl font-bold text-white mb-4">Today's Context</h3>
              <div className="space-y-4">
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Weather</label>
                  <div className="grid grid-cols-5 gap-2">
                    {['cold', 'cool', 'moderate', 'warm', 'hot'].map(w => (
                      <button
                        key={w}
                        onClick={() => setWardrobeContext({...wardrobeContext, weather: w})}
                        className={`py-2 px-3 rounded-lg font-semibold capitalize transition ${
                          wardrobeContext.weather === w
                            ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white'
                            : 'bg-white/10 text-gray-300 hover:bg-white/20'
                        }`}
                      >
                        {w}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Calendar Event</label>
                  <select
                    value={wardrobeContext.eventType}
                    onChange={(e) => setWardrobeContext({...wardrobeContext, eventType: e.target.value})}
                    className="w-full px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                  >
                    {Object.entries(EVENT_TYPES).map(([key, val]) => (
                      <option key={key} value={key} className="bg-gray-800">{val.description}</option>
                    ))}
                  </select>
                </div>
              </div>
            </div>

            {currentOutfit ? (
              <div className="bg-gradient-to-br from-violet-900 via-purple-950 to-violet-900 rounded-2xl p-8 shadow-2xl border border-violet-500/35">
                <h2 className="text-3xl font-black text-white mb-6">Your Outfit</h2>
                <div className="grid grid-cols-2 gap-4 mb-6">
                  {["top", "bottom", "shoes"].map(part => (
                    <div key={part} className="bg-white/20 backdrop-blur rounded-xl p-4">
                      <div className="text-sm font-semibold text-violet-200/80 mb-1 capitalize">{part}</div>
                      <div className="text-white font-bold">{currentOutfit.outfit[part].name}</div>
                      <div className="text-sm text-gray-200">Color: {currentOutfit.outfit[part].color}</div>
                    </div>
                  ))}
                  <div className="bg-white/20 backdrop-blur rounded-xl p-4">
                    <div className="text-sm font-semibold text-violet-200/80 mb-1">Accessories</div>
                    {currentOutfit.outfit.accessories.length > 0 ? (
                      currentOutfit.outfit.accessories.map((acc, i) => (
                        <div key={i} className="text-white text-sm">{acc.name}</div>
                      ))
                    ) : (
                      <div className="text-gray-300 text-sm">None</div>
                    )}
                  </div>
                </div>
                <div className="bg-white/20 backdrop-blur rounded-xl p-4 mb-6 text-white">
                  <p className="mb-2"><strong>Why?</strong> {currentOutfit.explanation}</p>
                  <p className="text-sm opacity-75">Confidence: {(currentOutfit.confidence * 100).toFixed(0)}%</p>
                </div>
                <div className="flex gap-3">
                  <button
                    onClick={() => handleOutfitFeedback(false)}
                    className="flex-1 bg-white/20 hover:bg-white/30 py-3 rounded-xl font-bold text-white transition"
                  >
                    👎 Try Again
                  </button>
                  <button
                    onClick={() => handleOutfitFeedback(true)}
                    className="flex-1 bg-white hover:bg-gray-100 py-3 rounded-xl font-bold text-violet-700 transition"
                  >
                    ✅ Wear This
                  </button>
                </div>
              </div>
            ) : (
              <div className="text-center py-20">
                <button
                  onClick={generateOutfit}
                  className="bg-gradient-to-r from-violet-600 via-purple-700 to-violet-800 text-white text-2xl font-black py-6 px-16 rounded-2xl shadow-2xl hover:scale-105 transition-transform"
                >
                  ✨ Create My Outfit
                </button>
              </div>
            )}
          </div>
        )}

        {activeModule === "wardrobe" && activeTab === "preferences" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20 space-y-6">
            <h3 className="text-2xl font-bold text-white">Style Profile</h3>
            
            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Style Preferences</label>
              <div className="flex flex-wrap gap-2 mb-2">
                {styles.map(style => (
                  <button
                    key={style}
                    onClick={() => {
                      const updated = wardrobePreferences.stylePreferences?.includes(style)
                        ? wardrobePreferences.stylePreferences.filter(s => s !== style)
                        : [...(wardrobePreferences.stylePreferences || []), style];
                      setWardrobePreferences({...wardrobePreferences, stylePreferences: updated});
                    }}
                    className={`px-4 py-2 rounded-lg font-semibold capitalize transition ${
                      wardrobePreferences.stylePreferences?.includes(style)
                        ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white'
                        : 'bg-white/10 text-gray-300 hover:bg-white/20'
                    }`}
                  >
                    {style}
                  </button>
                ))}
              </div>
              <div className="flex gap-2">
                <input
                  type="text"
                  placeholder="Add custom style..."
                  value={wardrobePreferences.customStyle}
                  onChange={(e) => setWardrobePreferences({...wardrobePreferences, customStyle: e.target.value})}
                  className="flex-1 px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                  onKeyPress={(e) => e.key === 'Enter' && addCustomStyle()}
                />
                <button
                  onClick={addCustomStyle}
                  className="bg-violet-600 hover:bg-violet-700 text-white px-4 py-2 rounded-lg font-semibold"
                >
                  Add
                </button>
              </div>
            </div>

            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Colors to Avoid</label>
              <div className="flex gap-2 mb-2">
                <input
                  type="text"
                  placeholder="Type color to avoid..."
                  value={wardrobePreferences.customColor}
                  onChange={(e) => setWardrobePreferences({...wardrobePreferences, customColor: e.target.value})}
                  className="flex-1 px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                  onKeyPress={(e) => e.key === 'Enter' && addCustomColor()}
                />
                <button
                  onClick={addCustomColor}
                  className="bg-purple-600 hover:bg-purple-700 text-white px-4 py-2 rounded-lg font-semibold"
                >
                  Add
                </button>
              </div>
              <div className="flex flex-wrap gap-2">
                {wardrobePreferences.avoidedColors?.map(color => (
                  <span key={color} className="bg-rose-900/70 text-rose-100 px-3 py-1 rounded-lg flex items-center gap-2 capitalize border border-rose-400/25">
                    {color}
                    <button
                      onClick={() => setWardrobePreferences({
                        ...wardrobePreferences,
                        avoidedColors: wardrobePreferences.avoidedColors.filter(c => c !== color)
                      })}
                      className="hover:bg-rose-800/70 rounded"
                    >
                      <X size={14} />
                    </button>
                  </span>
                ))}
              </div>
            </div>

            <div className="pt-4 border-t border-white/20">
              <button
                onClick={() => setEditingCloset(!editingCloset)}
                className="w-full bg-gradient-to-r from-violet-600 to-purple-700 text-white font-bold py-3 rounded-xl hover:scale-105 transition-transform"
              >
                {editingCloset ? "Done Editing" : "✏️ Edit My Virtual Closet"}
              </button>
            </div>

            {editingCloset && (
              <div className="space-y-4 pt-4 border-t border-white/20">
                <h4 className="text-xl font-bold text-white">Add Clothing Item</h4>
                <div className="grid grid-cols-2 gap-3">
                  <input
                    type="text"
                    placeholder="Item name..."
                    value={newClothingItem.name}
                    onChange={(e) => setNewClothingItem({...newClothingItem, name: e.target.value})}
                    className="px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                  />
                  <input
                    type="text"
                    placeholder="Color..."
                    value={newClothingItem.color}
                    onChange={(e) => setNewClothingItem({...newClothingItem, color: e.target.value})}
                    className="px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                  />
                  <select
                    value={newClothingItem.category}
                    onChange={(e) => setNewClothingItem({...newClothingItem, category: e.target.value})}
                    className="px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                  >
                    <option value="tops" className="bg-gray-800">Tops</option>
                    <option value="bottoms" className="bg-gray-800">Bottoms</option>
                    <option value="shoes" className="bg-gray-800">Shoes</option>
                    <option value="accessories" className="bg-gray-800">Accessories</option>
                  </select>
                  <div>
                    <label className="text-xs text-gray-300">Formality: {newClothingItem.formality}</label>
                    <input
                      type="range"
                      min="1"
                      max="5"
                      value={newClothingItem.formality}
                      onChange={(e) => setNewClothingItem({...newClothingItem, formality: parseInt(e.target.value)})}
                      className="w-full accent-purple-500"
                    />
                  </div>
                </div>
                <button
                  onClick={addClothingItem}
                  className="w-full bg-gradient-to-r from-violet-700 to-purple-800 hover:from-violet-600 hover:to-purple-700 text-white font-bold py-2 rounded-lg transition"
                >
                  + Add Item
                </button>

                <div className="space-y-3 max-h-96 overflow-y-auto">
                  {Object.entries(userWardrobe).map(([category, items]) => (
                    <div key={category}>
                      <h5 className="text-lg font-bold text-purple-200/85 capitalize mb-2">{category}</h5>
                      <div className="grid grid-cols-2 gap-2">
                        {items.map(item => (
                          <div key={item.id} className="bg-white/10 p-3 rounded-lg flex justify-between items-center">
                            <div>
                              <div className="text-white font-semibold text-sm">{item.name}</div>
                              <div className="text-xs text-gray-300">{item.color}</div>
                            </div>
                            <button
                              onClick={() => removeClothingItem(category, item.id)}
                              className="text-rose-300 hover:text-rose-200"
                            >
                              <Trash2 size={16} />
                            </button>
                          </div>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            )}
          </div>
        )}

        {activeModule === "wardrobe" && activeTab === "history" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
            <h3 className="text-2xl font-bold text-white mb-4">Outfit History</h3>
            {wardrobeHistory.length === 0 ? (
              <p className="text-zinc-400 text-center py-8">No outfits created yet</p>
            ) : (
              <div className="space-y-3">
                {wardrobeHistory.slice(0, 10).map((item, idx) => (
                  <div key={idx} className={`p-4 rounded-xl border-2 ${
                    item.userAccepted ? 'bg-violet-500/15 border-violet-400/35' : 'bg-rose-900/30 border-rose-400/30'
                  }`}>
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="text-white font-semibold">
                          {item.outfit.top.name} + {item.outfit.bottom.name} + {item.outfit.shoes.name}
                        </div>
                        <div className="text-sm text-gray-300">{new Date(item.timestamp).toLocaleString()}</div>
                      </div>
                      <div className="text-2xl">{item.userAccepted ? '✅' : '👎'}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}

        {/* ========== TASK MODULE ========== */}
        {activeModule === "task" && activeTab === "dashboard" && (
          <div className="space-y-6">
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
              <h3 className="text-2xl font-bold text-white mb-4">Current Context</h3>
              <div className="space-y-4">
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">
                    Current Time: {taskContext.currentTime}:00
                  </label>
                  <input
                    type="range"
                    min="6"
                    max="22"
                    value={taskContext.currentTime}
                    onChange={(e) => setTaskContext({...taskContext, currentTime: parseInt(e.target.value)})}
                    className="w-full accent-violet-500"
                  />
                </div>
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Energy Level</label>
                  <div className="grid grid-cols-3 gap-2">
                    {["low", "medium", "high"].map(level => (
                      <button
                        key={level}
                        onClick={() => setTaskContext({...taskContext, energyLevel: level})}
                        className={`py-2 px-4 rounded-lg font-semibold capitalize transition ${
                          taskContext.energyLevel === level
                            ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white'
                            : 'bg-white/10 text-gray-300 hover:bg-white/20'
                        }`}
                      >
                        {level}
                      </button>
                    ))}
                  </div>
                </div>
                <div>
                  <label className="text-purple-200/85 font-semibold mb-2 block">Time Available: {taskContext.timeAvailable} min</label>
                  <input
                    type="range"
                    min="15"
                    max="240"
                    step="15"
                    value={taskContext.timeAvailable}
                    onChange={(e) => setTaskContext({...taskContext, timeAvailable: parseInt(e.target.value)})}
                    className="w-full accent-violet-500"
                  />
                </div>
              </div>
            </div>

            {/* Decision Display */}
            {currentTask ? (
              currentTask.task ? (
                <div className="bg-gradient-to-br from-violet-800 via-purple-900 to-violet-900 rounded-2xl p-8 shadow-2xl border border-violet-500/35">
                  <div className="flex items-center gap-3 mb-4">
                    <h2 className="text-3xl font-black text-white flex-1">{currentTask.task.title}</h2>
                    <span className="bg-white/20 px-3 py-1 rounded-lg text-white font-bold text-sm">
                      {currentTask.quadrant}
                    </span>
                  </div>
                  
                  <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-6">
                    <div className="bg-white/20 backdrop-blur rounded-xl p-3 text-white">
                      <div className="text-sm opacity-75">Category</div>
                      <div className="font-bold capitalize">{currentTask.task.category}</div>
                    </div>
                    <div className="bg-white/20 backdrop-blur rounded-xl p-3 text-white">
                      <div className="text-sm opacity-75">Duration</div>
                      <div className="font-bold">{currentTask.task.estimatedDuration} min</div>
                    </div>
                    <div className="bg-white/20 backdrop-blur rounded-xl p-3 text-white">
                      <div className="text-sm opacity-75">Energy</div>
                      <div className="font-bold capitalize">{currentTask.task.energyRequired}</div>
                    </div>
                    <div className="bg-white/20 backdrop-blur rounded-xl p-3 text-white">
                      <div className="text-sm opacity-75">Urgency/Importance</div>
                      <div className="font-bold">{currentTask.task.urgency}/{currentTask.task.importance}</div>
                    </div>
                  </div>

                  {currentTask.task.deadline && (
                    <div className="bg-white/20 backdrop-blur rounded-xl p-3 mb-4 text-white">
                      <div className="text-sm opacity-75">Deadline</div>
                      <div className="font-bold">{new Date(currentTask.task.deadline).toLocaleDateString()}</div>
                    </div>
                  )}

                  <div className="bg-white/20 backdrop-blur rounded-xl p-4 mb-6 text-white">
                    <p className="mb-2"><strong>Why this task?</strong> {currentTask.explanation}</p>
                    <p className="text-sm opacity-75">Confidence: {(currentTask.confidence * 100).toFixed(0)}%</p>
                  </div>

                  {currentTask.timeBlock && (
                    <div className="bg-white/20 backdrop-blur rounded-xl p-4 mb-6 text-white">
                      <p className="text-sm font-semibold mb-2">⏱️ Suggested Time Block</p>
                      <div className="grid grid-cols-3 gap-2 text-sm">
                        <div>
                          <div className="opacity-75">Duration</div>
                          <div className="font-bold">{currentTask.timeBlock.duration} min</div>
                        </div>
                        <div>
                          <div className="opacity-75">With Buffer</div>
                          <div className="font-bold">{currentTask.timeBlock.withBuffer} min</div>
                        </div>
                        <div>
                          <div className="opacity-75">Break After</div>
                          <div className="font-bold">{currentTask.timeBlock.breakAfter} min</div>
                        </div>
                      </div>
                    </div>
                  )}

                  {currentTask.alternatives && currentTask.alternatives.length > 0 && (
                    <div className="mb-6">
                      <p className="text-white font-semibold mb-2">Alternative tasks:</p>
                      <div className="space-y-2">
                        {currentTask.alternatives.map((alt, idx) => (
                          <div key={idx} className="bg-white/10 p-2 rounded-lg text-white text-sm">
                            • {alt.title}
                          </div>
                        ))}
                      </div>
                    </div>
                  )}

                  <div className="flex gap-3">
                    <button
                      onClick={() => setCurrentTask(null)}
                      className="flex-1 bg-white/20 hover:bg-white/30 py-3 rounded-xl font-bold text-white transition"
                    >
                      ↻ Choose Different
                    </button>
                    <button
                      onClick={() => handleTaskComplete(true)}
                      className="flex-1 bg-white hover:bg-gray-100 py-3 rounded-xl font-bold text-violet-700 transition"
                    >
                      ✅ Start Task
                    </button>
                  </div>
                </div>
              ) : (
                <div className="bg-gradient-to-br from-violet-900 via-purple-900 to-violet-950 rounded-2xl p-8 shadow-2xl text-white text-center border border-violet-500/35">
                  <div className="text-6xl mb-4">🎉</div>
                  <h2 className="text-2xl font-bold mb-2">{currentTask.explanation}</h2>
                  <button
                    onClick={() => setCurrentTask(null)}
                    className="mt-4 bg-white text-violet-800 px-6 py-2 rounded-lg font-bold hover:bg-gray-100 transition"
                  >
                    Close
                  </button>
                </div>
              )
            ) : (
              <div className="text-center py-20">
                <button
                  onClick={generateTaskDecision}
                  className="bg-gradient-to-r from-violet-600 via-purple-700 to-violet-800 text-white text-2xl font-black py-6 px-16 rounded-2xl shadow-2xl hover:scale-105 transition-transform"
                >
                  🎯 What Should I Do Next?
                </button>
              </div>
            )}

            {/* Eisenhower Matrix View */}
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
              <h3 className="text-2xl font-bold text-white mb-4">Eisenhower Matrix</h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {Object.entries({
                  Q1: { name: "Urgent & Important", description: "Do First", color: "from-rose-900/90 to-violet-950", border: "border-rose-500/40" },
                  Q2: { name: "Not Urgent & Important", description: "Schedule", color: "from-violet-700 to-purple-800", border: "border-violet-400/40" },
                  Q3: { name: "Urgent & Not Important", description: "Delegate", color: "from-amber-900/80 to-violet-950", border: "border-amber-500/35" },
                  Q4: { name: "Not Urgent & Not Important", description: "Eliminate", color: "from-zinc-800 to-zinc-950", border: "border-zinc-500/35" }
                }).map(([key, info]) => {
                  const quadrantTasks = categorizeTasksByQuadrant()[key];
                  return (
                    <div key={key} className={`bg-gradient-to-br ${info.color} rounded-xl p-4 border-2 ${info.border}`}>
                      <div className="flex items-center justify-between mb-3">
                        <div>
                          <div className="font-black text-white text-lg">{info.name}</div>
                          <div className="text-sm text-white/80">{info.description}</div>
                        </div>
                        <div className="bg-white/20 px-2 py-1 rounded text-white font-bold text-sm">
                          {quadrantTasks.length}
                        </div>
                      </div>
                      <div className="space-y-2 max-h-64 overflow-y-auto">
                        {quadrantTasks.map(task => (
                          <div key={task.id} className="bg-white/20 backdrop-blur p-3 rounded-lg">
                            <div className="flex items-start justify-between gap-2">
                              <div className="flex-1">
                                <div className="text-white font-semibold text-sm">{task.title}</div>
                                <div className="text-xs text-white/70 mt-1">
                                  {task.category} • {task.estimatedDuration}m • {task.energyRequired}
                                </div>
                                {task.deadline && (
                                  <div className="text-xs text-white/90 mt-1">
                                    📅 {new Date(task.deadline).toLocaleDateString()}
                                  </div>
                                )}
                              </div>
                              <div className="flex gap-1">
                                <button
                                  onClick={() => startEditingTask(task)}
                                  className="text-white/80 hover:text-white p-1"
                                  title="Edit task"
                                >
                                  <Edit2 size={14} />
                                </button>
                                <button
                                  onClick={() => deleteTask(task.id)}
                                  className="text-white/80 hover:text-white p-1"
                                  title="Delete task"
                                >
                                  <Trash2 size={14} />
                                </button>
                              </div>
                            </div>
                          </div>
                        ))}
                        {quadrantTasks.length === 0 && (
                          <div className="text-white/60 text-sm italic text-center py-4">
                            No tasks in this quadrant
                          </div>
                        )}
                      </div>
                    </div>
                  );
                })}
              </div>
            </div>

            {/* Task Management */}
            <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
              <div className="flex justify-between items-center mb-4">
                <h3 className="text-xl font-bold text-white">Your Tasks</h3>
                <button
                  onClick={() => setShowNewTask(!showNewTask)}
                  className="bg-gradient-to-r from-violet-600 to-purple-700 hover:from-violet-700 hover:to-purple-800 text-white px-4 py-2 rounded-lg font-semibold transition flex items-center gap-2"
                >
                  <Plus size={18} />
                  Add Task
                </button>
              </div>

              {/* Add New Task Form */}
              {showNewTask && (
                <div className="bg-white/5 rounded-xl p-4 mb-4 border border-white/10">
                  <h4 className="text-white font-bold mb-3">Create New Task</h4>
                  <div className="space-y-3">
                    <input
                      type="text"
                      placeholder="Task title..."
                      value={newTask.title}
                      onChange={(e) => setNewTask({...newTask, title: e.target.value})}
                      className="w-full px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                    />
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Urgency: {newTask.urgency}/5</label>
                        <input
                          type="range"
                          min="1"
                          max="5"
                          value={newTask.urgency}
                          onChange={(e) => setNewTask({...newTask, urgency: parseInt(e.target.value)})}
                          className="w-full accent-rose-400"
                        />
                      </div>
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Importance: {newTask.importance}/5</label>
                        <input
                          type="range"
                          min="1"
                          max="5"
                          value={newTask.importance}
                          onChange={(e) => setNewTask({...newTask, importance: parseInt(e.target.value)})}
                          className="w-full accent-violet-400"
                        />
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Duration (min): {newTask.estimatedDuration}</label>
                        <input
                          type="range"
                          min="10"
                          max="240"
                          step="10"
                          value={newTask.estimatedDuration}
                          onChange={(e) => setNewTask({...newTask, estimatedDuration: parseInt(e.target.value)})}
                          className="w-full accent-purple-500"
                        />
                      </div>
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Energy Required</label>
                        <select
                          value={newTask.energyRequired}
                          onChange={(e) => setNewTask({...newTask, energyRequired: e.target.value})}
                          className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                        >
                          <option value="low" className="bg-gray-800">Low</option>
                          <option value="medium" className="bg-gray-800">Medium</option>
                          <option value="high" className="bg-gray-800">High</option>
                        </select>
                      </div>
                    </div>
                    <div className="grid grid-cols-2 gap-3">
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Category</label>
                        <input
                          type="text"
                          placeholder="e.g., work, study, personal"
                          value={newTask.category}
                          onChange={(e) => setNewTask({...newTask, category: e.target.value})}
                          className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                        />
                      </div>
                      <div>
                        <label className="text-purple-200/85 text-sm mb-1 block">Deadline (optional)</label>
                        <input
                          type="date"
                          value={newTask.deadline}
                          onChange={(e) => setNewTask({...newTask, deadline: e.target.value})}
                          className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                        />
                      </div>
                    </div>
                    <div className="flex gap-2">
                      <button
                        onClick={addTask}
                        className="flex-1 bg-gradient-to-r from-violet-700 to-purple-800 hover:from-violet-600 hover:to-purple-700 text-white py-2 rounded-lg font-semibold transition"
                      >
                        ✓ Add Task
                      </button>
                      <button
                        onClick={() => setShowNewTask(false)}
                        className="flex-1 bg-zinc-600 hover:bg-zinc-500 text-white py-2 rounded-lg font-semibold transition"
                      >
                        Cancel
                      </button>
                    </div>
                  </div>
                </div>
              )}

              {/* Edit Task Modal */}
              {editingTask && (
                <div className="fixed inset-0 bg-black/80 backdrop-blur-sm flex items-center justify-center z-50 p-4">
                  <div className="bg-gradient-to-br from-violet-950 via-purple-950 to-zinc-950 rounded-2xl p-6 max-w-md w-full border border-violet-400/20">
                    <h4 className="text-white font-bold text-xl mb-4">Edit Task</h4>
                    <div className="space-y-3">
                      <input
                        type="text"
                        value={editingTask.title}
                        onChange={(e) => setEditingTask({...editingTask, title: e.target.value})}
                        className="w-full px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                      />
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="text-purple-200/85 text-sm mb-1 block">Urgency: {editingTask.urgency}/5</label>
                          <input
                            type="range"
                            min="1"
                            max="5"
                            value={editingTask.urgency}
                            onChange={(e) => setEditingTask({...editingTask, urgency: parseInt(e.target.value)})}
                            className="w-full accent-rose-400"
                          />
                        </div>
                        <div>
                          <label className="text-purple-200/85 text-sm mb-1 block">Importance: {editingTask.importance}/5</label>
                          <input
                            type="range"
                            min="1"
                            max="5"
                            value={editingTask.importance}
                            onChange={(e) => setEditingTask({...editingTask, importance: parseInt(e.target.value)})}
                            className="w-full accent-violet-400"
                          />
                        </div>
                      </div>
                      <div className="grid grid-cols-2 gap-3">
                        <div>
                          <label className="text-purple-200/85 text-sm mb-1 block">Duration: {editingTask.estimatedDuration}m</label>
                          <input
                            type="range"
                            min="10"
                            max="240"
                            step="10"
                            value={editingTask.estimatedDuration}
                            onChange={(e) => setEditingTask({...editingTask, estimatedDuration: parseInt(e.target.value)})}
                            className="w-full accent-purple-500"
                          />
                        </div>
                        <div>
                          <label className="text-purple-200/85 text-sm mb-1 block">Energy</label>
                          <select
                            value={editingTask.energyRequired}
                            onChange={(e) => setEditingTask({...editingTask, energyRequired: e.target.value})}
                            className="w-full px-3 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                          >
                            <option value="low" className="bg-gray-800">Low</option>
                            <option value="medium" className="bg-gray-800">Medium</option>
                            <option value="high" className="bg-gray-800">High</option>
                          </select>
                        </div>
                      </div>
                      <input
                        type="text"
                        placeholder="Category"
                        value={editingTask.category}
                        onChange={(e) => setEditingTask({...editingTask, category: e.target.value})}
                        className="w-full px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white placeholder-gray-400"
                      />
                      <input
                        type="date"
                        value={editingTask.deadline || ""}
                        onChange={(e) => setEditingTask({...editingTask, deadline: e.target.value})}
                        className="w-full px-4 py-2 rounded-lg bg-white/10 border border-white/20 text-white"
                      />
                      <div className="flex gap-2 mt-4">
                        <button
                          onClick={saveTaskEdit}
                          className="flex-1 bg-gradient-to-r from-violet-700 to-purple-800 hover:from-violet-600 hover:to-purple-700 text-white py-2 rounded-lg font-semibold transition"
                        >
                          Save Changes
                        </button>
                        <button
                          onClick={() => setEditingTask(null)}
                          className="flex-1 bg-zinc-600 hover:bg-zinc-500 text-white py-2 rounded-lg font-semibold transition"
                        >
                          Cancel
                        </button>
                      </div>
                    </div>
                  </div>
                </div>
              )}

              {/* Task List */}
              <div className="space-y-2">
                {tasks.filter(t => !t.completed).map(task => {
                  const quadrant = taskEngine.getQuadrant(task);
                  const quadrantColors = {
                    Q1: "border-rose-500/40 bg-rose-950/30",
                    Q2: "border-violet-400/45 bg-violet-950/35",
                    Q3: "border-amber-500/35 bg-amber-950/25",
                    Q4: "border-zinc-500/35 bg-zinc-900/40"
                  };
                  return (
                    <div key={task.id} className={`p-3 rounded-lg border-2 ${quadrantColors[quadrant]} flex items-center justify-between`}>
                      <div className="flex-1">
                        <div className="text-white font-semibold">{task.title}</div>
                        <div className="text-sm text-gray-300">
                          {task.category} • {task.estimatedDuration} min • U:{task.urgency} I:{task.importance} • {quadrant}
                        </div>
                        {task.deadline && (
                          <div className="text-xs text-purple-200/85 mt-1">
                            📅 {new Date(task.deadline).toLocaleDateString()}
                          </div>
                        )}
                      </div>
                      <div className="flex gap-2">
                        <button
                          onClick={() => startEditingTask(task)}
                          className="text-violet-300 hover:text-purple-200/85 p-2"
                          title="Edit"
                        >
                          <Edit2 size={18} />
                        </button>
                        <button
                          onClick={() => setTasks(tasks.map(t => t.id === task.id ? {...t, completed: true} : t))}
                          className="text-violet-300 hover:text-violet-200 p-2"
                          title="Complete"
                        >
                          ✓
                        </button>
                        <button
                          onClick={() => deleteTask(task.id)}
                          className="text-rose-300 hover:text-rose-200 p-2"
                          title="Delete"
                        >
                          <Trash2 size={18} />
                        </button>
                      </div>
                    </div>
                  );
                })}
                {tasks.filter(t => !t.completed).length === 0 && (
                  <div className="text-center py-8 text-zinc-400">
                    No pending tasks. Click "Add Task" to create one!
                  </div>
                )}
              </div>
            </div>
          </div>
        )}

        {activeModule === "task" && activeTab === "preferences" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20 space-y-6">
            <h3 className="text-2xl font-bold text-white">Productivity Preferences</h3>
            
            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Peak Energy Hours</label>
              <div className="text-sm text-gray-300 mb-2">Select hours when you're most productive (best for high-energy tasks)</div>
              <div className="flex flex-wrap gap-2">
                {Array.from({length: 17}, (_, i) => i + 6).map(hour => (
                  <button
                    key={hour}
                    onClick={() => {
                      const updated = taskPreferences.peakEnergyHours?.includes(hour)
                        ? taskPreferences.peakEnergyHours.filter(h => h !== hour)
                        : [...(taskPreferences.peakEnergyHours || []), hour].sort((a,b) => a - b);
                      setTaskPreferences({...taskPreferences, peakEnergyHours: updated});
                    }}
                    className={`px-3 py-2 rounded-lg font-semibold transition ${
                      taskPreferences.peakEnergyHours?.includes(hour)
                        ? 'bg-gradient-to-r from-violet-600 to-purple-700 text-white'
                        : 'bg-white/10 text-gray-300 hover:bg-white/20'
                    }`}
                  >
                    {hour}:00
                  </button>
                ))}
              </div>
            </div>

            <div>
              <label className="text-purple-200/85 font-semibold mb-2 block">Low Energy Hours</label>
              <div className="text-sm text-gray-300 mb-2">Select hours when your energy is lowest (best for simple tasks)</div>
              <div className="flex flex-wrap gap-2">
                {Array.from({length: 17}, (_, i) => i + 6).map(hour => (
                  <button
                    key={hour}
                    onClick={() => {
                      const updated = taskPreferences.lowEnergyHours?.includes(hour)
                        ? taskPreferences.lowEnergyHours.filter(h => h !== hour)
                        : [...(taskPreferences.lowEnergyHours || []), hour].sort((a,b) => a - b);
                      setTaskPreferences({...taskPreferences, lowEnergyHours: updated});
                    }}
                    className={`px-3 py-2 rounded-lg font-semibold transition ${
                      taskPreferences.lowEnergyHours?.includes(hour)
                        ? 'bg-gradient-to-r from-violet-900 to-purple-950 text-white'
                        : 'bg-white/10 text-gray-300 hover:bg-white/20'
                    }`}
                  >
                    {hour}:00
                  </button>
                ))}
              </div>
            </div>

            <div className="grid grid-cols-2 gap-4">
              <div>
                <label className="text-purple-200/85 font-semibold mb-2 block">
                  Preferred Work Block: {taskPreferences.preferredWorkBlocks} minutes
                </label>
                <input
                  type="range"
                  min="25"
                  max="120"
                  step="5"
                  value={taskPreferences.preferredWorkBlocks}
                  onChange={(e) => setTaskPreferences({...taskPreferences, preferredWorkBlocks: parseInt(e.target.value)})}
                  className="w-full accent-purple-500"
                />
                <div className="text-xs text-zinc-400 mt-1">How long you like to work before taking a break</div>
              </div>

              <div>
                <label className="text-purple-200/85 font-semibold mb-2 block">
                  Break Duration: {taskPreferences.breakDuration} minutes
                </label>
                <input
                  type="range"
                  min="5"
                  max="30"
                  step="5"
                  value={taskPreferences.breakDuration}
                  onChange={(e) => setTaskPreferences({...taskPreferences, breakDuration: parseInt(e.target.value)})}
                  className="w-full accent-violet-500"
                />
                <div className="text-xs text-zinc-400 mt-1">How long your breaks should be</div>
              </div>
            </div>

            <div className="pt-4 border-t border-white/20">
              <h4 className="text-lg font-bold text-white mb-3">Understanding the Eisenhower Matrix</h4>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                <div className="bg-gradient-to-r from-rose-900/40 to-violet-950/50 border border-rose-500/30 rounded-lg p-3">
                  <div className="font-bold text-rose-200/90 mb-1">Q1: Urgent & Important</div>
                  <div className="text-sm text-gray-300">Crisis mode - Do these immediately</div>
                </div>
                <div className="bg-gradient-to-r from-violet-600/25 to-purple-800/25 border border-violet-400/40 rounded-lg p-3">
                  <div className="font-bold text-violet-200/90 mb-1">Q2: Not Urgent & Important</div>
                  <div className="text-sm text-gray-300">Long-term success - Schedule these</div>
                </div>
                <div className="bg-gradient-to-r from-amber-900/35 to-violet-950/40 border border-amber-500/30 rounded-lg p-3">
                  <div className="font-bold text-amber-200/85 mb-1">Q3: Urgent & Not Important</div>
                  <div className="text-sm text-gray-300">Distractions - Delegate if possible</div>
                </div>
                <div className="bg-gradient-to-r from-zinc-800/45 to-violet-950/40 border border-zinc-500/35 rounded-lg p-3">
                  <div className="font-bold text-zinc-300 mb-1">Q4: Not Urgent & Not Important</div>
                  <div className="text-sm text-gray-300">Time wasters - Eliminate these</div>
                </div>
              </div>
            </div>
          </div>
        )}

        {activeModule === "task" && activeTab === "history" && (
          <div className="bg-white/10 backdrop-blur-xl rounded-2xl p-6 border border-white/20">
            <h3 className="text-2xl font-bold text-white mb-4">Task History</h3>
            {taskHistory.length === 0 ? (
              <p className="text-zinc-400 text-center py-8">No completed tasks yet</p>
            ) : (
              <div className="space-y-3">
                {taskHistory.slice(0, 10).map((item, idx) => (
                  <div key={idx} className={`p-4 rounded-xl border-2 ${
                    item.userAccepted ? 'bg-violet-500/15 border-violet-400/35' : 'bg-rose-900/30 border-rose-400/30'
                  }`}>
                    <div className="flex justify-between items-start">
                      <div>
                        <div className="text-white font-semibold">{item.task?.title || "No task"}</div>
                        <div className="text-sm text-gray-300">{new Date(item.timestamp).toLocaleString()}</div>
                      </div>
                      <div className="text-2xl">{item.userAccepted ? '✅' : '👎'}</div>
                    </div>
                  </div>
                ))}
              </div>
            )}
          </div>
        )}
      </div>
    </div>
  );
}
